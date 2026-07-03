"""Seed demo para probar el flujo oficial de IA hospitalaria.

El script es idempotente: crea o actualiza registros con prefijo "IA Demo"
sin borrar datos existentes. Esta pensado para entornos locales/academicos.
"""

import sys
from datetime import date, time, timedelta
from decimal import Decimal
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app import app
from database.connection import db
from models.area import Area
from models.cargo import Cargo
from models.disponibilidad import Disponibilidad
from models.empleado import Empleado
from models.preferencia_turno import PreferenciaTurno
from models.requerimiento_turno import RequerimientoTurno
from models.rol import Rol
from models.solicitud_permiso import SolicitudPermiso
from models.turno import Turno
from models.usuario import Usuario
from utils.datetime_utils import utc_now


DEMO_PREFIX = "IA Demo"
DEMO_PASSWORD = "DemoIA12345!"
WEEK_START = date(2026, 7, 6)
WEEK_DAYS = [WEEK_START + timedelta(days=offset) for offset in range(7)]


def parse_time(value):
    hour, minute = value.split(":")
    return time(int(hour), int(minute))


def shift_duration(start, end):
    start_minutes = start.hour * 60 + start.minute
    end_minutes = end.hour * 60 + end.minute
    if end_minutes <= start_minutes:
        end_minutes += 24 * 60
    return (Decimal(end_minutes - start_minutes) / Decimal(60)).quantize(
        Decimal("0.01")
    )


def log(action, label, value):
    print(f"[{action}] {label}: {value}")


def get_or_create_role(nombre, descripcion):
    rol = Rol.query.filter_by(nombre=nombre).first()
    if not rol:
        rol = Rol(nombre=nombre, descripcion=descripcion, activo=True)
        db.session.add(rol)
        db.session.flush()
        log("CREADO", "Rol", nombre)
    else:
        rol.descripcion = rol.descripcion or descripcion
        rol.activo = True
        log("OK", "Rol", nombre)
    return rol


def get_or_create_user(nombre_usuario, correo, rol, activo=True):
    usuario = Usuario.query.filter_by(nombre_usuario=nombre_usuario).first()
    if not usuario:
        usuario = Usuario(
            id_rol=rol.id_rol,
            nombre_usuario=nombre_usuario,
            correo=correo,
            activo=activo,
            fecha_creacion=utc_now(),
            fecha_actualizacion=utc_now(),
        )
        usuario.set_password(DEMO_PASSWORD)
        db.session.add(usuario)
        db.session.flush()
        log("CREADO", "Usuario", nombre_usuario)
    else:
        usuario.id_rol = rol.id_rol
        usuario.correo = correo
        usuario.activo = activo
        usuario.fecha_actualizacion = utc_now()
        log("OK", "Usuario", nombre_usuario)
    return usuario


def get_or_create_area(nombre, descripcion):
    area = Area.query.filter_by(nombre=nombre).first()
    if not area:
        area = Area(nombre=nombre, descripcion=descripcion, activo=True)
        db.session.add(area)
        db.session.flush()
        log("CREADO", "Area", nombre)
    else:
        area.descripcion = descripcion
        area.activo = True
        log("OK", "Area", nombre)
    return area


def get_or_create_cargo(nombre, descripcion, actor_id):
    cargo = Cargo.query.filter_by(nombre=nombre).first()
    if not cargo:
        cargo = Cargo(
            nombre=nombre,
            descripcion=descripcion,
            activo=True,
            creado_por=actor_id,
            actualizado_por=actor_id,
        )
        db.session.add(cargo)
        db.session.flush()
        log("CREADO", "Cargo", nombre)
    else:
        cargo.descripcion = descripcion
        cargo.activo = True
        cargo.actualizado_por = actor_id
        log("OK", "Cargo", nombre)
    return cargo


def get_or_create_turno(nombre, inicio_text, fin_text, activo, actor_id):
    inicio = parse_time(inicio_text)
    fin = parse_time(fin_text)
    turno = Turno.query.filter_by(nombre=nombre).first()
    if not turno:
        turno = Turno(
            nombre=nombre,
            hora_inicio=inicio,
            hora_fin=fin,
            duracion_horas=shift_duration(inicio, fin),
            cruza_medianoche=fin <= inicio,
            activo=activo,
            creado_por=actor_id,
            actualizado_por=actor_id,
        )
        db.session.add(turno)
        db.session.flush()
        log("CREADO", "Turno", nombre)
    else:
        turno.hora_inicio = inicio
        turno.hora_fin = fin
        turno.duracion_horas = shift_duration(inicio, fin)
        turno.cruza_medianoche = fin <= inicio
        turno.activo = activo
        turno.actualizado_por = actor_id
        log("OK", "Turno", nombre)
    return turno


