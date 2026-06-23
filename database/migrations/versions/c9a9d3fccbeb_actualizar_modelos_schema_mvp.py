"""Actualizar modelos al esquema MVP.

Revision ID: c9a9d3fccbeb
Revises: a61d9b2c4e73
Create Date: 2026-06-22 21:44:25.133192
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql


revision = "c9a9d3fccbeb"
down_revision = "a61d9b2c4e73"
branch_labels = None
depends_on = None


def _has_table(table_name):
    """Permite reanudar la migración si create_all creó tablas nuevas."""
    return sa.inspect(op.get_bind()).has_table(table_name)


def _row_count(table_name):
    return op.get_bind().execute(
        sa.text(f"SELECT COUNT(*) FROM `{table_name}`")
    ).scalar_one()


def _preflight_upgrade():
    # El esquema nuevo exige id_turno, que no existe en la tabla anterior.
    # Detenerse es más seguro que inventar el turno o borrar disponibilidades.
    if _has_table("disponibilidad") and _row_count("disponibilidad"):
        raise RuntimeError(
            "La tabla disponibilidad contiene datos. Asigne un id_turno a "
            "cada registro antes de ejecutar esta migración."
        )

    duplicate_turnos = op.get_bind().execute(
        sa.text(
            "SELECT COUNT(*) FROM ("
            "SELECT nombre FROM turnos GROUP BY nombre HAVING COUNT(*) > 1"
            ") AS nombres_duplicados"
        )
    ).scalar_one()
    if duplicate_turnos:
        raise RuntimeError(
            "Existen nombres de turno duplicados; deben corregirse antes "
            "de crear la restricción única."
        )


def _create_disponibilidades():
    if _has_table("disponibilidades"):
        return

    op.create_table(
        "disponibilidades",
        sa.Column("id_disponibilidad", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("id_empleado", sa.Integer(), nullable=False),
        sa.Column("fecha", sa.Date(), nullable=False),
        sa.Column("id_turno", sa.Integer(), nullable=False),
        sa.Column(
            "disponible",
            sa.Boolean(),
            nullable=False,
            server_default=sa.true(),
        ),
        sa.Column("motivo", sa.Text(), nullable=True),
        sa.Column("fecha_creacion", sa.DateTime(), nullable=True),
        sa.Column("fecha_actualizacion", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(
            ["id_empleado"],
            ["empleados.id_empleado"],
            name="fk_disponibilidades_empleado",
        ),
        sa.ForeignKeyConstraint(
            ["id_turno"],
            ["turnos.id_turno"],
            name="fk_disponibilidades_turno",
        ),
        sa.PrimaryKeyConstraint("id_disponibilidad"),
        sa.UniqueConstraint(
            "id_empleado",
            "fecha",
            "id_turno",
            name="uq_disponibilidades_empleado_fecha_turno",
        ),
    )


def _create_horario_detalles():
    if _has_table("horario_detalles"):
        return

    op.create_table(
        "horario_detalles",
        sa.Column("id_detalle", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("id_horario", sa.Integer(), nullable=False),
        sa.Column("fecha", sa.Date(), nullable=False),
        sa.Column("id_turno", sa.Integer(), nullable=False),
        sa.Column("id_empleado", sa.Integer(), nullable=False),
        sa.Column("id_cargo", sa.Integer(), nullable=False),
        sa.Column("penalizacion", sa.Integer(), nullable=True, server_default="0"),
        sa.Column("observacion", sa.Text(), nullable=True),
        sa.Column("fecha_creacion", sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(
            ["id_horario"],
            ["horarios.id_horario"],
            name="fk_horario_detalles_horario",
        ),
        sa.ForeignKeyConstraint(
            ["id_turno"],
            ["turnos.id_turno"],
            name="fk_horario_detalles_turno",
        ),
        sa.ForeignKeyConstraint(
            ["id_empleado"],
            ["empleados.id_empleado"],
            name="fk_horario_detalles_empleado",
        ),
        sa.ForeignKeyConstraint(
            ["id_cargo"],
            ["cargos.id_cargo"],
            name="fk_horario_detalles_cargo",
        ),
        sa.PrimaryKeyConstraint("id_detalle"),
        sa.UniqueConstraint(
            "id_horario",
            "fecha",
            "id_turno",
            "id_empleado",
            name="uq_horario_detalles_horario_fecha_turno_empleado",
        ),
    )


def upgrade():
    _preflight_upgrade()
    _create_disponibilidades()
    _create_horario_detalles()

    # La tabla antigua está vacía (validado arriba) y no puede convertirse
    # automáticamente porque carece de id_turno.
    if _has_table("disponibilidad"):
        op.drop_table("disponibilidad")

    with op.batch_alter_table("cargos") as batch_op:
        batch_op.add_column(sa.Column("creado_por", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("actualizado_por", sa.Integer(), nullable=True))
        batch_op.create_foreign_key(
            "fk_cargos_creado_por",
            "usuarios",
            ["creado_por"],
            ["id_usuario"],
        )
        batch_op.create_foreign_key(
            "fk_cargos_actualizado_por",
            "usuarios",
            ["actualizado_por"],
            ["id_usuario"],
        )

    with op.batch_alter_table("empleados") as batch_op:
        batch_op.alter_column(
            "horas_contratadas",
            existing_type=mysql.INTEGER(),
            type_=sa.Numeric(precision=5, scale=2),
            existing_nullable=False,
            server_default="40.00",
        )
        batch_op.alter_column(
            "horas_maximas_semana",
            existing_type=mysql.INTEGER(),
            type_=sa.Numeric(precision=5, scale=2),
            existing_nullable=False,
            server_default="48.00",
        )
        batch_op.alter_column(
            "fecha_ingreso",
            existing_type=sa.Date(),
            nullable=True,
        )

    # Conservar las asignaciones del esquema antiguo como detalles de una
    # cabecera de un solo día.
    op.execute(
        sa.text(
            "INSERT INTO horario_detalles "
            "(id_horario, fecha, id_turno, id_empleado, id_cargo, "
            "penalizacion, observacion, fecha_creacion) "
            "SELECT h.id_horario, h.fecha, h.id_turno, h.id_empleado, "
            "e.id_cargo, 0, h.observaciones, h.fecha_creacion "
            "FROM horarios AS h "
            "JOIN empleados AS e ON e.id_empleado = h.id_empleado "
            "LEFT JOIN horario_detalles AS d "
            "ON d.id_horario = h.id_horario "
            "AND d.fecha = h.fecha "
            "AND d.id_turno = h.id_turno "
            "AND d.id_empleado = h.id_empleado "
            "WHERE d.id_detalle IS NULL"
        )
    )

    with op.batch_alter_table("horarios") as batch_op:
        batch_op.add_column(sa.Column("fecha_inicio", sa.Date(), nullable=True))
        batch_op.add_column(sa.Column("fecha_fin", sa.Date(), nullable=True))
        batch_op.add_column(
            sa.Column("fitness_score", sa.Numeric(10, 2), nullable=True)
        )
        batch_op.add_column(sa.Column("total_penalizaciones", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("creado_por", sa.Integer(), nullable=True))

    op.execute(
        sa.text(
            "UPDATE horarios SET fecha_inicio = fecha, fecha_fin = fecha, "
            "creado_por = generado_por"
        )
    )

    with op.batch_alter_table("horarios") as batch_op:
        batch_op.alter_column(
            "fecha_inicio",
            existing_type=sa.Date(),
            nullable=False,
        )
        batch_op.alter_column(
            "fecha_fin",
            existing_type=sa.Date(),
            nullable=False,
        )
        # En MySQL se eliminan primero las FK que dependen de los índices.
        batch_op.drop_constraint("horarios_ibfk_1", type_="foreignkey")
        batch_op.drop_constraint("horarios_ibfk_2", type_="foreignkey")
        batch_op.drop_constraint("horarios_ibfk_3", type_="foreignkey")
        batch_op.drop_constraint("horarios_ibfk_4", type_="foreignkey")
        batch_op.drop_index("uq_empleado_fecha_turno")
        batch_op.drop_index("ix_fecha")
        batch_op.drop_index("ix_generacion")
        batch_op.create_foreign_key(
            "fk_horarios_creado_por",
            "usuarios",
            ["creado_por"],
            ["id_usuario"],
        )
        batch_op.drop_column("id_turno")
        batch_op.drop_column("id_generacion")
        batch_op.drop_column("generado_por")
        batch_op.drop_column("fecha")
        batch_op.drop_column("id_empleado")

    with op.batch_alter_table("preferencias_turno") as batch_op:
        batch_op.alter_column(
            "prioridad",
            new_column_name="nivel_preferencia",
            existing_type=sa.Integer(),
            existing_nullable=False,
            server_default="0",
        )
        batch_op.add_column(
            sa.Column("activo", sa.Boolean(), nullable=False, server_default=sa.true())
        )
        batch_op.add_column(sa.Column("fecha_creacion", sa.DateTime(), nullable=True))
        batch_op.add_column(
            sa.Column("fecha_actualizacion", sa.DateTime(), nullable=True)
        )
        batch_op.drop_constraint("preferencias_turno_ibfk_1", type_="foreignkey")
        batch_op.drop_index("uq_empleado_turno")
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

    with op.batch_alter_table("requerimientos_turno") as batch_op:
        batch_op.add_column(sa.Column("fecha", sa.Date(), nullable=True))
        batch_op.alter_column(
            "cantidad",
            new_column_name="cantidad_requerida",
            existing_type=sa.Integer(),
            existing_nullable=False,
        )
        batch_op.add_column(
            sa.Column("activo", sa.Boolean(), nullable=False, server_default=sa.true())
        )
        batch_op.add_column(sa.Column("fecha_creacion", sa.DateTime(), nullable=True))
        batch_op.add_column(
            sa.Column("fecha_actualizacion", sa.DateTime(), nullable=True)
        )

    op.execute(sa.text("UPDATE requerimientos_turno SET fecha = CURRENT_DATE()"))

    with op.batch_alter_table("requerimientos_turno") as batch_op:
        batch_op.alter_column("fecha", existing_type=sa.Date(), nullable=False)
        batch_op.drop_constraint("requerimientos_turno_ibfk_2", type_="foreignkey")
        batch_op.drop_index("uq_turno_cargo")
        batch_op.create_unique_constraint(
            "uq_requerimientos_turno_fecha_turno_cargo",
            ["fecha", "id_turno", "id_cargo"],
        )
        batch_op.create_foreign_key(
            "fk_requerimientos_turno_turno",
            "turnos",
            ["id_turno"],
            ["id_turno"],
        )

    with op.batch_alter_table("roles") as batch_op:
        batch_op.add_column(
            sa.Column("activo", sa.Boolean(), nullable=False, server_default=sa.true())
        )
        batch_op.add_column(sa.Column("fecha_creacion", sa.DateTime(), nullable=True))
        batch_op.add_column(
            sa.Column("fecha_actualizacion", sa.DateTime(), nullable=True)
        )

    with op.batch_alter_table("turnos") as batch_op:
        batch_op.add_column(sa.Column("duracion_horas", sa.Numeric(4, 2), nullable=True))
        batch_op.add_column(
            sa.Column(
                "cruza_medianoche",
                sa.Boolean(),
                nullable=False,
                server_default=sa.false(),
            )
        )
        batch_op.add_column(sa.Column("creado_por", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("actualizado_por", sa.Integer(), nullable=True))

    op.execute(
        sa.text(
            "UPDATE turnos SET "
            "cruza_medianoche = (hora_fin < hora_inicio), "
            "duracion_horas = ROUND((TIME_TO_SEC(hora_fin) - "
            "TIME_TO_SEC(hora_inicio) + IF(hora_fin < hora_inicio, 86400, 0)) "
            "/ 3600, 2)"
        )
    )

    with op.batch_alter_table("turnos") as batch_op:
        batch_op.alter_column(
            "duracion_horas",
            existing_type=sa.Numeric(4, 2),
            nullable=False,
        )
        batch_op.create_unique_constraint("uq_turnos_nombre", ["nombre"])
        batch_op.create_foreign_key(
            "fk_turnos_creado_por",
            "usuarios",
            ["creado_por"],
            ["id_usuario"],
        )
        batch_op.create_foreign_key(
            "fk_turnos_actualizado_por",
            "usuarios",
            ["actualizado_por"],
            ["id_usuario"],
        )
        batch_op.drop_column("color")


def downgrade():
    # Este downgrade solo es seguro antes de empezar a usar las nuevas tablas.
    protected_tables = ("disponibilidades", "horario_detalles", "horarios")
    populated = [
        table
        for table in protected_tables
        if _has_table(table) and _row_count(table)
    ]
    if populated:
        raise RuntimeError(
            "Downgrade bloqueado para evitar pérdida de datos en: "
            + ", ".join(populated)
        )

    with op.batch_alter_table("turnos") as batch_op:
        batch_op.add_column(sa.Column("color", mysql.VARCHAR(20), nullable=True))
        batch_op.drop_constraint("fk_turnos_actualizado_por", type_="foreignkey")
        batch_op.drop_constraint("fk_turnos_creado_por", type_="foreignkey")
        batch_op.drop_constraint("uq_turnos_nombre", type_="unique")
        batch_op.drop_column("actualizado_por")
        batch_op.drop_column("creado_por")
        batch_op.drop_column("cruza_medianoche")
        batch_op.drop_column("duracion_horas")

    with op.batch_alter_table("roles") as batch_op:
        batch_op.drop_column("fecha_actualizacion")
        batch_op.drop_column("fecha_creacion")
        batch_op.drop_column("activo")

    with op.batch_alter_table("requerimientos_turno") as batch_op:
        batch_op.drop_constraint("fk_requerimientos_turno_turno", type_="foreignkey")
        batch_op.drop_constraint(
            "uq_requerimientos_turno_fecha_turno_cargo",
            type_="unique",
        )
        batch_op.create_unique_constraint(
            "uq_turno_cargo", ["id_turno", "id_cargo"]
        )
        batch_op.create_foreign_key(
            "requerimientos_turno_ibfk_2",
            "turnos",
            ["id_turno"],
            ["id_turno"],
        )
        batch_op.alter_column(
            "cantidad_requerida",
            new_column_name="cantidad",
            existing_type=sa.Integer(),
            existing_nullable=False,
        )
        batch_op.drop_column("fecha_actualizacion")
        batch_op.drop_column("fecha_creacion")
        batch_op.drop_column("activo")
        batch_op.drop_column("fecha")

    with op.batch_alter_table("preferencias_turno") as batch_op:
        batch_op.drop_constraint("fk_preferencias_turno_empleado", type_="foreignkey")
        batch_op.drop_constraint(
            "uq_preferencias_turno_empleado_turno", type_="unique"
        )
        batch_op.create_unique_constraint(
            "uq_empleado_turno", ["id_empleado", "id_turno"]
        )
        batch_op.create_foreign_key(
            "preferencias_turno_ibfk_1",
            "empleados",
            ["id_empleado"],
            ["id_empleado"],
        )
        batch_op.alter_column(
            "nivel_preferencia",
            new_column_name="prioridad",
            existing_type=sa.Integer(),
            existing_nullable=False,
        )
        batch_op.drop_column("fecha_actualizacion")
        batch_op.drop_column("fecha_creacion")
        batch_op.drop_column("activo")

    with op.batch_alter_table("horarios") as batch_op:
        batch_op.add_column(sa.Column("id_empleado", sa.Integer(), nullable=False))
        batch_op.add_column(sa.Column("id_turno", sa.Integer(), nullable=False))
        batch_op.add_column(sa.Column("id_generacion", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("fecha", sa.Date(), nullable=False))
        batch_op.add_column(sa.Column("generado_por", sa.Integer(), nullable=False))
        batch_op.drop_constraint("fk_horarios_creado_por", type_="foreignkey")
        batch_op.create_foreign_key(
            "horarios_ibfk_1", "usuarios", ["generado_por"], ["id_usuario"]
        )
        batch_op.create_foreign_key(
            "horarios_ibfk_2", "empleados", ["id_empleado"], ["id_empleado"]
        )
        batch_op.create_foreign_key(
            "horarios_ibfk_3",
            "generaciones_ia",
            ["id_generacion"],
            ["id_generacion"],
        )
        batch_op.create_foreign_key(
            "horarios_ibfk_4", "turnos", ["id_turno"], ["id_turno"]
        )
        batch_op.create_index(
            "uq_empleado_fecha_turno",
            ["id_empleado", "fecha", "id_turno"],
            unique=True,
        )
        batch_op.create_index("ix_generacion", ["id_generacion"], unique=False)
        batch_op.create_index("ix_fecha", ["fecha"], unique=False)
        batch_op.drop_column("creado_por")
        batch_op.drop_column("total_penalizaciones")
        batch_op.drop_column("fitness_score")
        batch_op.drop_column("fecha_fin")
        batch_op.drop_column("fecha_inicio")

    with op.batch_alter_table("empleados") as batch_op:
        batch_op.alter_column(
            "fecha_ingreso", existing_type=sa.Date(), nullable=False
        )
        batch_op.alter_column(
            "horas_maximas_semana",
            existing_type=sa.Numeric(5, 2),
            type_=mysql.INTEGER(),
            existing_nullable=False,
        )
        batch_op.alter_column(
            "horas_contratadas",
            existing_type=sa.Numeric(5, 2),
            type_=mysql.INTEGER(),
            existing_nullable=False,
        )

    with op.batch_alter_table("cargos") as batch_op:
        batch_op.drop_constraint("fk_cargos_actualizado_por", type_="foreignkey")
        batch_op.drop_constraint("fk_cargos_creado_por", type_="foreignkey")
        batch_op.drop_column("actualizado_por")
        batch_op.drop_column("creado_por")

    if _has_table("horario_detalles"):
        op.drop_table("horario_detalles")
    if _has_table("disponibilidades"):
        op.drop_table("disponibilidades")

    op.create_table(
        "disponibilidad",
        sa.Column("id_disponibilidad", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("id_empleado", sa.Integer(), nullable=False),
        sa.Column("fecha", sa.Date(), nullable=False),
        sa.Column("disponible", sa.Boolean(), nullable=False),
        sa.Column("observacion", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(
            ["id_empleado"],
            ["empleados.id_empleado"],
            name="disponibilidad_ibfk_1",
        ),
        sa.PrimaryKeyConstraint("id_disponibilidad"),
        sa.UniqueConstraint(
            "id_empleado", "fecha", name="uq_empleado_fecha"
        ),
    )
