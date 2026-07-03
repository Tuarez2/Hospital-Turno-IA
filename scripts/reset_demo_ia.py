"""Reset seguro de datos demo IA.

Desactiva o limpia solo registros creados por los seeds de IA. No toca datos
reales sin prefijos/cedulas/correos demo, y deja la base lista para cargar un
dataset pequeno con scripts/seed_demo_ia_ligero.py.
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
from models.preferencia_turno import PreferenciaTurno
from models.requerimiento_turno import RequerimientoTurno
from models.solicitud_permiso import SolicitudPermiso
from models.turno import Turno
from models.usuario import Usuario
from utils.datetime_utils import utc_now


DEMO_NAME_PREFIX = "IA Demo%"
DEMO_USER_PREFIXES = ("ia_demo_%", "ia_ligero_%")
DEMO_EMAIL_PREFIXES = ("ia.demo.%@optishift.local", "ia.ligero.%@optishift.local")
DEMO_CEDULA_PREFIXES = ("880000%", "881000%")
DEMO_SCHEDULE_NAMES = (
    "IA Demo%",
    "IA Demo ligera%",
    "Propuesta IA 2026-07-06%",
    "Propuesta IA 2026-07-20%",
)


def ids(query, column):
    return [row[0] for row in query.with_entities(column).all()]


def deactivate_all(records, label):
    now = utc_now()
    count = 0
    for record in records:
        if hasattr(record, "activo") and record.activo:
            record.activo = False
            count += 1
        if hasattr(record, "fecha_actualizacion"):
            record.fecha_actualizacion = now
    print(f"[RESET] {label} desactivados: {count}")
    return count


def delete_query(query, label):
    count = query.count()
    if count:
        query.delete(synchronize_session=False)
    print(f"[RESET] {label} eliminados: {count}")
    return count


def demo_users_query():
    return Usuario.query.filter(
        or_(
            *(Usuario.nombre_usuario.like(prefix) for prefix in DEMO_USER_PREFIXES),
            *(Usuario.correo.like(prefix) for prefix in DEMO_EMAIL_PREFIXES),
        )
    )


def demo_employees_query(user_ids):
    conditions = [Empleado.cedula.like(prefix) for prefix in DEMO_CEDULA_PREFIXES]
    if user_ids:
        conditions.append(Empleado.id_usuario.in_(user_ids))
    return Empleado.query.filter(or_(*conditions))


def demo_named_query(model):
    return model.query.filter(model.nombre.like(DEMO_NAME_PREFIX))


def reset_demo_ia():
    print("== Reset demo IA OptiShift AI ==")
    print("Alcance: solo usuarios, empleados y catalogos con marcas IA Demo/ia_demo/ia_ligero.")

    user_ids = ids(demo_users_query(), Usuario.id_usuario)
    employee_ids = ids(demo_employees_query(user_ids), Empleado.id_empleado)
    cargo_ids = ids(demo_named_query(Cargo), Cargo.id_cargo)
    area_ids = ids(demo_named_query(Area), Area.id_area)
    turno_ids = ids(demo_named_query(Turno), Turno.id_turno)

    if employee_ids:
        delete_query(
            Disponibilidad.query.filter(Disponibilidad.id_empleado.in_(employee_ids)),
            "disponibilidades demo",
        )
        delete_query(
            PreferenciaTurno.query.filter(PreferenciaTurno.id_empleado.in_(employee_ids)),
            "preferencias demo",
        )
        delete_query(
            SolicitudPermiso.query.filter(SolicitudPermiso.id_empleado.in_(employee_ids)),
            "permisos demo",
        )
    else:
        print("[RESET] No se encontraron empleados demo IA.")

    req_conditions = []
    if cargo_ids:
        req_conditions.append(RequerimientoTurno.id_cargo.in_(cargo_ids))
    if area_ids:
        req_conditions.append(RequerimientoTurno.id_area.in_(area_ids))
    if turno_ids:
        req_conditions.append(RequerimientoTurno.id_turno.in_(turno_ids))
    if req_conditions:
        deactivate_all(
            RequerimientoTurno.query.filter(or_(*req_conditions)).all(),
            "requerimientos demo",
        )
    else:
        print("[RESET] No se encontraron requerimientos demo IA.")

    schedule_conditions = [Horario.nombre.like(prefix) for prefix in DEMO_SCHEDULE_NAMES]
    horarios = Horario.query.filter(or_(*schedule_conditions)).all()
    for horario in horarios:
        if horario.estado != "CANCELADO":
            horario.estado = "CANCELADO"
        horario.activo = False
        horario.fecha_actualizacion = utc_now()
    print(f"[RESET] horarios demo cancelados/desactivados: {len(horarios)}")

    deactivate_all(demo_employees_query(user_ids).all(), "empleados demo")
    deactivate_all(demo_users_query().all(), "usuarios demo")
    deactivate_all(demo_named_query(Cargo).all(), "cargos demo")
    deactivate_all(demo_named_query(Area).all(), "areas demo")
    deactivate_all(demo_named_query(Turno).all(), "turnos demo")

    db.session.commit()
    print("== Reset demo IA completado correctamente ==")


if __name__ == "__main__":
    with app.app_context():
        try:
            reset_demo_ia()
        except Exception:
            db.session.rollback()
            print("== Error ejecutando reset demo IA. Se hizo rollback. ==")
            raise
