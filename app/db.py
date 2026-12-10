import sqlite3
from flask import g, current_app
from .utils import recipe_to_dict


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db

def count_public_recipes():
    row = get_db().execute(
        "SELECT COUNT(*) AS total FROM recipes WHERE is_public = 1"
    ).fetchone()

    return row["total"]

def get_all_recipes():
    rows = get_db().execute(
        "SELECT * FROM recipes ORDER BY id"
    ).fetchall()
    return [recipe_to_dict(row) for row in rows]

def insert_recipe(title, ingredients, instructions, is_public, owner_id):
    db = get_db()

    try:
        cur = db.execute(
            "INSERT INTO recipes "
            "(title, ingredients, instructions, is_public, owner_id) "
            "VALUES (?, ?, ?, ?, ?)",
            (title, ingredients, instructions, is_public, owner_id),
        )
        db.commit()

    except sqlite3.IntegrityError:
        db.rollback()
        raise

    row = db.execute(
        "SELECT * FROM recipes WHERE id = ?",
        (cur.lastrowid,)
    ).fetchone()

    return recipe_to_dict(row)

def get_user_by_id(user_id):
    return get_db().execute(
        "SELECT id, role FROM users WHERE id = ?",
        (user_id,),
    ).fetchone()


def get_recipe_by_id(recipe_id):
    return get_db().execute(
        "SELECT * FROM recipes WHERE id = ?",
        (recipe_id,),
    ).fetchone()

def get_user_by_username(username):
    return get_db().execute(
        "SELECT id, username, email, password_hash, role "
        "FROM users WHERE username = ?",
        (username,),
    ).fetchone()


def insert_user(username, email, password_hash):
    db = get_db()

    try:
        cur = db.execute(
            """
            INSERT INTO users
            (username, email, password_hash, role)
            VALUES (?, ?, ?, ?)
            """,
            (username, email, password_hash, "user"),
        )
        db.commit()

    except sqlite3.IntegrityError:
        db.rollback()
        raise

    return cur.lastrowid

def update_recipe(recipe_id, user_id, fields, values):
    db = get_db()

    try:
        cur = db.execute(
            f"UPDATE recipes SET {', '.join(fields)} "
            "WHERE id = ? AND (owner_id = ? OR EXISTS "
            "(SELECT 1 FROM users WHERE id = ? AND role = 'admin'))",
            [*values, recipe_id, user_id, user_id],
        )
        db.commit()

    except sqlite3.IntegrityError:
        db.rollback()
        raise

    if cur.rowcount == 0:
        return None

    return get_recipe_by_id(recipe_id)

def delete_recipe(recipe_id, user_id):
    db = get_db()

    cur = db.execute(
        "DELETE FROM recipes "
        "WHERE id = ? AND (owner_id = ? OR EXISTS "
        "(SELECT 1 FROM users WHERE id = ? AND role = 'admin'))",
        (recipe_id, user_id, user_id),
    )

    db.commit()

    return cur.rowcount > 0

def init_db(app):
    with app.app_context():
        db = get_db()

        db.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY,
                username TEXT NOT NULL UNIQUE,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'user'
                    CHECK (role IN ('user', 'admin'))
            );

            CREATE TABLE IF NOT EXISTS recipes (
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL UNIQUE,
                ingredients TEXT NOT NULL,
                instructions TEXT NOT NULL DEFAULT '',
                is_public INTEGER NOT NULL DEFAULT 1,
                owner_id INTEGER NOT NULL DEFAULT 1
            );
        """)

        db.commit()