from functools import wraps
from flask import g, jsonify, request, current_app
import jwt
from .db import get_db

def token_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "")

        if not auth_header.startswith("Bearer "):
            return jsonify(
                {"error": "missing or invalid Authorization header"}
            ), 401

        token = auth_header.removeprefix("Bearer ").strip()

        try:
            payload = jwt.decode(
                token,
                current_app.config["JWT_SECRET"],
                algorithms=["HS256"],
                options={"require": ["sub", "exp"]}
            )
        except jwt.ExpiredSignatureError:
            return jsonify(
                {"error": "token expired, please log in again"}
            ), 401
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

        g.current_user = {
            "id": user["id"],
            "role": user["role"]
        }

        return func(*args, **kwargs)

    return wrapper
def owner_or_admin_required(func):
    @wraps(func)
    def wrapper(recipe_id, *args, **kwargs):
        db = get_db()

        row = db.execute(
            "SELECT * FROM recipes WHERE id = ?",
            (recipe_id,)
        ).fetchone()

        if row is None:
            return jsonify({"error": "recipe not found"}), 404

        user_id = g.current_user["id"]
        role = g.current_user["role"]

        if row["owner_id"] != user_id and role != "admin":
            return jsonify(
                {"error": "forbidden: you do not own this recipe"}
            ), 403

        g.current_recipe = row

        return func(recipe_id, *args, **kwargs)

    return wrapper