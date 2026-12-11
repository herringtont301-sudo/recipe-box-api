"""Recipe Box API application factory."""

from flask import Flask, g, jsonify
from dotenv import load_dotenv

load_dotenv()

from .config import (
    DevelopmentConfig,
    TestingConfig,
    ProductionConfig,
)
from .db import init_db
from .extensions import db
from .auth_routes import auth_bp
from .recipe_routes import recipes_bp


def create_app(config_name):
    app = Flask(__name__)

    config_map = {
        "development": DevelopmentConfig,
        "testing": TestingConfig,
        "production": ProductionConfig,
    }

    config_class = config_map.get(
        config_name, DevelopmentConfig
    )

    app.config.from_object(config_class)

    if not app.config.get("JWT_SECRET"):
        raise RuntimeError("JWT_SECRET must be configured.")
    db.init_app(app)

    app.register_blueprint(auth_bp)
    app.register_blueprint(recipes_bp)

    @app.teardown_appcontext
    def close_db(exception):
        db = g.pop("db", None)

        if db is not None:
            db.close()

    init_db(app)

    @app.get("/")
    def hello():
        return jsonify({
            "message": "Recipe Box API",
            "recipes": "/recipes",
        })

    return app