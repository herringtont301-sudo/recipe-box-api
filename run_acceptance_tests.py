
import json
import sqlite3
import tempfile
import threading

from contextlib import closing
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from werkzeug.serving import make_server

import app as recipe_app


results = []
PASSWORD = "AcceptanceTest123!"

USER_A = {
    "username": "acceptance_a",
    "email": "a@example.test",
    "password": PASSWORD
}

USER_B = {
    "username": "acceptance_b",
    "email": "b@example.test",
    "password": PASSWORD
}

ADMIN = {
    "username": "acceptance_admin",
    "email": "admin@example.test",
    "password": PASSWORD
}

RECIPE = {
    "title": "Test Soup",
    "ingredients": "Water, salt",
    "instructions": "Mix",
    "is_public": True
}

FORBIDDEN = {
    "error": "forbidden: you do not own this recipe"
}

NOT_FOUND = {
    "error": "recipe not found"
}


def send(method, path, body=None, token=None):
    headers = {}

    if body is not None:
        headers["Content-Type"] = "application/json"

    if token:
        headers["Authorization"] = f"Bearer {token}"

    request = Request(
        BASE_URL + path,
        data=json.dumps(body).encode() if body is not None else None,
        headers=headers,
        method=method
    )

    try:
        response = urlopen(request, timeout=10)
    except HTTPError as error:
        response = error

    with response:
        status = response.code
        raw = response.read().decode()

    try:
        data = json.loads(raw) if raw else None
    except ValueError:
        data = raw

    return status, data


def test(name, method, path, expected, check,
         body=None, token=None, auth="None", notes=""):

    status, data = send(method, path, body, token)

    try:
        passed = status == expected and bool(check(data))
    except (TypeError, KeyError, AttributeError):
        passed = False

    result = "PASS" if passed else "FAIL"

    safe_data = data.copy() if isinstance(data, dict) else data
    safe_body = body.copy() if isinstance(body, dict) else body

    if isinstance(safe_data, dict):
        for key in ("token", "password", "password_hash"):
            if key in safe_data:
                safe_data[key] = "<redacted>"

    if isinstance(safe_body, dict) and "password" in safe_body:
        safe_body["password"] = "<test password>"

    results.append({
        "name": name,
        "method": method,
        "path": path,
        "auth": auth,
        "body": safe_body,
        "expected": expected,
        "actual": status,
        "response": safe_data,
        "notes": notes,
        "result": result
    })

    print(
        f"{result}: {name} "
        f"(expected {expected}, actual {status})"
    )

    return data


def error_is(message):
    return lambda data: data == {"error": message}


def recipe_shape(data):
    return (
        isinstance(data, dict)
        and set(data) == {
            "id", "title", "ingredients",
            "instructions", "is_public"
        }
        and type(data["id"]) is int
        and type(data["is_public"]) is bool
    )


