"""Elimina datos simulados de bases locales de OptiShift AI.

Este script pertenece a herramientas operativas. Limpia registros de demo sin
romper catálogos referenciados, desactivándolos cuando no pueden eliminarse.
"""

import sys
from pathlib import Path

from sqlalchemy import or_


ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app import app
from database.connection import db
from models.area import Area
from models.cargo import Cargo
from models.disponibilidad import Disponibilidad
from models.empleado import Empleado
from models.horario import Horario
from models.horario_detalle import HorarioDetalle
from models.preferencia_turno import PreferenciaTurno
from models.requerimiento_turno import RequerimientoTurno
from models.solicitud_permiso import SolicitudPermiso
from models.turno import Turno
from models.usuario import Usuario


def _count_and_delete(query, label, stats):
    """Elimina registros de una consulta y registra cuántos se afectaron."""

    items = query.all()
    for item in items:
        db.session.delete(item)
    stats[label] = len(items)
    return items


def _catalog_has_references(item):
    """Detecta si un catálogo tiene dependencias que impiden borrado físico."""

    if isinstance(item, Area):
        return any(
            query.count()
            for query in (
                Empleado.query.filter_by(id_area=item.id_area),
                Horario.query.filter_by(id_area=item.id_area),
                HorarioDetalle.query.filter_by(id_area=item.id_area),
                RequerimientoTurno.query.filter_by(id_area=item.id_area),
            )
        )
    if isinstance(item, Cargo):
        return any(
            query.count()
            for query in (
                Empleado.query.filter_by(id_cargo=item.id_cargo),
                HorarioDetalle.query.filter_by(id_cargo=item.id_cargo),
                RequerimientoTurno.query.filter_by(id_cargo=item.id_cargo),
            )
        )
    if isinstance(item, Turno):
        return any(
            query.count()
            for query in (
                Disponibilidad.query.filter_by(id_turno=item.id_turno),
                HorarioDetalle.query.filter_by(id_turno=item.id_turno),
                PreferenciaTurno.query.filter_by(id_turno=item.id_turno),
                RequerimientoTurno.query.filter_by(id_turno=item.id_turno),
            )
        )
    return False


def _delete_or_deactivate_catalog_records(query, label, stats):
    """Elimina catálogos libres o los desactiva si conservan referencias."""

    items = query.all()
    deleted = 0
    deactivated = 0
    for item in items:
        if _catalog_has_references(item):
            if hasattr(item, "activo"):
                item.activo = False
                deactivated += 1
        else:
            db.session.delete(item)
            deleted += 1
    stats[f"{label}_eliminados"] = deleted
    stats[f"{label}_desactivados"] = deactivated


