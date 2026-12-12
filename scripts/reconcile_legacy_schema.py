"""Reconcile the legacy Recipe Box database schema safely."""

import os
import sqlite3
from pathlib import Path


def main():
    database = os.getenv("DEV_DATABASE")

    if not database:
        raise RuntimeError("DEV_DATABASE must be configured.")

    database_path = Path(database).resolve()

    if not database_path.is_file():
        raise FileNotFoundError("Target database does not exist.")

    if not database_path.name.startswith("recipe-reconciliation-"):
        raise RuntimeError("Only rehearsal databases are permitted.")

    temp_directory = Path(os.environ["TEMP"]).resolve()

    if database_path.parent != temp_directory:
        raise RuntimeError(
            "Target must be in the temporary directory."
        )

    print("Target database:", database_path)
    print("Safety checks passed.")

    connection = sqlite3.connect(
        database_path.as_uri() + "?mode=rw",
        uri=True
    )

    try:
        connection.execute("PRAGMA foreign_keys = ON")

        if connection.execute(
            "PRAGMA foreign_keys"
        ).fetchone()[0] != 1:
            raise RuntimeError("Foreign key enforcement is disabled.")

        connection.execute("BEGIN IMMEDIATE")
        print("Transaction started.")

        integrity = connection.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]

        if integrity != "ok":
            raise RuntimeError("Database integrity check failed.")

        print("Database integrity:", integrity)

        columns = [
            row[1]
            for row in connection.execute(
                "PRAGMA table_info(recipes)"
            )
        ]

        if "owner_id" not in columns:
            raise RuntimeError("Legacy owner_id column missing.")

        if "user_id" in columns:
            raise RuntimeError("Database may already be reconciled.")

        print("Legacy schema verified.")

        schema_objects = connection.execute(
            """
            SELECT type, name, tbl_name
            FROM sqlite_master
            WHERE name NOT GLOB 'sqlite_*'
            ORDER BY type, name
            """
        ).fetchall()

        expected_objects = [
            ("table", "recipes", "recipes"),
            ("table", "users", "users")
        ]

        if schema_objects != expected_objects:
            raise RuntimeError(
                "Unexpected schema objects detected."
            )

        print("Dependent schema object audit passed.")

        user_count = connection.execute(
            "SELECT COUNT(*) FROM users"
        ).fetchone()[0]

        recipe_count = connection.execute(
            "SELECT COUNT(*) FROM recipes"
        ).fetchone()[0]

        orphan_count = connection.execute(
            """
            SELECT COUNT(*)
            FROM recipes r
            LEFT JOIN users u ON r.owner_id = u.id
            WHERE u.id IS NULL
            """
        ).fetchone()[0]

        if orphan_count != 0:
            raise RuntimeError("Orphaned recipes detected.")

        print("User count:", user_count)
        print("Recipe count:", recipe_count)
        print("Orphaned recipes:", orphan_count)

        original_users = connection.execute(
            """
            SELECT id, username, email, password_hash, role
            FROM users
            ORDER BY id
            """
        ).fetchall()

        original_recipes = connection.execute(
            """
            SELECT id, title, ingredients, instructions,
                   is_public, owner_id
            FROM recipes
            ORDER BY id
            """
        ).fetchall()

        print("User snapshot captured:", len(original_users))
        print("Recipe snapshot captured:", len(original_recipes))

        connection.execute(
            """
            CREATE TABLE recipes_new (
                id INTEGER NOT NULL PRIMARY KEY,
                title TEXT NOT NULL UNIQUE,
                ingredients TEXT NOT NULL,
                instructions TEXT NOT NULL DEFAULT '',
                is_public INTEGER NOT NULL DEFAULT 1,
                user_id INTEGER NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
            """
        )

        connection.execute(
            """
            INSERT INTO recipes_new (
                id, title, ingredients, instructions,
                is_public, user_id
            )
            SELECT id, title, ingredients, instructions,
                   is_public, owner_id
            FROM recipes
            """
        )

        print("Replacement table created.")
        print("Existing recipes copied.")

        copied_recipes = connection.execute(
            """
            SELECT id, title, ingredients, instructions,
                   is_public, user_id
            FROM recipes_new
            ORDER BY id
            """
        ).fetchall()

        if copied_recipes != original_recipes:
            raise RuntimeError(
                "Recipe data preservation check failed."
            )

        print("Copied recipe contents verified.")

        connection.execute("DROP TABLE recipes")

        connection.execute(
            "ALTER TABLE recipes_new RENAME TO recipes"
        )

        print("Legacy table replaced.")

        final_users = connection.execute(
            """
            SELECT id, username, email, password_hash, role
            FROM users
            ORDER BY id
            """
        ).fetchall()

        final_recipes = connection.execute(
            """
            SELECT id, title, ingredients, instructions,
                   is_public, user_id
            FROM recipes
            ORDER BY id
            """
        ).fetchall()

        if final_users != original_users:
            raise RuntimeError("User data preservation failed.")

        if final_recipes != original_recipes:
            raise RuntimeError("Recipe data preservation failed.")

        print("All user records preserved:", len(final_users))
        print("All recipe records preserved:", len(final_recipes))

        foreign_keys_enabled = connection.execute(
            "PRAGMA foreign_keys"
        ).fetchone()[0]

        if foreign_keys_enabled != 1:
            raise RuntimeError("Foreign key enforcement is disabled.")

        foreign_key_errors = connection.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()

        if foreign_key_errors:
            raise RuntimeError("Foreign key violations detected.")

        final_integrity = connection.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]

        if final_integrity != "ok":
            raise RuntimeError("Final database integrity check failed.")

        print("Foreign key enforcement: enabled")
        print("Foreign key violations: 0")
        print("Final database integrity:", final_integrity)

        if os.getenv("RECONCILE_APPLY") == "1":
            connection.commit()
            print("Transaction committed.")
        else:
            connection.rollback()
            print("Dry run successful.")
            print("All changes rolled back.")

    except Exception:
        connection.rollback()
        print("Transaction rolled back.")
        raise

    finally:
        connection.close()


if __name__ == "__main__":
    main()