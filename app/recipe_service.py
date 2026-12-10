from .db import insert_recipe, get_all_recipes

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
