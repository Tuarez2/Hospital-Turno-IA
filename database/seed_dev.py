import sys
from datetime import UTC, date, datetime, time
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
from models.horario import Horario
from models.horario_detalle import HorarioDetalle
from models.preferencia_turno import PreferenciaTurno
from models.requerimiento_turno import RequerimientoTurno
from models.rol import Rol
from models.solicitud_permiso import SolicitudPermiso
from models.turno import Turno
from models.usuario import Usuario


WEEK_START = date(2026, 6, 29)
WEEK_END = date(2026, 7, 5)

DAY_DATES = {
    "Lunes": date(2026, 6, 29),
    "Martes": date(2026, 6, 30),
    "Miércoles": date(2026, 7, 1),
    "Viernes": date(2026, 7, 3),
    "Sábado": date(2026, 7, 4),
    "Domingo": date(2026, 7, 5),
}

PRIORITY_WEIGHTS = {
    "Alta": 3,
    "Media": 2,
    "Baja": 1,
}


def utc_now():
    return datetime.now(UTC).replace(tzinfo=None)


def log_created(label, instance):
    print(f"[CREADO] {label}: {instance}")


def log_exists(label, instance):
    print(f"[EXISTE] {label}: {instance}")


def get_or_create(model, defaults=None, label=None, **filters):
    instance = model.query.filter_by(**filters).first()
    label = label or model.__name__
    if instance:
        log_exists(label, display_value(instance, filters))
        return instance, False

    params = dict(filters)
    params.update(defaults or {})
    instance = model(**params)
    db.session.add(instance)
    db.session.flush()
    log_created(label, display_value(instance, filters))
    return instance, True


def display_value(instance, filters):
    if hasattr(instance, "nombre") and instance.nombre:
        return instance.nombre
    if hasattr(instance, "nombre_usuario") and instance.nombre_usuario:
        return instance.nombre_usuario
    if hasattr(instance, "cedula") and instance.cedula:
        return instance.cedula
    return filters


def parse_time(value):
    hour, minute = value.split(":")
    return time(int(hour), int(minute))


def shift_duration(start, end):
    start_minutes = start.hour * 60 + start.minute
    end_minutes = end.hour * 60 + end.minute
    if end_minutes < start_minutes:
        end_minutes += 24 * 60
    return Decimal(end_minutes - start_minutes) / Decimal(60)


def seed_roles():
    roles = {}
    for nombre, descripcion in {
        "Administrador": "Acceso administrativo al sistema.",
        "Empleado": "Acceso de empleado al portal y sus datos.",
    }.items():
        rol, _ = get_or_create(
            Rol,
            nombre=nombre,
            defaults={"descripcion": descripcion, "activo": True},
            label="Rol",
        )
        roles[nombre] = rol
    return roles


def seed_admin(roles):
    usuario = Usuario.query.filter_by(nombre_usuario="admin").first()
    if usuario:
        log_exists("Usuario", usuario.nombre_usuario)
        return usuario

    usuario = Usuario(
        id_rol=roles["Administrador"].id_rol,
        nombre_usuario="admin",
        correo="admin@optishift.edu.ec",
        activo=True,
        fecha_creacion=utc_now(),
        fecha_actualizacion=utc_now(),
    )
    usuario.set_password("Admin12345")
    db.session.add(usuario)
    db.session.flush()
    log_created("Usuario", usuario.nombre_usuario)
    return usuario


def seed_areas():
    areas = {}
    for nombre in ["Emergencia", "UCI", "Pediatría", "Hospitalización"]:
        area, _ = get_or_create(
            Area,
            nombre=nombre,
            defaults={"descripcion": f"Área de {nombre}", "activo": True},
            label="Área",
        )
        areas[nombre] = area
    return areas


def seed_cargos(admin):
    cargos = {}
    for nombre in [
        "Enfermera",
        "Médico residente",
        "Auxiliar",
        "Enfermero",
        "Jefe de área",
    ]:
        cargo, _ = get_or_create(
            Cargo,
            nombre=nombre,
            defaults={
                "descripcion": f"Cargo {nombre}",
                "activo": True,
                "creado_por": admin.id_usuario,
                "actualizado_por": admin.id_usuario,
            },
            label="Cargo",
        )
        cargos[nombre] = cargo
    return cargos


def seed_turnos(admin):
    turnos = {}
    for item in [
        ("Mañana", "07:00", "15:00", True),
        ("Tarde", "15:00", "23:00", True),
        ("Noche", "23:00", "07:00", True),
        ("Refuerzo", "10:00", "14:00", False),
    ]:
        nombre, inicio_text, fin_text, activo = item
        inicio = parse_time(inicio_text)
        fin = parse_time(fin_text)
        duracion = shift_duration(inicio, fin).quantize(Decimal("0.01"))
        turno, _ = get_or_create(
            Turno,
            nombre=nombre,
            defaults={
                "hora_inicio": inicio,
                "hora_fin": fin,
                "duracion_horas": duracion,
                "cruza_medianoche": fin < inicio,
                "activo": activo,
                "creado_por": admin.id_usuario,
                "actualizado_por": admin.id_usuario,
            },
            label="Turno",
        )
        turnos[nombre] = turno
    return turnos


