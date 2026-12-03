
"""Recipe Box API — BE104 course skeleton.

A working Flask + SQLite CRUD API for recipes.
Authentication and authorization are added throughout Units 2 and 3.
"""
import os
import sqlite3
from datetime import datetime, timedelta  # <-- add this

from flask import Flask, g, jsonify, request
from password_utils import hash_password, verify_password
from dotenv import load_dotenv
import jwt  # <-- add this

load_dotenv()  # <-- load .env

DATABASE = "recipes.db"

app = Flask(__name__)

JWT_SECRET = os.getenv("JWT_SECRET")  # <-- read secret
print("JWT_SECRET is set:", JWT_SECRET is not None)

def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(exception):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def recipe_to_dict(row):
    return {
        "id": row["id"],
        "title": row["title"],
        "ingredients": row["ingredients"],
        "instructions": row["instructions"],
        "is_public": bool(row["is_public"]),
    }


@app.get("/")
def hello():
    return jsonify({"message": "Recipe Box API", "recipes": "/recipes"})


@app.get("/recipes")
def list_recipes():
    rows = get_db().execute(
        "SELECT * FROM recipes ORDER BY id"
    ).fetchall()
    return jsonify([recipe_to_dict(row) for row in rows])


@app.get("/recipes/<int:recipe_id>")
def get_recipe(recipe_id):
    row = get_db().execute(
        "SELECT * FROM recipes WHERE id = ?", (recipe_id,)
    ).fetchone()

    if row is None:
        return jsonify({"error": "recipe not found"}), 404

    return jsonify(recipe_to_dict(row))


@app.post("/recipes")
def create_recipe():
    auth_header = request.headers.get("Authorization", "")

    if not auth_header.startswith("Bearer "):
        return jsonify({"error": "missing or invalid Authorization header"}), 401

    token = auth_header.removeprefix("Bearer ").strip()

    try:
        payload = jwt.decode(
            token,
            JWT_SECRET,
            algorithms=["HS256"],
            options={"require": ["sub", "exp"]}
        )
    except jwt.ExpiredSignatureError:
        return jsonify({"error": "token expired, please log in again"}), 401
    except jwt.InvalidTokenError:
        return jsonify({"error": "invalid token"}), 401

    data = request.get_json(silent=True)

    if not isinstance(data, dict) or not data.get("title") or not data.get("ingredients"):
        return jsonify({"error": "title and ingredients are required"}), 400

    if "owner_id" in data:
        return jsonify({"error": "owner_id is assigned by the server"}), 400

    try:
        owner_id = int(payload["sub"])
        if owner_id <= 0:
            raise ValueError
    except (KeyError, ValueError, TypeError):
        return jsonify({"error": "invalid token identity"}), 401

    db = get_db()

    user = db.execute(
        "SELECT id FROM users WHERE id = ?",
        (owner_id,)
    ).fetchone()

    if user is None:
        return jsonify({"error": "invalid token identity"}), 401

    try:
        cur = db.execute(
            "INSERT INTO recipes "
            "(title, ingredients, instructions, is_public, owner_id) "
            "VALUES (?, ?, ?, ?, ?)",
            (
                data["title"],
                data["ingredients"],
                data.get("instructions", ""),
                1 if data.get("is_public", True) else 0,
                owner_id,
            ),
        )
        db.commit()

    except sqlite3.IntegrityError:
        db.rollback()
        return jsonify(
            {"error": "recipe violates a database constraint"}
        ), 409

    row = db.execute(
        "SELECT * FROM recipes WHERE id = ?",
        (cur.lastrowid,)
    ).fetchone()

    return jsonify(recipe_to_dict(row)), 201




@app.patch("/recipes/<int:recipe_id>")
def update_recipe(recipe_id):
    auth_header = request.headers.get("Authorization", "")

    if not auth_header.startswith("Bearer "):
        return jsonify({"error": "missing or invalid Authorization header"}), 401

    token = auth_header.removeprefix("Bearer ").strip()

    try:
        payload = jwt.decode(
            token,
            JWT_SECRET,
            algorithms=["HS256"],
            options={"require": ["sub", "exp"]}
        )
    except jwt.ExpiredSignatureError:
        return jsonify({"error": "token expired, please log in again"}), 401
    except jwt.InvalidTokenError:
        return jsonify({"error": "invalid token"}), 401

    try:
        user_id = int(payload["sub"])
        if user_id <= 0:
            raise ValueError
    except (KeyError, ValueError, TypeError):
        return jsonify({"error": "invalid token identity"}), 401

    db = get_db()

    user = db.execute(
        "SELECT id, role FROM users WHERE id = ?",
        (user_id,)
    ).fetchone()

    if user is None:
        return jsonify({"error": "invalid token identity"}), 401

    role = user["role"]

    row = db.execute(
        "SELECT * FROM recipes WHERE id = ?",
        (recipe_id,)
    ).fetchone()

    if row is None:
        return jsonify({"error": "recipe not found"}), 404

    if row["owner_id"] != user_id and role != "admin":
        return jsonify(
            {"error": "forbidden: you do not own this recipe"}
        ), 403

    data = request.get_json(silent=True)

    if not isinstance(data, dict) or not data:
        return jsonify({"error": "a JSON body is required"}), 400

    if "owner_id" in data:
        return jsonify({"error": "owner_id cannot be changed"}), 400

    fields, values = [], []

    for column in ("title", "ingredients", "instructions"):
        if column in data:
            fields.append(f"{column} = ?")
            values.append(data[column])

    if "is_public" in data:
        fields.append("is_public = ?")
        values.append(1 if data["is_public"] else 0)

    if not fields:
        return jsonify({"error": "nothing to update"}), 400

    values.extend([recipe_id, user_id, user_id])

    try:
        cur = db.execute(
            f"UPDATE recipes SET {', '.join(fields)} "
            "WHERE id = ? AND (owner_id = ? OR EXISTS "
            "(SELECT 1 FROM users WHERE id = ? AND role = 'admin'))",
            values,
        )
        db.commit()

    except sqlite3.IntegrityError:
        db.rollback()
        return jsonify(
            {"error": "recipe violates a database constraint"}
        ), 409

    if cur.rowcount == 0:
        return jsonify(
            {"error": "recipe unavailable or permission changed"}
        ), 404

    row = db.execute(
        "SELECT * FROM recipes WHERE id = ?",
        (recipe_id,)
    ).fetchone()

    return jsonify(recipe_to_dict(row)), 200





