import sqlite3
from datetime import datetime, timedelta, timezone

import jwt
from flask import current_app
from password_utils import hash_password, verify_password
from .db import insert_user
from .models import User


def login_user(data):
    if not isinstance(data, dict) or not data:
        return {"error": "a JSON body is required"}, 400

    username = data.get("username")
    password = data.get("password")

    if not username or not password:
        return {
            "error": "username and password are required"
        }, 400

    user = User.query.filter_by(username=username).first()

    if user is None or not verify_password(
        user.password_hash, password
    ):
        return {"error": "invalid username or password"}, 401

    payload = {
        "sub": str(user.id),
        "username": user.username,
        "role": user.role,
        "exp": datetime.now(timezone.utc) + timedelta(hours=1),
    }

    token = jwt.encode(
        payload,
        current_app.config["JWT_SECRET"],
        algorithm="HS256",
    )

    return {"token": token}, 200


def register_user(data):
    if not isinstance(data, dict) or not data:
        return {"error": "a JSON body is required"}, 400

    if "role" in data:
        return {"error": "role is assigned by the server"}, 400

    username = data.get("username")
    email = data.get("email")
    password = data.get("password")

    if not username or not email or not password:
        return {
            "error": "username, email, and password are required"
        }, 400

    password_hash = hash_password(password)

    try:
        user_id = insert_user(username, email, password_hash)

    except sqlite3.IntegrityError:
        return {
            "error": "a user with that username or email already exists"
        }, 409

    return {
        "id": user_id,
        "username": username,
        "email": email,
        "role": "user",
    }, 201