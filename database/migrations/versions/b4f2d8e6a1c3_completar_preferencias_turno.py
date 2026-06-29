"""Completar CRUD de preferencias de turno.

Revision ID: b4f2d8e6a1c3
Revises: e8f1c3a5b7d9
Create Date: 2026-06-23
"""

from alembic import op
import sqlalchemy as sa


revision = "b4f2d8e6a1c3"
down_revision = "e8f1c3a5b7d9"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("preferencias_turno") as batch_op:
        batch_op.drop_constraint(
            "fk_preferencias_turno_empleado",
            type_="foreignkey",
        )
        batch_op.drop_constraint(
            "uq_preferencias_turno_empleado_turno",
            type_="unique",
        )
        batch_op.alter_column(
            "nivel_preferencia",
            new_column_name="peso",
            existing_type=sa.Integer(),
            existing_nullable=False,
        )
        batch_op.add_column(
            sa.Column(
                "tipo_preferencia",
                sa.String(length=20),
                nullable=False,
                server_default="PREFERIDO",
            )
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
            "fk_preferencias_turno_creado_por",
            "usuarios",
            ["creado_por"],
            ["id_usuario"],
        )
        batch_op.create_foreign_key(
            "fk_preferencias_turno_actualizado_por",
            "usuarios",
            ["actualizado_por"],
            ["id_usuario"],
        )

    op.execute(
        sa.text(
            "UPDATE preferencias_turno SET peso = 1 WHERE peso <= 0"
        )
    )

    with op.batch_alter_table("preferencias_turno") as batch_op:
        batch_op.alter_column(
            "tipo_preferencia",
            existing_type=sa.String(length=20),
            existing_nullable=False,
            server_default=None,
        )
        batch_op.create_unique_constraint(
            "uq_preferencias_turno_activa",
            ["id_empleado", "id_turno", "activo_unico"],
        )
        batch_op.create_foreign_key(
            "fk_preferencias_turno_empleado",
            "empleados",
            ["id_empleado"],
            ["id_empleado"],
        )
        batch_op.create_check_constraint(
            "ck_preferencias_turno_tipo",
            "tipo_preferencia IN ('PREFERIDO', 'EVITAR')",
        )
        batch_op.create_check_constraint(
            "ck_preferencias_turno_peso_positivo",
            "peso > 0",
        )


def downgrade():
    with op.batch_alter_table("preferencias_turno") as batch_op:
        batch_op.drop_constraint(
            "fk_preferencias_turno_empleado",
            type_="foreignkey",
        )
        batch_op.drop_constraint(
            "ck_preferencias_turno_peso_positivo",
            type_="check",
        )
        batch_op.drop_constraint(
            "ck_preferencias_turno_tipo",
            type_="check",
        )
        batch_op.drop_constraint(
            "uq_preferencias_turno_activa",
            type_="unique",
        )
        batch_op.drop_constraint(
            "fk_preferencias_turno_actualizado_por",
            type_="foreignkey",
        )
        batch_op.drop_constraint(
            "fk_preferencias_turno_creado_por",
            type_="foreignkey",
        )
        batch_op.drop_column("activo_unico")
        batch_op.drop_column("actualizado_por")
        batch_op.drop_column("creado_por")
        batch_op.drop_column("tipo_preferencia")
        batch_op.alter_column(
            "peso",
            new_column_name="nivel_preferencia",
            existing_type=sa.Integer(),
            existing_nullable=False,
        )
        batch_op.create_unique_constraint(
            "uq_preferencias_turno_empleado_turno",
            ["id_empleado", "id_turno"],
        )
        batch_op.create_foreign_key(
            "fk_preferencias_turno_empleado",
            "empleados",
            ["id_empleado"],
            ["id_empleado"],
        )