@app.delete("/recipes/<int:recipe_id>")
def delete_recipe(recipe_id):
    auth_header = request.headers.get("Authorization", "")

    if not auth_header.startswith("Bearer "):
        return jsonify({"error": "missing or invalid Authorization header"}), 401

    token = auth_header.removeprefix("Bearer ").strip()

    try:
        payload = jwt.decode(
            token,
            JWT_SECRET,
            algorithms=["HS256"],
            options={"require": ["sub", "exp"]}
        )
    except jwt.ExpiredSignatureError:
        return jsonify({"error": "token expired, please log in again"}), 401
    except jwt.InvalidTokenError:
        return jsonify({"error": "invalid token"}), 401

    try:
        user_id = int(payload["sub"])
        if user_id <= 0:
            raise ValueError
    except (KeyError, ValueError, TypeError):
        return jsonify({"error": "invalid token identity"}), 401

    db = get_db()

    user = db.execute(
        "SELECT id, role FROM users WHERE id = ?",
        (user_id,)
    ).fetchone()

    if user is None:
        return jsonify({"error": "invalid token identity"}), 401

    role = user["role"]

    row = db.execute(
        "SELECT * FROM recipes WHERE id = ?",
        (recipe_id,)
    ).fetchone()

    if row is None:
        return jsonify({"error": "recipe not found"}), 404

    if row["owner_id"] != user_id and role != "admin":
        return jsonify(
            {"error": "forbidden: you do not own this recipe"}
        ), 403

    cur = db.execute(
        "DELETE FROM recipes "
        "WHERE id = ? AND (owner_id = ? OR EXISTS "
        "(SELECT 1 FROM users WHERE id = ? AND role = 'admin'))",
        (recipe_id, user_id, user_id)
    )

    db.commit()

    if cur.rowcount == 0:
        return jsonify(
            {"error": "recipe unavailable or permission changed"}
        ), 404

    return "", 204






@app.post("/users")
def register_user():
    data = request.get_json(silent=True)

    if not isinstance(data, dict) or not data:
        return jsonify({"error": "a JSON body is required"}), 400

    if "role" in data:
        return jsonify(
            {"error": "role is assigned by the server"}
        ), 400

    username = data.get("username")
    email = data.get("email")
    password = data.get("password")

    if not username or not email or not password:
        return jsonify(
            {"error": "username, email, and password are required"}
        ), 400

    password_hash = hash_password(password)

    db = get_db()

    try:
        cur = db.execute(
            """
            INSERT INTO users (username, email, password_hash, role)
            VALUES (?, ?, ?, ?)
            """,
            (username, email, password_hash, "user"),
        )
        db.commit()

    except sqlite3.IntegrityError:
        db.rollback()
        return jsonify(
            {"error": "a user with that username or email already exists"}
        ), 409

    return jsonify(
        {
            "id": cur.lastrowid,
            "username": username,
            "email": email,
            "role": "user",
        }
    ), 201


@app.post("/login")
def login():
    data = request.get_json(silent=True)

    if not isinstance(data, dict) or not data:
        return jsonify({"error": "a JSON body is required"}), 400

    username = data.get("username")
    password = data.get("password")

    if not username or not password:
        return jsonify(
            {"error": "username and password are required"}
        ), 400

    db = get_db()

    # 1. Look up the user by username
    row = db.execute(
        "SELECT id, username, email, password_hash, role "
        "FROM users WHERE username = ?",
        (username,),
    ).fetchone()

    # Same generic response for authentication failures
    auth_error = jsonify(
        {"error": "invalid username or password"}
    ), 401

    if row is None:
        return auth_error

    stored_hash = row["password_hash"]

    # 2. Verify the password
    if not verify_password(stored_hash, password):
        return auth_error

    # 3. Issue a signed JWT
    user_id = row["id"]

    # Build the token payload
    payload = {
        "sub": str(user_id),
        "username": row["username"],
        "role": row["role"],
        "exp": datetime.utcnow() + timedelta(hours=1),
    }

    token = jwt.encode(
        payload,
        JWT_SECRET,
        algorithm="HS256"
    )

    return jsonify(
        {
            "token": token,
        }
    ), 200








if __name__ == "__main__":
    demo_password = "correcthorsebatterystaple"
    stored = hash_password(demo_password)

    print("Demo stored hash:", stored)
    print(
        "Correct password check:",
        verify_password(stored, "correcthorsebatterystaple"),
    )
    print(
        "Wrong password check:",
        verify_password(stored, "wrongpassword"),
    )

    app.run(debug=True, port=5001)
