from sqlalchemy.exc import IntegrityError
from flask import Blueprint, jsonify, request, g
from . import recipe_service
from .middleware import token_required, owner_or_admin_required
from .extensions import cache

recipes_bp = Blueprint("recipes", __name__)


@recipes_bp.get("/recipes")
@cache.cached(timeout=30)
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

    except IntegrityError:
        return jsonify(
            {"error": "recipe violates a database constraint"}
        ), 409

    cache.delete("view//recipes")
    return jsonify(recipe), 201

@recipes_bp.get("/recipes/count")
def get_recipe_count():
    return jsonify(recipe_service.count_recipes()), 200

@recipes_bp.get("/recipes/<int:recipe_id>")
def get_recipe(recipe_id):
    recipe = recipe_service.get_recipe(recipe_id)

    if recipe is None:
        return jsonify({"error": "recipe not found"}), 404

    return jsonify(recipe), 200
@recipes_bp.patch("/recipes/<int:recipe_id>")
@token_required
@owner_or_admin_required
def update_recipe(recipe_id):
    data = request.get_json(silent=True)

    try:
        recipe = recipe_service.update_recipe(
            recipe_id, g.current_user["id"], data
        )

    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    except IntegrityError:
        return jsonify(
            {"error": "recipe violates a database constraint"}
        ), 409

    if recipe is None:
        return jsonify(
            {"error": "recipe unavailable or permission changed"}
        ), 404
    cache.delete("view//recipes")
    return jsonify(recipe), 200

@recipes_bp.delete("/recipes/<int:recipe_id>")
@token_required
@owner_or_admin_required
def delete_recipe(recipe_id):
    deleted = recipe_service.delete_recipe(
        recipe_id, g.current_user["id"]
    )

    if not deleted:
        return jsonify(
            {"error": "recipe unavailable or permission changed"}
        ), 404
    cache.delete("view//recipes")
    return "", 204
