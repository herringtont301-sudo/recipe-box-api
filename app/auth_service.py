from datetime import datetime, timedelta, timezone
import jwt
from flask import current_app
from password_utils import hash_password, verify_password
from .models import User
from .extensions import db
from sqlalchemy.exc import IntegrityError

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

    user = User(
        username=username,
        email=email,
        password_hash=password_hash,
        role="user",
    )

    try:
        db.session.add(user)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return {
            "error": "a user with that username or email already exists"
        }, 409

    user_id = user.id

    return {
        "id": user_id,
        "username": username,
        "email": email,
        "role": "user",
    }, 201