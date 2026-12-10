from .db import (
    insert_recipe,
    get_all_recipes,
    count_public_recipes,
    get_recipe_by_id,
    update_recipe as update_recipe_db,
    delete_recipe as delete_recipe_db,
)
from .utils import recipe_to_dict


def list_recipes():
    return get_all_recipes()


def create_recipe(data, owner_id):
    if not isinstance(data, dict) or not data.get("title") or not data.get("ingredients"):
        raise ValueError("title and ingredients are required")

    if "owner_id" in data:
        raise ValueError("owner_id is assigned by the server")

    return insert_recipe(
        data["title"],
        data["ingredients"],
        data.get("instructions", ""),
        1 if data.get("is_public", True) else 0,
        owner_id,
    )
def count_recipes():
    return {"count": count_public_recipes()}

def get_recipe(recipe_id):
    row = get_recipe_by_id(recipe_id)

    if row is None:
        return None

    return recipe_to_dict(row)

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