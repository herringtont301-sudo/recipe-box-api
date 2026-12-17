"""Flask application factory for the users service."""

from pathlib import Path

from flask import Flask
from flask_migrate import Migrate
from sqlalchemy import text

from .config import Config
from .models import db

migrate = Migrate()


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    db.init_app(app)
    migrate.init_app(
        app, db, directory=str(Path(__file__).with_name("migrations"))
    )

    @app.get("/")
    def health():
        with db.engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return {"service": "users", "status": "ok"}

    return app