def get_or_create_employee(data, roles, cargos, areas, actor_id):
    usuario = get_or_create_user(
        data["username"],
        data["email"],
        roles["Empleado"],
        activo=data["activo"],
    )
    empleado = Empleado.query.filter_by(cedula=data["cedula"]).first()
    if not empleado:
        empleado = Empleado(
            id_usuario=usuario.id_usuario,
            id_cargo=cargos[data["cargo"]].id_cargo,
            id_area=areas[data["area"]].id_area,
            cedula=data["cedula"],
            nombres=data["nombres"],
            apellidos=data["apellidos"],
            telefono=data["telefono"],
            horas_contratadas=data["horas_contratadas"],
            horas_maximas_semana=data["horas_maximas_semana"],
            fecha_ingreso=date(2026, 1, 15),
            activo=data["activo"],
            creado_por=actor_id,
            actualizado_por=actor_id,
        )
        db.session.add(empleado)
        db.session.flush()
        log("CREADO", "Empleado", f"{data['nombres']} {data['apellidos']}")
    else:
        empleado.id_usuario = usuario.id_usuario
        empleado.id_cargo = cargos[data["cargo"]].id_cargo
        empleado.id_area = areas[data["area"]].id_area
        empleado.nombres = data["nombres"]
        empleado.apellidos = data["apellidos"]
        empleado.telefono = data["telefono"]
        empleado.horas_contratadas = data["horas_contratadas"]
        empleado.horas_maximas_semana = data["horas_maximas_semana"]
        empleado.fecha_ingreso = date(2026, 1, 15)
        empleado.activo = data["activo"]
        empleado.actualizado_por = actor_id
        log("OK", "Empleado", f"{data['nombres']} {data['apellidos']}")
    return empleado


def upsert_requirement(fecha, turno, cargo, area, cantidad, actor_id):
    req = RequerimientoTurno.query.filter_by(
        fecha=fecha,
        id_turno=turno.id_turno,
        id_cargo=cargo.id_cargo,
        id_area=area.id_area,
        activo=True,
    ).first()
    if not req:
        req = RequerimientoTurno(
            fecha=fecha,
            id_turno=turno.id_turno,
            id_cargo=cargo.id_cargo,
            id_area=area.id_area,
            cantidad_requerida=cantidad,
            activo=True,
            creado_por=actor_id,
            actualizado_por=actor_id,
        )
        db.session.add(req)
        db.session.flush()
        log(
            "CREADO",
            "Requerimiento",
            f"{fecha} {turno.nombre} {cargo.nombre} {area.nombre} x{cantidad}",
        )
    else:
        req.cantidad_requerida = cantidad
        req.actualizado_por = actor_id
        log(
            "OK",
            "Requerimiento",
            f"{fecha} {turno.nombre} {cargo.nombre} {area.nombre} x{cantidad}",
        )
    return req


def upsert_availability(empleado, fecha, turno, disponible, motivo, actor_id):
    disponibilidad = Disponibilidad.query.filter_by(
        id_empleado=empleado.id_empleado,
        fecha=fecha,
        id_turno=turno.id_turno,
    ).first()
    if not disponibilidad:
        disponibilidad = Disponibilidad(
            id_empleado=empleado.id_empleado,
            fecha=fecha,
            id_turno=turno.id_turno,
            disponible=disponible,
            motivo=motivo,
            creado_por=actor_id,
            actualizado_por=actor_id,
        )
        db.session.add(disponibilidad)
        db.session.flush()
        log("CREADO", "Disponibilidad", f"{empleado.cedula} {fecha} {turno.nombre}")
    else:
        disponibilidad.disponible = disponible
        disponibilidad.motivo = motivo
        disponibilidad.actualizado_por = actor_id
        log("OK", "Disponibilidad", f"{empleado.cedula} {fecha} {turno.nombre}")
    return disponibilidad