def run_tests(database):

    # 1. Successful registration

    user = test(
        "Successful registration",
        "POST", "/users", 201,
        lambda d: (
            set(d) == {"id", "username", "email", "role"}
            and type(d["id"]) is int
            and d["username"] == USER_A["username"]
            and d["email"] == USER_A["email"]
            and d["role"] == "user"
        ),
        body=USER_A,
        notes="Server assigns ID and user role. No password or hash returned."
    )

    # 2. Duplicate registration

    test(
        "Duplicate registration",
        "POST", "/users", 409,
        error_is("a user with that username or email already exists"),
        body=USER_A
    )

    # 3. Successful login

    login = test(
        "Successful login",
        "POST", "/login", 200,
        lambda d: (
            isinstance(d.get("token"), str)
            and len(d["token"].split(".")) == 3
        ),
        body={
            "username": USER_A["username"],
            "password": PASSWORD
        },
        notes="Returns a JWT. Token redacted in report."
    )

    token_a = login["token"]

    # 4. Wrong password

    test(
        "Failed login",
        "POST", "/login", 401,
        error_is("invalid username or password"),
        body={
            "username": USER_A["username"],
            "password": "wrongpassword"
        }
    )

    # Create additional test accounts.

    status, user_b = send("POST", "/users", USER_B)
    assert status == 201

    status, admin = send("POST", "/users", ADMIN)
    assert status == 201

    with closing(sqlite3.connect(database)) as db:
        db.execute(
            "UPDATE users SET role = 'admin' WHERE id = ?",
            (admin["id"],)
        )
        db.commit()

    status, login_b = send(
        "POST", "/login",
        {"username": USER_B["username"], "password": PASSWORD}
    )
    assert status == 200

    status, login_admin = send(
        "POST", "/login",
        {"username": ADMIN["username"], "password": PASSWORD}
    )
    assert status == 200

    token_b = login_b["token"]
    token_admin = login_admin["token"]

    # 5. Successful recipe creation

    def creation_check(data):
        if not recipe_shape(data):
            return False

        with closing(sqlite3.connect(database)) as db:
            owner = db.execute(
                "SELECT owner_id FROM recipes WHERE id = ?",
                (data["id"],)
            ).fetchone()

        return (
            owner == (user["id"],)
            and data["title"] == RECIPE["title"]
        )

    recipe = test(
        "Successful recipe creation",
        "POST", "/recipes", 201,
        creation_check,
        body=RECIPE,
        token=token_a,
        auth="Bearer USER_A_TOKEN",
        notes="Ownership verified in the isolated database."
    )

    recipe_id = recipe["id"]
    path = f"/recipes/{recipe_id}"

    # 6. List recipes as owner

    def list_check(data):
        return (
            isinstance(data, list)
            and all(recipe_shape(item) for item in data)
            and any(item["id"] == recipe_id for item in data)
        )

    test(
        "List recipes as owner",
        "GET", "/recipes", 200,
        list_check,
        token=token_a,
        auth="Bearer USER_A_TOKEN",
        notes="Current list endpoint returns all recipes."
    )

    # 7. List recipes as user with no owned recipes

    def nonowner_list_check(data):
        with closing(sqlite3.connect(database)) as db:
            count = db.execute(
                "SELECT COUNT(*) FROM recipes WHERE owner_id = ?",
                (user_b["id"],)
            ).fetchone()[0]

        return count == 0 and list_check(data)

    test(
        "List recipes as user with no owned recipes",
        "GET", "/recipes", 200,
        nonowner_list_check,
        token=token_b,
        auth="Bearer USER_B_TOKEN",
        notes="Current API does not filter the list by ownership."
    )

    # 8. Missing required field

    test(
        "Missing recipe ingredients",
        "POST", "/recipes", 400,
        error_is("title and ingredients are required"),
        body={"title": "Incomplete Recipe"},
        token=token_a,
        auth="Bearer USER_A_TOKEN"
    )

    # 9. Owner updates recipe

    test(
        "Owner updates recipe",
        "PATCH", path, 200,
        lambda d: (
            recipe_shape(d)
            and d["title"] == "Updated Soup"
        ),
        body={"title": "Updated Soup"},
        token=token_a,
        auth="Bearer USER_A_TOKEN"
    )

    # 10. Non-owner update

    test(
        "Non-owner update forbidden",
        "PATCH", path, 403,
        lambda d: d == FORBIDDEN,
        body={"title": "Unauthorized Update"},
        token=token_b,
        auth="Bearer USER_B_TOKEN"
    )

    # 11. Non-owner delete

    test(
        "Non-owner delete forbidden",
        "DELETE", path, 403,
        lambda d: d == FORBIDDEN,
        token=token_b,
        auth="Bearer USER_B_TOKEN"
    )

    # 12. Missing JWT

    test(
        "Missing authentication token",
        "POST", "/recipes", 401,
        error_is("missing or invalid Authorization header"),
        body=RECIPE
    )

    # 13. Invalid JWT

    test(
        "Invalid authentication token",
        "POST", "/recipes", 401,
        error_is("invalid token"),
        body=RECIPE,
        token="invalid-token",
        auth="Bearer INVALID_TOKEN"
    )

    # 14. Attempt to register as administrator

    test(
        "Client-supplied admin role rejected",
        "POST", "/users", 400,
        error_is("role is assigned by the server"),
        body={
            "username": "bad_role",
            "email": "bad@example.test",
            "password": PASSWORD,
            "role": "admin"
        }
    )

    # 15. Client-supplied owner ID

    test(
        "Client-supplied owner ID rejected",
        "POST", "/recipes", 400,
        error_is("owner_id is assigned by the server"),
        body={**RECIPE, "owner_id": user_b["id"]},
        token=token_a,
        auth="Bearer USER_A_TOKEN"
    )

    # 16. Attempt to change ownership

    test(
        "Recipe ownership change rejected",
        "PATCH", path, 400,
        error_is("owner_id cannot be changed"),
        body={"owner_id": user_b["id"]},
        token=token_a,
        auth="Bearer USER_A_TOKEN"
    )

    # 17. Owner deletes recipe

    test(
        "Owner deletes recipe",
        "DELETE", path, 204,
        lambda d: d is None,
        token=token_a,
        auth="Bearer USER_A_TOKEN"
    )

    # 18. Retrieve nonexistent recipe

    test(
        "Retrieve nonexistent recipe",
        "GET", path, 404,
        lambda d: d == NOT_FOUND
    )

    # 19. Update nonexistent recipe

    test(
        "Update nonexistent recipe",
        "PATCH", path, 404,
        lambda d: d == NOT_FOUND,
        body={"title": "Missing"},
        token=token_a,
        auth="Bearer USER_A_TOKEN"
    )

    # 20. Delete nonexistent recipe

    test(
        "Delete nonexistent recipe",
        "DELETE", path, 404,
        lambda d: d == NOT_FOUND,
        token=token_a,
        auth="Bearer USER_A_TOKEN"
    )

    # 21. Administrator deletes another user's recipe

    status, second_recipe = send(
        "POST", "/recipes", RECIPE, token_a
    )
    assert status == 201

    test(
        "Administrator deletes another user's recipe",
        "DELETE", f"/recipes/{second_recipe['id']}", 204,
        lambda d: d is None,
        token=token_admin,
        auth="Bearer ADMIN_TOKEN",
        notes="Admin privileges assigned only in disposable database."
    )


