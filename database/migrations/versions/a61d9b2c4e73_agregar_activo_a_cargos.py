"""Agregar activo a cargos

Revision ID: a61d9b2c4e73
Revises: f83406553e68
Create Date: 2026-06-22

"""
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision = "a61d9b2c4e73"
down_revision = "f83406553e68"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "cargos",
        sa.Column(
            "activo",
            sa.Boolean(),
            nullable=False,
            server_default=sa.true(),
        ),
    )


def downgrade():
    op.drop_column("cargos", "activo")
