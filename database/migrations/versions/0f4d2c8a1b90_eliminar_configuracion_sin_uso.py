"""Eliminar tabla configuracion sin uso vigente

Revision ID: 0f4d2c8a1b90
Revises: 9f2a7c1d4b6e
Create Date: 2026-07-10 00:00:00.000000
"""

from alembic import op
import sqlalchemy as sa


revision = "0f4d2c8a1b90"
down_revision = "9f2a7c1d4b6e"
branch_labels = None
depends_on = None


def upgrade():
    op.drop_table("configuracion")


def downgrade():
    op.create_table(
        "configuracion",
        sa.Column("id_configuracion", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("clave", sa.String(length=100), nullable=False),
        sa.Column("valor", sa.String(length=255), nullable=False),
        sa.Column("descripcion", sa.Text(), nullable=True),
        sa.Column("tipo", sa.String(length=30), nullable=False),
        sa.Column("unidad", sa.String(length=30), nullable=True),
        sa.Column("activo", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.PrimaryKeyConstraint("id_configuracion"),
        sa.UniqueConstraint("clave"),
    )
