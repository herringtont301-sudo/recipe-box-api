
"""Recipe Box API — BE104 course skeleton.

A working Flask + SQLite CRUD API for recipes.
Authentication and authorization are added throughout Units 2 and 3.
"""
import os
import sqlite3
from datetime import datetime, timedelta  # <-- add this
from functools import wraps
from flask import Flask, g, jsonify, request, current_app
from password_utils import hash_password, verify_password
from dotenv import load_dotenv
import jwt  # <-- add this
from .db import get_db, init_db
from .middleware import token_required, owner_or_admin_required
from .recipe_service import create_recipe as create_recipe_service
from .utils import recipe_to_dict
from .auth_routes import auth_bp
from .recipe_routes import recipes_bp

load_dotenv()

from .config import DevelopmentConfig, TestingConfig, ProductionConfig


def create_app(config_name):
    app = Flask(__name__)

    config_map = {
        "development": DevelopmentConfig,
        "testing": TestingConfig,
        "production": ProductionConfig,
    }

    config_class = config_map.get(config_name, DevelopmentConfig)

    app.config.from_object(config_class)

    if not app.config.get("JWT_SECRET"):
        raise RuntimeError("JWT_SECRET must be configured.")
    app.register_blueprint(auth_bp, url_prefix="")
    app.register_blueprint(recipes_bp, url_prefix="")

    @app.teardown_appcontext
    def close_db(exception):
        db = g.pop("db", None)
        if db is not None:
            db.close()

    init_db(app)

    @app.get("/")
    def hello():
        return jsonify({"message": "Recipe Box API", "recipes": "/recipes"})
    @app.get("/recipes/<int:recipe_id>")
    def get_recipe(recipe_id):
        row = get_db().execute(
            "SELECT * FROM recipes WHERE id = ?", (recipe_id,)
        ).fetchone()

        if row is None:
            return jsonify({"error": "recipe not found"}), 404

        return jsonify(recipe_to_dict(row))

    @app.post("/recipes")
    @token_required
    def create_recipe():
        owner_id = g.current_user["id"]
        data = request.get_json(silent=True)

        try:
            recipe = create_recipe_service(data, owner_id)
        except ValueError as error:
            return jsonify({"error": str(error)}), 400
        except sqlite3.IntegrityError:
            return jsonify(
                {"error": "recipe violates a database constraint"}
            ), 409

        return jsonify(recipe), 201

    @app.patch("/recipes/<int:recipe_id>")
    @token_required
    @owner_or_admin_required
    def update_recipe(recipe_id):
        user_id = g.current_user["id"]
        db = get_db()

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
    @token_required
    @owner_or_admin_required
    def delete_recipe(recipe_id):
        user_id = g.current_user["id"]
        db = get_db()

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

    return app


def recipe_to_dict(row):
    return {
        "id": row["id"],
        "title": row["title"],
        "ingredients": row["ingredients"],
        "instructions": row["instructions"],
        "is_public": bool(row["is_public"]),
    }
