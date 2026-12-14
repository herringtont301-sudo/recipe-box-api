
"""Recipe Box API application factory."""

from flask import Flask, jsonify
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

from .config import (
    DevelopmentConfig,
    TestingConfig,
    ProductionConfig,
)
from .extensions import db, migrate, cache, limiter
from .auth_routes import auth_bp
from .recipe_routes import recipes_bp
from .favorite_routes import favorites_bp


def create_app(config_name="development", config_overrides=None):
    app = Flask(__name__)

    config_map = {
        "development": DevelopmentConfig,
        "testing": TestingConfig,
        "production": ProductionConfig,
    }
    config_class = config_map.get(
        str(config_name).lower(), DevelopmentConfig
    )

    app.config.from_object(config_class)
    if config_overrides is not None:
        app.config.update(config_overrides)

    if not app.config.get("JWT_SECRET"):
        raise RuntimeError("JWT_SECRET must be configured.")

    Path(app.config["DATABASE"]).resolve().parent.mkdir(
        parents=True, exist_ok=True
    )

    db.init_app(app)
    migrate.init_app(app, db)
    cache.init_app(app)
    limiter.init_app(app)

    app.register_blueprint(auth_bp)
    app.register_blueprint(recipes_bp)
    app.register_blueprint(favorites_bp)

    if app.config.get("AUTO_CREATE_TABLES", False):
        with app.app_context():
            db.create_all()

    @app.get("/")
    def hello():
        return jsonify({
            "message": "Recipe Box API",
            "recipes": "/recipes",
        })

    return app
