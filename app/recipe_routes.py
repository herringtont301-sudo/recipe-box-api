import sqlite3
from flask import Blueprint, jsonify, request, g
from . import recipe_service
from .middleware import token_required

recipes_bp = Blueprint("recipes", __name__)


@recipes_bp.get("/recipes")
def list_recipes():
    return jsonify(recipe_service.list_recipes())

@recipes_bp.post("/recipes")
@token_required
def create_recipe():
    data = request.get_json(silent=True)

    try:
        recipe = recipe_service.create_recipe(
            data, g.current_user["id"]
        )
    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    except sqlite3.IntegrityError:
        return jsonify(
            {"error": "recipe violates a database constraint"}
        ), 409

    return jsonify(recipe), 201