def seed_employee_users(roles, admin, areas, cargos):
    employee_data = [
        {
            "username": "maria.intriago",
            "email": "maria.intriago@optishift.edu.ec",
            "nombres": "María",
            "apellidos": "Intriago",
            "cedula": "1310000001",
            "telefono": "0990000001",
            "cargo": "Enfermera",
            "area": "Emergencia",
            "horas_contratadas": Decimal("40.00"),
            "horas_maximas_semana": Decimal("48.00"),
        },
        {
            "username": "cristhian.tuarez",
            "email": "cristhian.tuarez@optishift.edu.ec",
            "nombres": "Cristhian",
            "apellidos": "Tuárez",
            "cedula": "1310000002",
            "telefono": "0990000002",
            "cargo": "Médico residente",
            "area": "UCI",
            "horas_contratadas": Decimal("36.00"),
            "horas_maximas_semana": Decimal("48.00"),
        },
        {
            "username": "ana.zambrano",
            "email": "ana.zambrano@optishift.edu.ec",
            "nombres": "Ana",
            "apellidos": "Zambrano",
            "cedula": "1310000003",
            "telefono": "0990000003",
            "cargo": "Auxiliar",
            "area": "Hospitalización",
            "horas_contratadas": Decimal("40.00"),
            "horas_maximas_semana": Decimal("48.00"),
        },
        {
            "username": "luis.vera",
            "email": "luis.vera@optishift.edu.ec",
            "nombres": "Luis",
            "apellidos": "Vera",
            "cedula": "1310000004",
            "telefono": "0990000004",
            "cargo": "Enfermero",
            "area": "Pediatría",
            "horas_contratadas": Decimal("40.00"),
            "horas_maximas_semana": Decimal("48.00"),
        },
    ]

    empleados = {}
    for data in employee_data:
        usuario = Usuario.query.filter_by(nombre_usuario=data["username"]).first()
        if usuario:
            log_exists("Usuario", usuario.nombre_usuario)
        else:
            usuario = Usuario(
                id_rol=roles["Empleado"].id_rol,
                nombre_usuario=data["username"],
                correo=data["email"],
                activo=True,
                fecha_creacion=utc_now(),
                fecha_actualizacion=utc_now(),
            )
            usuario.set_password("Empleado12345")
            db.session.add(usuario)
            db.session.flush()
            log_created("Usuario", usuario.nombre_usuario)

        empleado = Empleado.query.filter_by(cedula=data["cedula"]).first()
        if empleado:
            log_exists("Empleado", f"{empleado.nombres} {empleado.apellidos}")
        else:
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
                fecha_ingreso=WEEK_START,
                activo=True,
                creado_por=admin.id_usuario,
                actualizado_por=admin.id_usuario,
            )
            db.session.add(empleado)
            db.session.flush()
            log_created("Empleado", f"{empleado.nombres} {empleado.apellidos}")

        empleados[data["username"]] = empleado
    return empleados


def seed_disponibilidades(admin, empleados, turnos):
    rows = [
        ("maria.intriago", "Lunes", "Mañana", True),
        ("maria.intriago", "Miércoles", "Mañana", True),
        ("cristhian.tuarez", "Martes", "Tarde", True),
        ("cristhian.tuarez", "Viernes", "Noche", False),
        ("ana.zambrano", "Viernes", "Noche", True),
        ("luis.vera", "Sábado", "Mañana", False),
    ]
    for username, dia, turno_nombre, disponible in rows:
        get_or_create(
            Disponibilidad,
            id_empleado=empleados[username].id_empleado,
            fecha=DAY_DATES[dia],
            id_turno=turnos[turno_nombre].id_turno,
            defaults={
                "disponible": disponible,
                "motivo": None if disponible else "Dato de prueba",
                "creado_por": admin.id_usuario,
                "actualizado_por": admin.id_usuario,
            },
            label="Disponibilidad",
        )


def seed_preferencias(admin, empleados, turnos):
    rows = [
        ("maria.intriago", "Mañana", "PREFERIDO", "Alta"),
        ("cristhian.tuarez", "Noche", "EVITAR", "Media"),
    ]
    for username, turno_nombre, tipo, prioridad in rows:
        get_or_create(
            PreferenciaTurno,
            id_empleado=empleados[username].id_empleado,
            id_turno=turnos[turno_nombre].id_turno,
            activo=True,
            defaults={
                "tipo_preferencia": tipo,
                "peso": PRIORITY_WEIGHTS[prioridad],
                "creado_por": admin.id_usuario,
                "actualizado_por": admin.id_usuario,
            },
            label="Preferencia",
        )
    print(
        "[PENDIENTE] Preferencia de Ana Zambrano: el modelo actual no permite "
        "registrar día libre preferido sin asociarlo a un turno."
    )


