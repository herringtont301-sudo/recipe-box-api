from flask import Blueprint, request, jsonify, current_app
from datetime import datetime, timedelta
from password_utils import hash_password, verify_password
import jwt
from .db import get_db
import sqlite3
auth_bp = Blueprint("auth", __name__)


@auth_bp.post("/login")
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
        current_app.config["JWT_SECRET"],
        algorithm="HS256"
    )

    return jsonify(
        {
            "token": token,
        }
    ), 200
@auth_bp.post("/users")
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