"""Agregar auditoría a disponibilidades.

Revision ID: d7e4a1b9c2f0
Revises: c9a9d3fccbeb
Create Date: 2026-06-23
"""

from alembic import op
import sqlalchemy as sa


revision = "d7e4a1b9c2f0"
down_revision = "c9a9d3fccbeb"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("disponibilidades") as batch_op:
        batch_op.add_column(
            sa.Column("creado_por", sa.Integer(), nullable=True)
        )
        batch_op.add_column(
            sa.Column("actualizado_por", sa.Integer(), nullable=True)
        )
        batch_op.create_foreign_key(
            "fk_disponibilidades_creado_por",
            "usuarios",
            ["creado_por"],
            ["id_usuario"],
        )
        batch_op.create_foreign_key(
            "fk_disponibilidades_actualizado_por",
            "usuarios",
            ["actualizado_por"],
            ["id_usuario"],
        )


def downgrade():
    with op.batch_alter_table("disponibilidades") as batch_op:
        batch_op.drop_constraint(
            "fk_disponibilidades_actualizado_por",
            type_="foreignkey",
        )
        batch_op.drop_constraint(
            "fk_disponibilidades_creado_por",
            type_="foreignkey",
        )
        batch_op.drop_column("actualizado_por")
        batch_op.drop_column("creado_por")
