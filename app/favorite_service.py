
from sqlalchemy import or_, delete
from sqlalchemy.exc import IntegrityError

from .extensions import db
from .models import Favorite, Recipe, User
from .recipe_service import recipe_model_to_dict

MAX_RECIPE_ID = 2**63 - 1


def validate_recipe_id(recipe_id):
    if (
        type(recipe_id) is not int
        or not 1 <= recipe_id <= MAX_RECIPE_ID
    ):
        raise ValueError("a valid recipe_id is required")


def favorite_model_to_dict(favorite):
    return {
        "id": favorite.id,
        "user_id": favorite.user_id,
        "recipe_id": favorite.recipe_id,
    }


def create_favorite(data, user_id):
    if not isinstance(data, dict) or not data:
        raise ValueError("a JSON body is required")

    if "user_id" in data:
        raise ValueError("user_id is assigned by the server")

    recipe_id = data.get("recipe_id")

    validate_recipe_id(recipe_id)

    if db.session.get(User, user_id) is None:
        raise ValueError("favorite owner does not exist")

    recipe = Recipe.query.filter(
        Recipe.id == recipe_id,
        or_(
            Recipe.is_public == 1,
            Recipe.user_id == user_id,
        ),
    ).first()

    if recipe is None:
        return None

    favorite = Favorite(
        user_id=user_id,
        recipe_id=recipe_id,
    )

    try:
        db.session.add(favorite)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise

    return favorite_model_to_dict(favorite)


def list_favorites(user_id):
    favorites = (
        db.session.query(Favorite, Recipe)
        .join(Recipe, Favorite.recipe_id == Recipe.id)
        .filter(
            Favorite.user_id == user_id,
            or_(
                Recipe.is_public == 1,
                Recipe.user_id == user_id,
            ),
        )
        .order_by(Favorite.id)
        .all()
    )

    return [
        {
            "favorite_id": favorite.id,
            "recipe": recipe_model_to_dict(recipe),
        }
        for favorite, recipe in favorites
    ]

def delete_favorite(recipe_id, user_id):
    validate_recipe_id(recipe_id)

    statement = delete(Favorite).where(
        Favorite.recipe_id == recipe_id,
        Favorite.user_id == user_id,
    )

    try:
        result = db.session.execute(statement)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise

    return result.rowcount > 0
