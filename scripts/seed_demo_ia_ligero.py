"""Seed demo ligero para probar rapido el Generador IA.

No cambia la logica de IA. Para una base realmente pequena, ejecutar antes:

    python scripts/reset_demo_ia.py

Usa una semana aislada para que el endpoint oficial trabaje con pocos
requerimientos.
"""

import sys
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app import app
from database.connection import db
from models.empleado import Empleado
from models.requerimiento_turno import RequerimientoTurno
from models.turno import Turno
from scripts.seed_demo_ia import (
    DEMO_PASSWORD,
    get_or_create_area,
    get_or_create_cargo,
    get_or_create_employee,
    get_or_create_role,
    get_or_create_turno,
    get_or_create_user,
    upsert_availability,
    upsert_permission,
    upsert_preference,
    upsert_requirement,
)


LIGHT_PREFIX = "IA Demo Ligero"
WEEK_START = date(2026, 7, 20)
WEEK_DAYS = [WEEK_START + timedelta(days=offset) for offset in range(7)]


def seed_roles():
    return {
        "Administrador": get_or_create_role(
            "Administrador", "Rol administrador para pruebas demo IA."
        ),
        "Planificador": get_or_create_role(
            "Planificador", "Rol planificador para pruebas demo IA."
        ),
        "Empleado": get_or_create_role("Empleado", "Rol empleado para pruebas demo IA."),
    }


def seed_users(roles):
    admin = get_or_create_user(
        "ia_ligero_admin",
        "ia.ligero.admin@optishift.local",
        roles["Administrador"],
    )
    planner = get_or_create_user(
        "ia_ligero_planificador",
        "ia.ligero.planificador@optishift.local",
        roles["Planificador"],
    )
    return admin, planner


def seed_areas():
    return {
        "Emergencia": get_or_create_area(
            f"{LIGHT_PREFIX} Emergencia",
            "Area ligera para pruebas rapidas de cobertura.",
        ),
        "UCI": get_or_create_area(
            f"{LIGHT_PREFIX} UCI",
            "Area ligera con permisos y preferencias.",
        ),
        "Hospitalizacion": get_or_create_area(
            f"{LIGHT_PREFIX} Hospitalizacion",
            "Area ligera para auxiliares y tecnicos.",
        ),
    }


def seed_cargos(actor_id):
    return {
        "Enfermeria": get_or_create_cargo(
            f"{LIGHT_PREFIX} Enfermeria",
            "Cargo demo ligero con mayor cantidad de empleados.",
            actor_id,
        ),
        "Medico": get_or_create_cargo(
            f"{LIGHT_PREFIX} Medico",
            "Cargo demo ligero para cobertura medica.",
            actor_id,
        ),
        "Auxiliar": get_or_create_cargo(
            f"{LIGHT_PREFIX} Auxiliar",
            "Cargo demo ligero para apoyo hospitalario.",
            actor_id,
        ),
        "Tecnico": get_or_create_cargo(
            f"{LIGHT_PREFIX} Tecnico",
            "Cargo demo ligero de cobertura limitada.",
            actor_id,
        ),
    }


def existing_turno(*names):
    for name in names:
        turno = Turno.query.filter_by(nombre=name).first()
        if turno and turno.activo:
            return turno
    return None


def seed_turnos(actor_id):
    return {
        "Manana": existing_turno("IA Demo Manana", "Mañana", "Manana")
        or get_or_create_turno(f"{LIGHT_PREFIX} Manana", "07:00", "15:00", True, actor_id),
        "Tarde": existing_turno("IA Demo Tarde", "Tarde")
        or get_or_create_turno(f"{LIGHT_PREFIX} Tarde", "15:00", "23:00", True, actor_id),
        "Noche": existing_turno("IA Demo Noche", "Noche")
        or get_or_create_turno(f"{LIGHT_PREFIX} Noche", "23:00", "07:00", True, actor_id),
    }


def employee_rows():
    rows = []
    groups = [
        ("Enfermeria", 8, ["Emergencia", "UCI", "Hospitalizacion"]),
        ("Medico", 4, ["Emergencia", "UCI"]),
        ("Auxiliar", 4, ["Emergencia", "Hospitalizacion"]),
        ("Tecnico", 4, ["Hospitalizacion", "UCI"]),
    ]
    index = 1
    for cargo, total, areas in groups:
        for offset in range(total):
            max_hours = Decimal("48.00")
            contracted = Decimal("40.00")
            if index in (4, 13):
                max_hours = Decimal("16.00")
                contracted = Decimal("20.00")
            rows.append(
                {
                    "username": f"ia_ligero_emp_{index:02d}",
                    "email": f"ia.ligero.emp.{index:02d}@optishift.local",
                    "cedula": f"881000{index:04d}",
                    "nombres": f"IA Ligero {cargo}",
                    "apellidos": f"Empleado {index:02d}",
                    "telefono": f"09877{index:05d}",
                    "cargo": cargo,
                    "area": areas[offset % len(areas)],
                    "horas_contratadas": contracted,
                    "horas_maximas_semana": max_hours,
                    "activo": True,
                }
            )
            index += 1
    return rows


