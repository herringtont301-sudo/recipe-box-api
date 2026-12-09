import os


class Config:
    """Base configuration shared by all environments."""
    pass


class DevelopmentConfig(Config):
    """Development-specific settings."""
    DATABASE = "recipes.db"
    JWT_SECRET = os.getenv("JWT_SECRET")
    DEBUG = True
    TESTING = False


class TestingConfig(Config):
    """Testing-specific settings."""
    DATABASE = "test_recipes.db"
    JWT_SECRET = os.getenv("TEST_JWT_SECRET")
    DEBUG = False
    TESTING = True


class ProductionConfig(Config):
    """Production-specific settings."""
    DATABASE = "prod_recipes.db"
    JWT_SECRET = os.getenv("PROD_JWT_SECRET")
    DEBUG = False
    TESTING = False