def save_report(problem=None):
    plan = Path("REFACTOR_PLAN.md")

    start = "<!-- acceptance-tests:start -->"
    end = "<!-- acceptance-tests:end -->"

    passed = sum(r["result"] == "PASS" for r in results)

    lines = [
        start,
        "## Acceptance list (public contract)",
        "",
        f"Total planned tests: 21",
        f"Executed tests: {len(results)}",
        f"Passed: {passed}",
        f"Failed: {len(results) - passed}",
        f"Pending: {21 - len(results)}",
        "",
        "Tests use a disposable SQLite database.",
        "Tokens and test passwords are redacted.",
        ""
    ]

    if problem:
        lines.extend([f"Run incomplete: {problem}", ""])

    for number, result in enumerate(results, 1):

        headers = result["auth"]

        if result["body"] is not None:
            headers += "; Content-Type: application/json"

        lines.extend([
            f"### {number}. {result['name']}",
            "",
            f"- **Name:** {result['name']}",
            f"- **Method & URL:** "
            f"{result['method']} {result['path']}",
            f"- **Auth / Headers:** {headers}",
            "- **Request body:**",
            "```json",
            json.dumps(result["body"], indent=2),
            "```",
            f"- **Expected status:** {result['expected']}",
            f"- **Actual status:** {result['actual']}",
            "- **Actual response body:**",
            "```json",
            json.dumps(result["response"], indent=2),
            "```",
            f"- **Notes:** {result['notes'] or 'Standard contract check.'}",
            f"- **Test result:** {result['result']}",
            ""
        ])

    lines.append(end)
    section = "\n".join(lines)

    existing = (
        plan.read_text(encoding="utf-8-sig")
        if plan.exists()
        else "# Recipe Box API - Refactor Plan\n"
    )

    heading = "## Acceptance list (public contract)"

    if start in existing and end in existing:
        before = existing.split(start, 1)[0]
        after = existing.split(end, 1)[1]
        updated = before + section + after

    elif existing.rstrip().endswith(heading):
        updated = (
            existing.rstrip()[:-len(heading)]
            + section + "\n"
        )

    elif heading in existing:
        Path("ACCEPTANCE_RESULTS.md").write_text(
            section, encoding="utf-8"
        )
        print("Results saved in ACCEPTANCE_RESULTS.md")
        return

    else:
        updated = existing.rstrip() + "\n\n" + section + "\n"

    plan.write_text(updated, encoding="utf-8")
    print("Results saved in REFACTOR_PLAN.md")


if __name__ == "__main__":

    original_database = recipe_app.DATABASE
    problem = None

    try:
        with tempfile.TemporaryDirectory() as folder:

            database = Path(folder) / "acceptance.db"
            source = Path(original_database).resolve()

            # Copy the database schema, not existing user data.

            with closing(sqlite3.connect(
                source.as_uri() + "?mode=ro",
                uri=True
            )) as original:

                schema = original.execute(
                    "SELECT sql FROM sqlite_master "
                    "WHERE sql IS NOT NULL "
                    "AND name NOT LIKE 'sqlite_%' "
                    "ORDER BY CASE type "
                    "WHEN 'table' THEN 0 "
                    "WHEN 'index' THEN 1 "
                    "ELSE 2 END"
                ).fetchall()

            with closing(sqlite3.connect(database)) as temporary:
                for statement, in schema:
                    temporary.execute(statement)
                temporary.commit()

            recipe_app.DATABASE = str(database)

            server = make_server(
                "127.0.0.1", 0, recipe_app.app
            )

            BASE_URL = f"http://127.0.0.1:{server.server_port}"

            thread = threading.Thread(
                target=server.serve_forever,
                daemon=True
            )

            thread.start()

            try:
                print("Running isolated acceptance tests...")
                run_tests(database)

            finally:
                server.shutdown()
                thread.join()
                server.server_close()
                recipe_app.DATABASE = original_database

    except Exception as error:
        problem = str(error)
        print("TEST RUN INCOMPLETE:", problem)

    finally:
        recipe_app.DATABASE = original_database

    save_report(problem)

    passed = sum(r["result"] == "PASS" for r in results)

    print("\n===== ACCEPTANCE TEST SUMMARY =====")
    print(f"Planned: 21")
    print(f"Executed: {len(results)}")
    print(f"Passed: {passed}")
    print(f"Failed: {len(results) - passed}")
    print(f"Pending: {21 - len(results)}")

    raise SystemExit(
        0 if passed == 21 and problem is None else 1
    )