def clean_demo_data():
    """Ejecuta la limpieza completa de usuarios, empleados y datos de demo."""

    stats = {}
    official_admin_email = "admin@optishift.local"
    previous_admin_email = "admin@optishift.edu.ec"

    demo_users_query = Usuario.query.filter(
        or_(
            Usuario.correo.ilike("%demo%"),
            Usuario.correo.ilike("%sample%"),
            Usuario.correo == previous_admin_email,
            Usuario.nombre_usuario.ilike("%demo%"),
            Usuario.nombre_usuario.ilike("%sample%"),
            Usuario.nombre_usuario.ilike("%sampleadmin%"),
        )
    )

    demo_employee_query = (
        Empleado.query.outerjoin(Usuario, Empleado.id_usuario == Usuario.id_usuario)
        .filter(
            or_(
                Empleado.nombres.ilike("%demo%"),
                Empleado.apellidos.ilike("%demo%"),
                Empleado.cedula.like("880000000%"),
                Empleado.telefono.like("099880000%"),
                Usuario.correo.ilike("%demo%"),
                Usuario.correo.ilike("%sample%"),
                Usuario.correo == previous_admin_email,
                Usuario.nombre_usuario.ilike("%demo%"),
                Usuario.nombre_usuario.ilike("%sample%"),
                Usuario.nombre_usuario.ilike("%sampleadmin%"),
            )
        )
    )

    demo_employees = demo_employee_query.all()
    demo_employee_ids = [employee.id_empleado for employee in demo_employees]
    demo_user_ids = {employee.id_usuario for employee in demo_employees if employee.id_usuario}
    demo_user_ids.update(user.id_usuario for user in demo_users_query.all())

    def demo_catalog_filters(model):
        filters = [
            model.nombre.ilike("%demo%"),
            model.nombre.ilike("%sample%"),
        ]
        if hasattr(model, "descripcion"):
            filters.extend(
                [
                    model.descripcion.ilike("%demo%"),
                    model.descripcion.ilike("%sample%"),
                ]
            )
        return or_(*filters)

    demo_areas = Area.query.filter(demo_catalog_filters(Area)).all()
    demo_cargos = Cargo.query.filter(demo_catalog_filters(Cargo)).all()
    demo_turnos = Turno.query.filter(demo_catalog_filters(Turno)).all()
    demo_area_ids = [area.id_area for area in demo_areas]
    demo_cargo_ids = [cargo.id_cargo for cargo in demo_cargos]
    demo_turno_ids = [turno.id_turno for turno in demo_turnos]

    demo_horarios = Horario.query.filter(
        or_(
            Horario.nombre.ilike("%demo%"),
            Horario.nombre.ilike("%sample%"),
            Horario.id_area.in_(demo_area_ids) if demo_area_ids else False,
            Horario.creado_por.in_(demo_user_ids) if demo_user_ids else False,
        )
    ).all()
    demo_horario_ids = [horario.id_horario for horario in demo_horarios]

    if demo_employee_ids or demo_horario_ids or demo_area_ids or demo_cargo_ids or demo_turno_ids:
        _count_and_delete(
            HorarioDetalle.query.filter(
                or_(
                    HorarioDetalle.id_empleado.in_(demo_employee_ids) if demo_employee_ids else False,
                    HorarioDetalle.id_horario.in_(demo_horario_ids) if demo_horario_ids else False,
                    HorarioDetalle.id_area.in_(demo_area_ids) if demo_area_ids else False,
                    HorarioDetalle.id_cargo.in_(demo_cargo_ids) if demo_cargo_ids else False,
                    HorarioDetalle.id_turno.in_(demo_turno_ids) if demo_turno_ids else False,
                )
            ),
            "detalles_horario",
            stats,
        )

    if demo_employee_ids:
        _count_and_delete(Disponibilidad.query.filter(Disponibilidad.id_empleado.in_(demo_employee_ids)), "disponibilidades", stats)
        _count_and_delete(PreferenciaTurno.query.filter(PreferenciaTurno.id_empleado.in_(demo_employee_ids)), "preferencias", stats)
        _count_and_delete(SolicitudPermiso.query.filter(SolicitudPermiso.id_empleado.in_(demo_employee_ids)), "permisos", stats)

    if demo_horario_ids:
        _count_and_delete(Horario.query.filter(Horario.id_horario.in_(demo_horario_ids)), "horarios", stats)

    if demo_area_ids or demo_cargo_ids or demo_turno_ids:
        _count_and_delete(
            RequerimientoTurno.query.filter(
                or_(
                    RequerimientoTurno.id_area.in_(demo_area_ids) if demo_area_ids else False,
                    RequerimientoTurno.id_cargo.in_(demo_cargo_ids) if demo_cargo_ids else False,
                    RequerimientoTurno.id_turno.in_(demo_turno_ids) if demo_turno_ids else False,
                )
            ),
            "requerimientos",
            stats,
        )

    if demo_employee_ids:
        _count_and_delete(Empleado.query.filter(Empleado.id_empleado.in_(demo_employee_ids)), "empleados", stats)

    if demo_user_ids:
        _count_and_delete(
            Usuario.query.filter(
                Usuario.id_usuario.in_(demo_user_ids),
                Usuario.correo != official_admin_email,
            ),
            "usuarios",
            stats,
        )

    _delete_or_deactivate_catalog_records(Area.query.filter(demo_catalog_filters(Area)), "areas", stats)
    _delete_or_deactivate_catalog_records(Cargo.query.filter(demo_catalog_filters(Cargo)), "cargos", stats)
    _delete_or_deactivate_catalog_records(Turno.query.filter(demo_catalog_filters(Turno)), "turnos", stats)

    db.session.commit()
    print("Limpieza de registros simulados finalizada.")
    for label, total in stats.items():
        print(f"- {label}: {total}")


if __name__ == "__main__":
    with app.app_context():
        try:
            clean_demo_data()
        except Exception:
            db.session.rollback()
            raise
