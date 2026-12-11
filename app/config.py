import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


class Config:
    """Base configuration shared by all environments."""
    SQLALCHEMY_TRACK_MODIFICATIONS = False

class DevelopmentConfig(Config):
    """Development-specific settings."""
    DATABASE = os.getenv(
        "DEV_DATABASE",
        str(BASE_DIR / "instance" / "recipes.db")
    )
    SQLALCHEMY_DATABASE_URI = f"sqlite:///{Path(DATABASE).resolve().as_posix()}"
    JWT_SECRET = os.getenv("JWT_SECRET")
    DEBUG = True
    TESTING = False

class TestingConfig(Config):
    """Testing-specific settings."""
    DATABASE = os.getenv(
        "TEST_DATABASE",
        str(BASE_DIR / "test_recipes.db")
    )
    SQLALCHEMY_DATABASE_URI = f"sqlite:///{Path(DATABASE).resolve().as_posix()}"
    JWT_SECRET = os.getenv("TEST_JWT_SECRET")
    DEBUG = False
    TESTING = True


class ProductionConfig(Config):
    """Production-specific settings."""
    DATABASE = os.getenv(
        "PROD_DATABASE",
        str(BASE_DIR / "prod_recipes.db")
    )
    SQLALCHEMY_DATABASE_URI = f"sqlite:///{Path(DATABASE).resolve().as_posix()}"
    JWT_SECRET = os.getenv("PROD_JWT_SECRET")
    DEBUG = False
    TESTING = False