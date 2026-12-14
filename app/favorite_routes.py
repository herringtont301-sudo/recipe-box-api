
from flask import Blueprint, jsonify, request, g
from sqlalchemy.exc import IntegrityError

from . import favorite_service
from .middleware import token_required
from .extensions import limiter


favorites_bp = Blueprint("favorites", __name__)


@favorites_bp.post("/favorites")
@limiter.limit("10 per minute")
@token_required
def create_favorite():
    data = request.get_json(silent=True)

    try:
        favorite = favorite_service.create_favorite(
            data, g.current_user["id"]
        )

    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    except IntegrityError:
        return jsonify(
            {"error": "favorite violates a database constraint"}
        ), 409

    if favorite is None:
        return jsonify({"error": "recipe not found"}), 404

    return jsonify(favorite), 201


@favorites_bp.get("/favorites")
@token_required
def list_favorites():
    favorites = favorite_service.list_favorites(
        g.current_user["id"]
    )

    return jsonify(favorites), 200


@favorites_bp.delete("/favorites/<int:recipe_id>")
@token_required
def delete_favorite(recipe_id):
    try:
        deleted = favorite_service.delete_favorite(
            recipe_id, g.current_user["id"]
        )

    except ValueError as error:
        return jsonify({"error": str(error)}), 400

    if not deleted:
        return jsonify({"error": "favorite not found"}), 404

    return "", 204
