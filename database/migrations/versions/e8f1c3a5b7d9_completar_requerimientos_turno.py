"""Completar CRUD de requerimientos de turno.

Revision ID: e8f1c3a5b7d9
Revises: d7e4a1b9c2f0
Create Date: 2026-06-23
"""

from alembic import op
import sqlalchemy as sa


revision = "e8f1c3a5b7d9"
down_revision = "d7e4a1b9c2f0"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("requerimientos_turno") as batch_op:
        batch_op.drop_constraint(
            "uq_requerimientos_turno_fecha_turno_cargo",
            type_="unique",
        )
        batch_op.add_column(
            sa.Column("creado_por", sa.Integer(), nullable=True)
        )
        batch_op.add_column(
            sa.Column("actualizado_por", sa.Integer(), nullable=True)
        )
        batch_op.add_column(
            sa.Column(
                "activo_unico",
                sa.Integer(),
                sa.Computed(
                    "CASE WHEN activo = 1 THEN 1 ELSE NULL END",
                    persisted=True,
                ),
                nullable=True,
            )
        )
        batch_op.create_foreign_key(
            "fk_requerimientos_turno_creado_por",
            "usuarios",
            ["creado_por"],
            ["id_usuario"],
        )
        batch_op.create_foreign_key(
            "fk_requerimientos_turno_actualizado_por",
            "usuarios",
            ["actualizado_por"],
            ["id_usuario"],
        )
        batch_op.create_unique_constraint(
            "uq_requerimientos_turno_activo",
            ["fecha", "id_turno", "id_cargo", "activo_unico"],
        )
        batch_op.create_check_constraint(
            "ck_requerimientos_turno_cantidad_positiva",
            "cantidad_requerida > 0",
        )


def downgrade():
    with op.batch_alter_table("requerimientos_turno") as batch_op:
        batch_op.drop_constraint(
            "ck_requerimientos_turno_cantidad_positiva",
            type_="check",
        )
        batch_op.drop_constraint(
            "uq_requerimientos_turno_activo",
            type_="unique",
        )
        batch_op.drop_constraint(
            "fk_requerimientos_turno_actualizado_por",
            type_="foreignkey",
        )
        batch_op.drop_constraint(
            "fk_requerimientos_turno_creado_por",
            type_="foreignkey",
        )
        batch_op.drop_column("activo_unico")
        batch_op.drop_column("actualizado_por")
        batch_op.drop_column("creado_por")
        batch_op.create_unique_constraint(
            "uq_requerimientos_turno_fecha_turno_cargo",
            ["fecha", "id_turno", "id_cargo"],
        )