def seed_employees(roles, cargos, areas, actor_id):
    empleados = {}
    for row in employee_rows():
        empleados[row["username"]] = get_or_create_employee(row, roles, cargos, areas, actor_id)
    return empleados


def seed_requirements(cargos, areas, turnos, actor_id):
    # 18 requerimientos base: 2 dias x 3 turnos x 3 necesidades.
    for day in WEEK_DAYS[:2]:
        for turno_key in ("Manana", "Tarde", "Noche"):
            upsert_requirement(
                day, turnos[turno_key], cargos["Enfermeria"], areas["Emergencia"], 2, actor_id
            )
            upsert_requirement(
                day, turnos[turno_key], cargos["Medico"], areas["UCI"], 1, actor_id
            )
            upsert_requirement(
                day, turnos[turno_key], cargos["Auxiliar"], areas["Hospitalizacion"], 1, actor_id
            )

    # 3 requerimientos dificiles pero cubribles con los tecnicos disponibles.
    for day, turno_key in zip(WEEK_DAYS[:3], ("Manana", "Tarde", "Noche")):
        upsert_requirement(
            day, turnos[turno_key], cargos["Tecnico"], areas["Hospitalizacion"], 1, actor_id
        )


def seed_permissions(empleados, actor_id):
    rows = [
        ("ia_ligero_emp_02", "Permiso IA Ligero 01", WEEK_DAYS[0], WEEK_DAYS[0]),
        ("ia_ligero_emp_11", "Permiso IA Ligero 02", WEEK_DAYS[1], WEEK_DAYS[1]),
        ("ia_ligero_emp_18", "Permiso IA Ligero 03", WEEK_DAYS[2], WEEK_DAYS[2]),
    ]
    for username, tipo, inicio, fin in rows:
        upsert_permission(empleados[username], tipo, inicio, fin, actor_id)


def seed_availabilities(empleados, turnos, actor_id):
    rows = [
        ("ia_ligero_emp_01", WEEK_DAYS[0], "Manana"),
        ("ia_ligero_emp_06", WEEK_DAYS[1], "Noche"),
        ("ia_ligero_emp_15", WEEK_DAYS[2], "Tarde"),
    ]
    for username, day, turno_key in rows:
        upsert_availability(
            empleados[username],
            day,
            turnos[turno_key],
            False,
            f"{LIGHT_PREFIX}: bloqueo administrativo negativo",
            actor_id,
        )


def seed_preferences(empleados, turnos, actor_id):
    preferred = [
        ("ia_ligero_emp_03", "Manana"),
        ("ia_ligero_emp_05", "Tarde"),
        ("ia_ligero_emp_09", "Noche"),
        ("ia_ligero_emp_12", "Manana"),
        ("ia_ligero_emp_20", "Tarde"),
    ]
    avoid = [
        ("ia_ligero_emp_04", "Noche"),
        ("ia_ligero_emp_08", "Tarde"),
        ("ia_ligero_emp_14", "Noche"),
        ("ia_ligero_emp_17", "Manana"),
        ("ia_ligero_emp_19", "Noche"),
    ]
    for username, turno_key in preferred:
        upsert_preference(empleados[username], turnos[turno_key], "PREFERIDO", 2, actor_id)
    for username, turno_key in avoid:
        upsert_preference(empleados[username], turnos[turno_key], "EVITAR", 3, actor_id)


def run_seed():
    print("== Seed demo IA ligero OptiShift AI ==")
    print(f"Periodo ligero: {WEEK_DAYS[0].isoformat()} a {WEEK_DAYS[-1].isoformat()} (2026-W30)")
    roles = seed_roles()
    admin, planner = seed_users(roles)
    actor_id = admin.id_usuario
    areas = seed_areas()
    cargos = seed_cargos(actor_id)
    turnos = seed_turnos(actor_id)
    empleados = seed_employees(roles, cargos, areas, actor_id)
    seed_requirements(cargos, areas, turnos, actor_id)
    seed_permissions(empleados, actor_id)
    seed_availabilities(empleados, turnos, actor_id)
    seed_preferences(empleados, turnos, actor_id)
    db.session.commit()
    requerimientos_semana = RequerimientoTurno.query.filter(
        RequerimientoTurno.activo.is_(True),
        RequerimientoTurno.fecha >= WEEK_DAYS[0],
        RequerimientoTurno.fecha <= WEEK_DAYS[-1],
    ).count()
    print("== Seed demo IA ligero completado correctamente ==")
    print(f"Credenciales: {planner.correo} / {DEMO_PASSWORD}")
    print("Selecciona la semana 2026-W30 en /admin/generador-ia.")
    print("Totales activos actuales:")
    print(f"  Empleados: {Empleado.query.filter(Empleado.activo.is_(True)).count()}")
    print(f"  Turnos: {Turno.query.filter(Turno.activo.is_(True)).count()}")
    print(f"  Requerimientos semana 2026-W30: {requerimientos_semana}")


if __name__ == "__main__":
    with app.app_context():
        try:
            run_seed()
        except Exception:
            db.session.rollback()
            print("== Error ejecutando seed demo IA ligero. Se hizo rollback. ==")
            raise
