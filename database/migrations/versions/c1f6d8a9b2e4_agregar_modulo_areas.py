"""Agregar módulo de áreas hospitalarias.

Revision ID: c1f6d8a9b2e4
Revises: f2c7a9d4e6b1
Create Date: 2026-06-29
"""

from alembic import op
import sqlalchemy as sa


revision = "c1f6d8a9b2e4"
down_revision = "f2c7a9d4e6b1"
branch_labels = None
depends_on = None


areas_table = sa.table(
    "areas",
    sa.column("nombre", sa.String),
    sa.column("descripcion", sa.Text),
    sa.column("activo", sa.Boolean),
)


def upgrade():
    op.create_table(
        "areas",
        sa.Column("id_area", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("nombre", sa.String(length=100), nullable=False),
        sa.Column("descripcion", sa.Text(), nullable=True),
        sa.Column("activo", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("fecha_creacion", sa.DateTime(), nullable=True),
        sa.Column("fecha_actualizacion", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id_area"),
        sa.UniqueConstraint("nombre"),
    )

    op.bulk_insert(
        areas_table,
        [
            {
                "nombre": "Emergencia",
                "descripcion": "Área hospitalaria para atención inmediata",
                "activo": True,
            },
            {
                "nombre": "UCI",
                "descripcion": "Unidad de cuidados intensivos",
                "activo": True,
            },
            {
                "nombre": "Pediatría",
                "descripcion": "Área de atención pediátrica",
                "activo": True,
            },
            {
                "nombre": "Hospitalización",
                "descripcion": "Área de internación y seguimiento clínico",
                "activo": True,
            },
        ],
    )

    with op.batch_alter_table("empleados") as batch_op:
        batch_op.add_column(sa.Column("id_area", sa.Integer(), nullable=True))
        batch_op.create_foreign_key(
            "fk_empleados_id_area",
            "areas",
            ["id_area"],
            ["id_area"],
        )

    with op.batch_alter_table("requerimientos_turno") as batch_op:
        batch_op.add_column(sa.Column("id_area", sa.Integer(), nullable=True))
        batch_op.create_foreign_key(
            "fk_requerimientos_turno_id_area",
            "areas",
            ["id_area"],
            ["id_area"],
        )
        batch_op.drop_constraint(
            "uq_requerimientos_turno_activo",
            type_="unique",
        )
        batch_op.create_unique_constraint(
            "uq_requerimientos_turno_activo",
            ["fecha", "id_turno", "id_cargo", "id_area", "activo_unico"],
        )

    with op.batch_alter_table("horario_detalles") as batch_op:
        batch_op.add_column(sa.Column("id_area", sa.Integer(), nullable=True))
        batch_op.create_foreign_key(
            "fk_horario_detalles_id_area",
            "areas",
            ["id_area"],
            ["id_area"],
        )


def downgrade():
    with op.batch_alter_table("horario_detalles") as batch_op:
        batch_op.drop_constraint("fk_horario_detalles_id_area", type_="foreignkey")
        batch_op.drop_column("id_area")

    with op.batch_alter_table("requerimientos_turno") as batch_op:
        batch_op.drop_constraint(
            "uq_requerimientos_turno_activo",
            type_="unique",
        )
        batch_op.create_unique_constraint(
            "uq_requerimientos_turno_activo",
            ["fecha", "id_turno", "id_cargo", "activo_unico"],
        )
        batch_op.drop_constraint(
            "fk_requerimientos_turno_id_area",
            type_="foreignkey",
        )
        batch_op.drop_column("id_area")

    with op.batch_alter_table("empleados") as batch_op:
        batch_op.drop_constraint("fk_empleados_id_area", type_="foreignkey")
        batch_op.drop_column("id_area")

    op.drop_table("areas")