def seed_requerimientos(admin, areas, cargos, turnos):
    rows = [
        (date(2026, 6, 29), "Emergencia", "Mañana", "Enfermera", 2),
        (date(2026, 7, 3), "UCI", "Noche", "Médico residente", 1),
        (date(2026, 7, 2), "Pediatría", "Tarde", "Auxiliar", 1),
        (date(2026, 7, 4), "Hospitalización", "Noche", "Enfermero", 1),
    ]
    for fecha, area_nombre, turno_nombre, cargo_nombre, cantidad in rows:
        get_or_create(
            RequerimientoTurno,
            fecha=fecha,
            id_turno=turnos[turno_nombre].id_turno,
            id_cargo=cargos[cargo_nombre].id_cargo,
            id_area=areas[area_nombre].id_area,
            activo=True,
            defaults={
                "cantidad_requerida": cantidad,
                "creado_por": admin.id_usuario,
                "actualizado_por": admin.id_usuario,
            },
            label="Requerimiento",
        )


def seed_permisos(admin, empleados):
    rows = [
        ("maria.intriago", "Permiso personal", date(2026, 7, 1), date(2026, 7, 1), "PENDIENTE"),
        ("cristhian.tuarez", "Capacitación", date(2026, 7, 3), date(2026, 7, 4), "APROBADO"),
        ("ana.zambrano", "Permiso médico", date(2026, 7, 5), date(2026, 7, 6), "PENDIENTE"),
    ]
    now = utc_now()
    for username, tipo, fecha_inicio, fecha_fin, estado in rows:
        permiso, created = get_or_create(
            SolicitudPermiso,
            id_empleado=empleados[username].id_empleado,
            tipo=tipo,
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
            defaults={
                "motivo": "Dato de prueba",
                "estado": estado,
                "fecha_solicitud": now,
                "fecha_respuesta": now if estado == "APROBADO" else None,
                "aprobado_por": admin.id_usuario if estado == "APROBADO" else None,
                "observaciones": "Aprobado en seed de desarrollo" if estado == "APROBADO" else None,
                "fecha_creacion": now,
                "fecha_actualizacion": now,
            },
            label="Permiso",
        )
        if not created and permiso.estado == "APROBADO":
            log_exists("Permiso aprobado por", permiso.aprobado_por)


def seed_horario(admin, empleados, turnos):
    horario, _ = get_or_create(
        Horario,
        nombre="Borrador semanal datos de prueba",
        defaults={
            "fecha_inicio": WEEK_START,
            "fecha_fin": WEEK_END,
            "estado": "BORRADOR",
            "fitness_score": Decimal("82.50"),
            "penalizaciones": '{"seed_dev": true}',
            "activo": True,
            "creado_por": admin.id_usuario,
            "actualizado_por": admin.id_usuario,
        },
        label="Horario",
    )
    rows = [
        (date(2026, 6, 29), "Mañana", "maria.intriago"),
        (date(2026, 6, 30), "Tarde", "cristhian.tuarez"),
        (date(2026, 7, 3), "Noche", "ana.zambrano"),
        (date(2026, 7, 4), "Mañana", "luis.vera"),
    ]
    for fecha, turno_nombre, username in rows:
        empleado = empleados[username]
        get_or_create(
            HorarioDetalle,
            id_horario=horario.id_horario,
            fecha=fecha,
            id_turno=turnos[turno_nombre].id_turno,
            id_empleado=empleado.id_empleado,
            defaults={
                "id_cargo": empleado.id_cargo,
                "id_area": empleado.id_area,
                "creado_por": admin.id_usuario,
                "actualizado_por": admin.id_usuario,
            },
            label="Horario detalle",
        )


def run_seed():
    print("== Seed de desarrollo OptiShift AI ==")
    roles = seed_roles()
    admin = seed_admin(roles)
    areas = seed_areas()
    cargos = seed_cargos(admin)
    turnos = seed_turnos(admin)
    empleados = seed_employee_users(roles, admin, areas, cargos)
    seed_disponibilidades(admin, empleados, turnos)
    seed_preferencias(admin, empleados, turnos)
    seed_requerimientos(admin, areas, cargos, turnos)
    seed_permisos(admin, empleados)
    seed_horario(admin, empleados, turnos)
    db.session.commit()
    print("== Seed completado correctamente ==")


if __name__ == "__main__":
    with app.app_context():
        try:
            run_seed()
        except Exception:
            db.session.rollback()
            print("== Error ejecutando seed. Se hizo rollback. ==")
            raise
