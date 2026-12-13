from .models import Recipe, User
from .extensions import db
import sqlalchemy.exc
import sqlalchemy

def recipe_model_to_dict(recipe):
    return {
        "id": recipe.id,
        "title": recipe.title,
        "ingredients": recipe.ingredients,
        "instructions": recipe.instructions,
        "is_public": bool(recipe.is_public),
        "prep_time_minutes": recipe.prep_time_minutes,
    }

def list_recipes():
    recipes = Recipe.query.order_by(Recipe.id).all()
    return [recipe_model_to_dict(recipe) for recipe in recipes]


def create_recipe(data, user_id):
    if not isinstance(data, dict) or not data.get("title") or not data.get("ingredients"):
        raise ValueError("title and ingredients are required")

    if "user_id" in data:
        raise ValueError("user_id is assigned by the server")
    owner = db.session.get(User, user_id)

    if owner is None:
        raise ValueError("recipe owner does not exist")

    recipe = Recipe(
        title=data["title"],
        ingredients=data["ingredients"],
        instructions=data.get("instructions", ""),
        is_public=1 if data.get("is_public", True) else 0,
        user=owner,
    )

    try:
        db.session.add(recipe)
        db.session.commit()
    except sqlalchemy.exc.IntegrityError:
        db.session.rollback()
        raise

    return recipe_model_to_dict(recipe)


def count_recipes():
    count = db.session.scalar(
        db.select(db.func.count())
        .select_from(Recipe)
        .where(Recipe.is_public == 1)
    )
    return {"count": count}

def get_recipe(recipe_id):
    recipe = Recipe.query.filter_by(id=recipe_id).first()

    if recipe is None:
        return None

    return recipe_model_to_dict(recipe)

def update_recipe(recipe_id, user_id, data):
    if not isinstance(data, dict) or not data:
        raise ValueError("a JSON body is required")

    if "user_id" in data:
        raise ValueError("user_id cannot be changed")

    values = {}

    for column in ("title", "ingredients", "instructions"):
        if column in data:
            values[column] = data[column]

    if "is_public" in data:
        values["is_public"] = 1 if data["is_public"] else 0

    if not values:
        raise ValueError("nothing to update")

    admin_exists = sqlalchemy.exists().where(
        User.id == user_id,
        User.role == "admin"
    )

    statement = (
        sqlalchemy.update(Recipe)
        .where(
            Recipe.id == recipe_id,
            sqlalchemy.or_(
                Recipe.user_id == user_id,
                admin_exists
            )
        )
        .values(**values)
    )

    try:
        result = db.session.execute(statement)
        db.session.commit()
    except sqlalchemy.exc.IntegrityError:
        db.session.rollback()
        raise

    if result.rowcount == 0:
        return None

    return get_recipe(recipe_id)

def delete_recipe(recipe_id, user_id):
    admin_exists = sqlalchemy.exists().where(
        User.id == user_id,
        User.role == "admin"
    )

    statement = sqlalchemy.delete(Recipe).where(
        Recipe.id == recipe_id,
        sqlalchemy.or_(
            Recipe.user_id == user_id,
            admin_exists
        )
    )

    try:
        result = db.session.execute(statement)
        db.session.commit()
    except sqlalchemy.exc.IntegrityError:
        db.session.rollback()
        raise

    return result.rowcount > 0
