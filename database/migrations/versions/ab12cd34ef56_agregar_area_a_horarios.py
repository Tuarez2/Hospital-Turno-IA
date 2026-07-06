"""Agregar area a horarios.

Revision ID: ab12cd34ef56
Revises: c1f6d8a9b2e4
Create Date: 2026-07-04
"""

from alembic import op
import sqlalchemy as sa


revision = "ab12cd34ef56"
down_revision = "c1f6d8a9b2e4"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("horarios") as batch_op:
        batch_op.add_column(sa.Column("id_area", sa.Integer(), nullable=True))
        batch_op.create_foreign_key(
            "fk_horarios_id_area",
            "areas",
            ["id_area"],
            ["id_area"],
        )
        batch_op.create_index(
            "ix_horarios_area_rango_estado",
            ["id_area", "fecha_inicio", "fecha_fin", "estado", "activo"],
        )


def downgrade():
    with op.batch_alter_table("horarios") as batch_op:
        batch_op.drop_index("ix_horarios_area_rango_estado")
        batch_op.drop_constraint("fk_horarios_id_area", type_="foreignkey")
        batch_op.drop_column("id_area")
