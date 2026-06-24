"""Completar API de horarios y detalles.

Revision ID: f2c7a9d4e6b1
Revises: b4f2d8e6a1c3
Create Date: 2026-06-23
"""

from alembic import op
import sqlalchemy as sa


revision = "f2c7a9d4e6b1"
down_revision = "b4f2d8e6a1c3"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("horarios") as batch_op:
        batch_op.add_column(sa.Column("nombre", sa.String(150), nullable=True))
        batch_op.add_column(sa.Column("penalizaciones", sa.Text(), nullable=True))
        batch_op.add_column(
            sa.Column("activo", sa.Boolean(), nullable=False, server_default=sa.true())
        )
        batch_op.add_column(sa.Column("actualizado_por", sa.Integer(), nullable=True))
        batch_op.create_foreign_key(
            "fk_horarios_actualizado_por",
            "usuarios",
            ["actualizado_por"],
            ["id_usuario"],
        )

    op.execute(sa.text("UPDATE horarios SET nombre = 'Horario migrado'"))
    op.execute(
        sa.text(
            "UPDATE horarios SET penalizaciones = observaciones "
            "WHERE observaciones IS NOT NULL"
        )
    )
    op.execute(sa.text("UPDATE horarios SET estado = UPPER(estado)"))
    op.execute(
        sa.text(
            "UPDATE horarios SET estado = 'BORRADOR' "
            "WHERE estado NOT IN ('BORRADOR', 'GENERADO', 'APROBADO', 'CANCELADO')"
        )
    )

    with op.batch_alter_table("horarios") as batch_op:
        batch_op.alter_column(
            "nombre", existing_type=sa.String(150), nullable=False
        )
        batch_op.create_check_constraint(
            "ck_horarios_estado",
            "estado IN ('BORRADOR', 'GENERADO', 'APROBADO', 'CANCELADO')",
        )
        batch_op.create_check_constraint(
            "ck_horarios_rango_fechas", "fecha_fin >= fecha_inicio"
        )
        batch_op.drop_column("observaciones")
        batch_op.drop_column("total_penalizaciones")

    with op.batch_alter_table("horario_detalles") as batch_op:
        batch_op.add_column(sa.Column("creado_por", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("actualizado_por", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("fecha_actualizacion", sa.DateTime(), nullable=True))
        batch_op.create_foreign_key(
            "fk_horario_detalles_creado_por",
            "usuarios",
            ["creado_por"],
            ["id_usuario"],
        )
        batch_op.create_foreign_key(
            "fk_horario_detalles_actualizado_por",
            "usuarios",
            ["actualizado_por"],
            ["id_usuario"],
        )
        batch_op.drop_column("observacion")
        batch_op.drop_column("penalizacion")


def downgrade():
    with op.batch_alter_table("horario_detalles") as batch_op:
        batch_op.add_column(
            sa.Column("penalizacion", sa.Integer(), nullable=True, server_default="0")
        )
        batch_op.add_column(sa.Column("observacion", sa.Text(), nullable=True))
        batch_op.drop_constraint(
            "fk_horario_detalles_actualizado_por", type_="foreignkey"
        )
        batch_op.drop_constraint(
            "fk_horario_detalles_creado_por", type_="foreignkey"
        )
        batch_op.drop_column("fecha_actualizacion")
        batch_op.drop_column("actualizado_por")
        batch_op.drop_column("creado_por")

    with op.batch_alter_table("horarios") as batch_op:
        batch_op.add_column(
            sa.Column("total_penalizaciones", sa.Integer(), nullable=True)
        )
        batch_op.add_column(sa.Column("observaciones", sa.Text(), nullable=True))
        batch_op.drop_constraint("ck_horarios_rango_fechas", type_="check")
        batch_op.drop_constraint("ck_horarios_estado", type_="check")
        batch_op.drop_constraint("fk_horarios_actualizado_por", type_="foreignkey")
        batch_op.drop_column("actualizado_por")
        batch_op.drop_column("activo")
        batch_op.drop_column("penalizaciones")
        batch_op.drop_column("nombre")
