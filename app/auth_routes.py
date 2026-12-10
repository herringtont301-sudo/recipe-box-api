from flask import Blueprint, request, jsonify
from .auth_service import login_user
from .auth_service import register_user as register_user_service

auth_bp = Blueprint("auth", __name__)


@auth_bp.post("/login")
def login():
    data = request.get_json(silent=True)
    result, status = login_user(data)
    return jsonify(result), status


@auth_bp.post("/users")
def register_user():
    data = request.get_json(silent=True)
    result, status = register_user_service(data)
    return jsonify(result), status