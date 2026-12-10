from flask import Blueprint, jsonify
from .db import get_all_recipes

recipes_bp = Blueprint("recipes", __name__)


@recipes_bp.get("/recipes")
def list_recipes():
    return jsonify(get_all_recipes())