def upsert_preference(empleado, turno, tipo, peso, actor_id):
    preferencia = PreferenciaTurno.query.filter_by(
        id_empleado=empleado.id_empleado,
        id_turno=turno.id_turno,
        activo=True,
    ).first()
    if not preferencia:
        preferencia = PreferenciaTurno(
            id_empleado=empleado.id_empleado,
            id_turno=turno.id_turno,
            tipo_preferencia=tipo,
            peso=peso,
            activo=True,
            creado_por=actor_id,
            actualizado_por=actor_id,
        )
        db.session.add(preferencia)
        db.session.flush()
        log("CREADO", "Preferencia", f"{empleado.cedula} {turno.nombre} {tipo}")
    else:
        preferencia.tipo_preferencia = tipo
        preferencia.peso = peso
        preferencia.actualizado_por = actor_id
        log("OK", "Preferencia", f"{empleado.cedula} {turno.nombre} {tipo}")
    return preferencia


def upsert_permission(empleado, tipo, fecha_inicio, fecha_fin, actor_id):
    permiso = SolicitudPermiso.query.filter_by(
        id_empleado=empleado.id_empleado,
        tipo=tipo,
        fecha_inicio=fecha_inicio,
        fecha_fin=fecha_fin,
    ).first()
    now = utc_now()
    if not permiso:
        permiso = SolicitudPermiso(
            id_empleado=empleado.id_empleado,
            tipo=tipo,
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
            motivo=f"{DEMO_PREFIX}: permiso aprobado para probar bloqueo IA",
            estado="APROBADO",
            fecha_solicitud=now,
            fecha_respuesta=now,
            aprobado_por=actor_id,
            observaciones=f"{DEMO_PREFIX}: aprobado por seed demo IA",
            fecha_creacion=now,
            fecha_actualizacion=now,
        )
        db.session.add(permiso)
        db.session.flush()
        log("CREADO", "Permiso aprobado", f"{empleado.cedula} {fecha_inicio}")
    else:
        permiso.motivo = f"{DEMO_PREFIX}: permiso aprobado para probar bloqueo IA"
        permiso.estado = "APROBADO"
        permiso.fecha_respuesta = now
        permiso.aprobado_por = actor_id
        permiso.observaciones = f"{DEMO_PREFIX}: aprobado por seed demo IA"
        permiso.fecha_actualizacion = now
        log("OK", "Permiso aprobado", f"{empleado.cedula} {fecha_inicio}")
    return permiso


def seed_roles():
    return {
        "Administrador": get_or_create_role(
            "Administrador", "Rol administrador para datos demo IA."
        ),
        "Planificador": get_or_create_role(
            "Planificador", "Rol planificador para datos demo IA."
        ),
        "Empleado": get_or_create_role("Empleado", "Rol empleado para datos demo IA."),
    }


def seed_users(roles):
    admin = get_or_create_user(
        "ia_demo_admin",
        "ia.demo.admin@optishift.local",
        roles["Administrador"],
    )
    planner = get_or_create_user(
        "ia_demo_planificador",
        "ia.demo.planificador@optishift.local",
        roles["Planificador"],
    )
    return admin, planner


def seed_areas():
    return {
        "Emergencia": get_or_create_area(
            f"{DEMO_PREFIX} Emergencia",
            "Area demo para alta demanda y cobertura continua.",
        ),
        "UCI": get_or_create_area(
            f"{DEMO_PREFIX} UCI",
            "Area demo para turnos criticos y permisos aprobados.",
        ),
        "Hospitalizacion": get_or_create_area(
            f"{DEMO_PREFIX} Hospitalizacion",
            "Area demo para auxiliares, tecnicos y requerimientos dificiles.",
        ),
    }


