"""Agregar soporte de requerimientos globales.

Revision ID: 9f2a7c1d4b6e
Revises: d3b7c9a2f4e1
Create Date: 2026-07-08
"""

from alembic import op
import sqlalchemy as sa


revision = "9f2a7c1d4b6e"
down_revision = "d3b7c9a2f4e1"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("requerimientos_turno") as batch_op:
        batch_op.drop_constraint(
            "uq_requerimientos_turno_activo",
            type_="unique",
        )
        batch_op.add_column(
            sa.Column(
                "tipo_requerimiento",
                sa.String(length=20),
                nullable=False,
                server_default="FECHA",
            )
        )
        batch_op.add_column(sa.Column("dia_semana", sa.Integer(), nullable=True))
        batch_op.alter_column("fecha", existing_type=sa.Date(), nullable=True)
        batch_op.create_check_constraint(
            "ck_requerimientos_turno_tipo",
            "tipo_requerimiento IN ('GLOBAL', 'FECHA')",
        )
        batch_op.create_check_constraint(
            "ck_requerimientos_turno_dia_semana",
            "dia_semana IS NULL OR (dia_semana >= 1 AND dia_semana <= 7)",
        )
        batch_op.create_unique_constraint(
            "uq_requerimientos_turno_activo",
            [
                "tipo_requerimiento",
                "fecha",
                "id_turno",
                "id_cargo",
                "id_area",
                "activo_unico",
            ],
        )


def downgrade():
    with op.batch_alter_table("requerimientos_turno") as batch_op:
        batch_op.drop_constraint(
            "uq_requerimientos_turno_activo",
            type_="unique",
        )
        batch_op.drop_constraint(
            "ck_requerimientos_turno_dia_semana",
            type_="check",
        )
        batch_op.drop_constraint("ck_requerimientos_turno_tipo", type_="check")
        batch_op.alter_column("fecha", existing_type=sa.Date(), nullable=False)
        batch_op.drop_column("dia_semana")
        batch_op.drop_column("tipo_requerimiento")
        batch_op.create_unique_constraint(
            "uq_requerimientos_turno_activo",
            ["fecha", "id_turno", "id_cargo", "id_area", "activo_unico"],
        )
