"""Ampliar trazabilidad de generaciones IA.

Revision ID: d3b7c9a2f4e1
Revises: ab12cd34ef56
Create Date: 2026-07-08
"""

from alembic import op
import sqlalchemy as sa


revision = "d3b7c9a2f4e1"
down_revision = "ab12cd34ef56"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("generaciones_ia") as batch_op:
        batch_op.add_column(sa.Column("id_usuario", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("id_area", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("id_horario", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("parametros", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("resultado", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("fitness_final", sa.Numeric(10, 4), nullable=True))
        batch_op.add_column(sa.Column("cobertura_porcentaje", sa.Numeric(5, 2), nullable=True))
        batch_op.add_column(sa.Column("total_empleados", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("total_turnos", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("total_requerimientos", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("total_asignaciones", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("total_conflictos", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("tiempo_ejecucion_ms", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("mensaje", sa.Text(), nullable=True))
        batch_op.alter_column(
            "fecha_inicio",
            existing_type=sa.Date(),
            nullable=True,
        )
        batch_op.alter_column(
            "fecha_fin",
            existing_type=sa.Date(),
            nullable=True,
        )
        batch_op.create_foreign_key(
            "fk_generaciones_ia_usuario",
            "usuarios",
            ["id_usuario"],
            ["id_usuario"],
        )
        batch_op.create_foreign_key(
            "fk_generaciones_ia_area",
            "areas",
            ["id_area"],
            ["id_area"],
        )
        batch_op.create_foreign_key(
            "fk_generaciones_ia_horario",
            "horarios",
            ["id_horario"],
            ["id_horario"],
        )
        batch_op.create_index(
            "ix_generaciones_ia_area_estado_fecha",
            ["id_area", "estado", "fecha_generacion"],
        )

    op.execute(
        sa.text(
            "UPDATE generaciones_ia "
            "SET fitness_final = fitness "
            "WHERE fitness_final IS NULL AND fitness IS NOT NULL"
        )
    )
    op.execute(
        sa.text(
            "UPDATE generaciones_ia "
            "SET tiempo_ejecucion_ms = ROUND(tiempo_ejecucion_seg * 1000) "
            "WHERE tiempo_ejecucion_ms IS NULL "
            "AND tiempo_ejecucion_seg IS NOT NULL"
        )
    )
    op.execute(
        sa.text(
            "UPDATE generaciones_ia "
            "SET mensaje = observaciones "
            "WHERE mensaje IS NULL AND observaciones IS NOT NULL"
        )
    )


def downgrade():
    with op.batch_alter_table("generaciones_ia") as batch_op:
        batch_op.drop_index("ix_generaciones_ia_area_estado_fecha")
        batch_op.drop_constraint("fk_generaciones_ia_horario", type_="foreignkey")
        batch_op.drop_constraint("fk_generaciones_ia_area", type_="foreignkey")
        batch_op.drop_constraint("fk_generaciones_ia_usuario", type_="foreignkey")
        batch_op.alter_column(
            "fecha_fin",
            existing_type=sa.Date(),
            nullable=False,
        )
        batch_op.alter_column(
            "fecha_inicio",
            existing_type=sa.Date(),
            nullable=False,
        )
        batch_op.drop_column("mensaje")
        batch_op.drop_column("tiempo_ejecucion_ms")
        batch_op.drop_column("total_conflictos")
        batch_op.drop_column("total_asignaciones")
        batch_op.drop_column("total_requerimientos")
        batch_op.drop_column("total_turnos")
        batch_op.drop_column("total_empleados")
        batch_op.drop_column("cobertura_porcentaje")
        batch_op.drop_column("fitness_final")
        batch_op.drop_column("resultado")
        batch_op.drop_column("parametros")
        batch_op.drop_column("id_horario")
        batch_op.drop_column("id_area")
        batch_op.drop_column("id_usuario")
