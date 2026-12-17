"""Create users table.

Revision ID: a92cbca4179d
Create Date: 2026-12-17 13:13:41.383680
"""
from alembic import op
import sqlalchemy as sa


revision = "a92cbca4179d"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("email", sa.Text(), nullable=False),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
    )


def downgrade():
    op.drop_table("users")
