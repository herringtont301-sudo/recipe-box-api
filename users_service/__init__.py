"""Flask application factory for the users service."""

from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import text

from .config import Config

db = SQLAlchemy()


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    db.init_app(app)

    @app.get("/")
    def health():
        with db.engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return {"service": "users", "status": "ok"}

    return app
