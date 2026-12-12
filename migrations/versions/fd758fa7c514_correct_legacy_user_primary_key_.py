"""Correct legacy user primary key nullability."""

from alembic import op
import sqlalchemy as sa


revision = 'fd758fa7c514'
down_revision = '557dd2b1f47f'
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table(
        'users',
        schema=None,
        table_args=(
            sa.CheckConstraint("role IN ('user', 'admin')"),
        ),
    ) as batch_op:
        batch_op.alter_column(
            'id',
            existing_type=sa.INTEGER(),
            nullable=False,
            autoincrement=True
        )


def downgrade():
    with op.batch_alter_table(
        'users',
        schema=None,
        table_args=(
            sa.CheckConstraint("role IN ('user', 'admin')"),
        ),
    ) as batch_op:
        batch_op.alter_column(
            'id',
            existing_type=sa.INTEGER(),
            nullable=True,
            autoincrement=True
        )