def seed_cargos(actor_id):
    return {
        "Enfermeria": get_or_create_cargo(
            f"{DEMO_PREFIX} Enfermeria",
            "Cargo clinico principal para cubrir turnos 24/7.",
            actor_id,
        ),
        "Medico": get_or_create_cargo(
            f"{DEMO_PREFIX} Medico General",
            "Cargo medico para cobertura de manana, tarde y noche.",
            actor_id,
        ),
        "Auxiliar": get_or_create_cargo(
            f"{DEMO_PREFIX} Auxiliar Enfermeria",
            "Cargo auxiliar para apoyo hospitalario.",
            actor_id,
        ),
        "Tecnico": get_or_create_cargo(
            f"{DEMO_PREFIX} Tecnico Imagen",
            "Cargo tecnico con menor disponibilidad relativa.",
            actor_id,
        ),
        "Terapia": get_or_create_cargo(
            f"{DEMO_PREFIX} Terapia Respiratoria",
            "Cargo clinico especializado para requerimientos puntuales.",
            actor_id,
        ),
        "Administrativo": get_or_create_cargo(
            f"{DEMO_PREFIX} Administrativo",
            "Cargo no clinico usado para comprobar ausencia de cobertura clinica.",
            actor_id,
        ),
    }


def seed_turnos(actor_id):
    return {
        "Manana": get_or_create_turno(
            f"{DEMO_PREFIX} Manana", "07:00", "15:00", True, actor_id
        ),
        "Tarde": get_or_create_turno(
            f"{DEMO_PREFIX} Tarde", "15:00", "23:00", True, actor_id
        ),
        "Noche": get_or_create_turno(
            f"{DEMO_PREFIX} Noche", "23:00", "07:00", True, actor_id
        ),
        "Inactivo": get_or_create_turno(
            f"{DEMO_PREFIX} Refuerzo Inactivo", "10:00", "14:00", False, actor_id
        ),
    }


def employee_rows():
    rows = []
    groups = [
        ("Enfermeria", 18, ["Emergencia", "UCI", "Hospitalizacion"]),
        ("Medico", 8, ["Emergencia", "UCI"]),
        ("Auxiliar", 8, ["Emergencia", "Hospitalizacion"]),
        ("Tecnico", 4, ["Hospitalizacion", "UCI"]),
        ("Terapia", 4, ["UCI", "Emergencia"]),
        ("Administrativo", 2, ["Hospitalizacion"]),
    ]
    index = 1
    for cargo, total, areas in groups:
        for offset in range(total):
            area = areas[offset % len(areas)]
            active = index not in (43, 44)
            max_hours = Decimal("48.00")
            contracted = Decimal("40.00")
            if index in (6, 19, 30):
                max_hours = Decimal("16.00")
                contracted = Decimal("20.00")
            rows.append(
                {
                    "username": f"ia_demo_emp_{index:02d}",
                    "email": f"ia.demo.emp.{index:02d}@optishift.local",
                    "cedula": f"880000{index:04d}",
                    "nombres": f"IA Demo {cargo}",
                    "apellidos": f"Empleado {index:02d}",
                    "telefono": f"09988{index:05d}",
                    "cargo": cargo,
                    "area": area,
                    "horas_contratadas": contracted,
                    "horas_maximas_semana": max_hours,
                    "activo": active,
                }
            )
            index += 1
    return rows


def seed_employees(roles, cargos, areas, actor_id):
    empleados = {}
    for row in employee_rows():
        empleado = get_or_create_employee(row, roles, cargos, areas, actor_id)
        empleados[row["username"]] = empleado
    return empleados


def seed_requirements(cargos, areas, turnos, actor_id):
    # Requerimientos normales: permiten probar cobertura por manana, tarde y noche.
    for day in WEEK_DAYS:
        for turno_key in ("Manana", "Tarde", "Noche"):
            upsert_requirement(
                day, turnos[turno_key], cargos["Enfermeria"], areas["Emergencia"], 2, actor_id
            )
            upsert_requirement(
                day, turnos[turno_key], cargos["Enfermeria"], areas["UCI"], 1, actor_id
            )
            upsert_requirement(
                day, turnos[turno_key], cargos["Medico"], areas["Emergencia"], 1, actor_id
            )
            upsert_requirement(
                day, turnos[turno_key], cargos["Auxiliar"], areas["Hospitalizacion"], 1, actor_id
            )

    # Requerimientos puntuales de cargos menos abundantes.
    for day in WEEK_DAYS[:5]:
        upsert_requirement(
            day, turnos["Manana"], cargos["Tecnico"], areas["Hospitalizacion"], 1, actor_id
        )
        upsert_requirement(
            day, turnos["Tarde"], cargos["Terapia"], areas["UCI"], 1, actor_id
        )

    # Casos dificiles: deben generar cobertura incompleta en el rango completo.
    upsert_requirement(
        WEEK_DAYS[-1], turnos["Noche"], cargos["Administrativo"], areas["Hospitalizacion"], 3, actor_id
    )
    upsert_requirement(
        WEEK_DAYS[-1], turnos["Noche"], cargos["Tecnico"], areas["Hospitalizacion"], 3, actor_id
    )


