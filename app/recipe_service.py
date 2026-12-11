from .db import (
    count_public_recipes,
    update_recipe as update_recipe_db,
    delete_recipe as delete_recipe_db,
)
from .utils import recipe_to_dict
from .models import Recipe
from .extensions import db
from sqlalchemy.exc import IntegrityError

def recipe_model_to_dict(recipe):
    return {
        "id": recipe.id,
        "title": recipe.title,
        "ingredients": recipe.ingredients,
        "instructions": recipe.instructions,
        "is_public": bool(recipe.is_public),
    }

def list_recipes():
    recipes = Recipe.query.order_by(Recipe.id).all()
    return [recipe_model_to_dict(recipe) for recipe in recipes]


def create_recipe(data, owner_id):
    if not isinstance(data, dict) or not data.get("title") or not data.get("ingredients"):
        raise ValueError("title and ingredients are required")

    if "owner_id" in data:
        raise ValueError("owner_id is assigned by the server")

    recipe = Recipe(
        title=data["title"],
        ingredients=data["ingredients"],
        instructions=data.get("instructions", ""),
        is_public=1 if data.get("is_public", True) else 0,
        owner_id=owner_id,
    )

    try:
        db.session.add(recipe)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise

    return recipe_model_to_dict(recipe)


def count_recipes():
    return {"count": count_public_recipes()}

def get_recipe(recipe_id):
    recipe = Recipe.query.filter_by(id=recipe_id).first()

    if recipe is None:
        return None

    return recipe_model_to_dict(recipe)

def update_recipe(recipe_id, user_id, data):
    if not isinstance(data, dict) or not data:
        raise ValueError("a JSON body is required")

    if "owner_id" in data:
        raise ValueError("owner_id cannot be changed")

    fields, values = [], []

    for column in ("title", "ingredients", "instructions"):
        if column in data:
            fields.append(f"{column} = ?")
            values.append(data[column])

    if "is_public" in data:
        fields.append("is_public = ?")
        values.append(1 if data["is_public"] else 0)

    if not fields:
        raise ValueError("nothing to update")

    row = update_recipe_db(
        recipe_id, user_id, fields, values
    )

    if row is None:
        return None

    return recipe_to_dict(row)

def delete_recipe(recipe_id, user_id):
    return delete_recipe_db(recipe_id, user_id)