def seed_permissions(empleados, actor_id):
    rows = [
        ("ia_demo_emp_02", "Permiso IA Demo 01", WEEK_DAYS[1], WEEK_DAYS[1]),
        ("ia_demo_emp_05", "Permiso IA Demo 02", WEEK_DAYS[2], WEEK_DAYS[3]),
        ("ia_demo_emp_19", "Permiso IA Demo 03", WEEK_DAYS[0], WEEK_DAYS[0]),
        ("ia_demo_emp_25", "Permiso IA Demo 04", WEEK_DAYS[4], WEEK_DAYS[4]),
        ("ia_demo_emp_34", "Permiso IA Demo 05", WEEK_DAYS[5], WEEK_DAYS[6]),
    ]
    for username, tipo, inicio, fin in rows:
        upsert_permission(empleados[username], tipo, inicio, fin, actor_id)


def seed_availabilities(empleados, turnos, actor_id):
    rows = [
        ("ia_demo_emp_01", WEEK_DAYS[0], "Manana"),
        ("ia_demo_emp_04", WEEK_DAYS[1], "Noche"),
        ("ia_demo_emp_12", WEEK_DAYS[2], "Tarde"),
        ("ia_demo_emp_22", WEEK_DAYS[3], "Manana"),
        ("ia_demo_emp_31", WEEK_DAYS[4], "Noche"),
    ]
    for username, day, turno_key in rows:
        upsert_availability(
            empleados[username],
            day,
            turnos[turno_key],
            False,
            f"{DEMO_PREFIX}: bloqueo administrativo negativo",
            actor_id,
        )


def seed_preferences(empleados, turnos, actor_id):
    preferred = [
        ("ia_demo_emp_03", "Manana"),
        ("ia_demo_emp_07", "Tarde"),
        ("ia_demo_emp_10", "Noche"),
        ("ia_demo_emp_14", "Manana"),
        ("ia_demo_emp_18", "Tarde"),
        ("ia_demo_emp_21", "Manana"),
        ("ia_demo_emp_24", "Tarde"),
        ("ia_demo_emp_28", "Noche"),
        ("ia_demo_emp_33", "Manana"),
        ("ia_demo_emp_37", "Tarde"),
    ]
    avoid = [
        ("ia_demo_emp_02", "Noche"),
        ("ia_demo_emp_05", "Tarde"),
        ("ia_demo_emp_09", "Noche"),
        ("ia_demo_emp_13", "Manana"),
        ("ia_demo_emp_17", "Noche"),
        ("ia_demo_emp_20", "Tarde"),
        ("ia_demo_emp_23", "Noche"),
        ("ia_demo_emp_27", "Manana"),
        ("ia_demo_emp_32", "Noche"),
        ("ia_demo_emp_36", "Manana"),
    ]
    for username, turno_key in preferred:
        upsert_preference(empleados[username], turnos[turno_key], "PREFERIDO", 2, actor_id)
    for username, turno_key in avoid:
        upsert_preference(empleados[username], turnos[turno_key], "EVITAR", 3, actor_id)


def run_seed():
    print("== Seed demo IA OptiShift AI ==")
    print(f"Periodo demo: {WEEK_DAYS[0].isoformat()} a {WEEK_DAYS[-1].isoformat()}")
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
    print("== Seed demo IA completado correctamente ==")
    print("Credenciales demo:")
    print(f"  Admin: {admin.correo} / {DEMO_PASSWORD}")
    print(f"  Planificador: {planner.correo} / {DEMO_PASSWORD}")
    print("Prueba sugerida:")
    print("  POST /api/ia/generar-horario")
    print(
        "  Body: {'fecha_inicio':'2026-07-06','fecha_fin':'2026-07-12','guardar_resultado':false}"
    )


if __name__ == "__main__":
    with app.app_context():
        try:
            run_seed()
        except Exception:
            db.session.rollback()
            print("== Error ejecutando seed demo IA. Se hizo rollback. ==")
            raise
