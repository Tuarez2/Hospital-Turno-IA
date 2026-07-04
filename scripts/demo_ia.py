"""Herramienta oficial para datos demo de IA en OptiShift AI.

Uso:
    python scripts/demo_ia.py status
    python scripts/demo_ia.py reset-demo
    python scripts/demo_ia.py seed
    python scripts/demo_ia.py reset-seed
    python scripts/demo_ia.py reset-local-total --confirm LIMPIAR_BD_LOCAL

El reset demo elimina datos transaccionales demo cuando es seguro hacerlo y
desactiva usuarios/empleados/catalogos para conservar integridad referencial.
El reset local total elimina todos los datos de la base local, conservando la
estructura y la tabla de migraciones.
"""

import argparse
import os
import sys
from datetime import date, time, timedelta
from decimal import Decimal
from pathlib import Path

from sqlalchemy import and_, func, or_, text


ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app import app
from config import Config
from database.connection import db
from models.area import Area
from models.cargo import Cargo
from models.configuracion import Configuracion
from models.disponibilidad import Disponibilidad
from models.empleado import Empleado
from models.generacion_ia import GeneracionIA
from models.horario import Horario
from models.horario_detalle import HorarioDetalle
from models.preferencia_turno import PreferenciaTurno
from models.requerimiento_turno import RequerimientoTurno
from models.rol import Rol
from models.solicitud_permiso import SolicitudPermiso
from models.turno import Turno
from models.usuario import Usuario
from utils.datetime_utils import utc_now


DEMO_PREFIX = "IA Demo"
LIGHT_PREFIX = "IA Demo Ligero"
DEMO_PASSWORD = "DemoIA12345!"
WEEK_START = date(2026, 7, 20)
WEEK_END = date(2026, 7, 26)
WEEK_DAYS = [WEEK_START + timedelta(days=offset) for offset in range(7)]
WEEK_LABEL = "2026-W30"

DEMO_USER_PREFIXES = ("admin_demo", "ia_demo_%", "ia_ligero_%")
DEMO_EMAIL_PATTERNS = (
    "admin.demo@optishift.local",
    "ia.demo.%@optishift.local",
    "ia.ligero.%@optishift.local",
)
DEMO_CEDULA_PREFIXES = ("880000%", "881000%")
DEMO_NAME_PATTERNS = ("IA Demo%", "IA Demo Ligero%")
DEMO_SCHEDULE_PATTERNS = (
    "IA Demo%",
    "IA Demo Ligero%",
    "IA Demo ligera%",
    "Propuesta IA 2026-07-06%",
    "Propuesta IA 2026-07-20%",
)


def log(action, label, value):
    print(f"[{action}] {label}: {value}")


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


def ids(query, column):
    return [row[0] for row in query.with_entities(column).all()]


def like_any(column, patterns):
    return or_(*(column.like(pattern) for pattern in patterns))


def demo_users_query():
    return Usuario.query.filter(
        or_(
            like_any(Usuario.nombre_usuario, DEMO_USER_PREFIXES),
            like_any(Usuario.correo, DEMO_EMAIL_PATTERNS),
        )
    )


def demo_employees_query(user_ids=None):
    conditions = [like_any(Empleado.cedula, DEMO_CEDULA_PREFIXES)]
    if user_ids:
        conditions.append(Empleado.id_usuario.in_(user_ids))
    return Empleado.query.filter(or_(*conditions))


def demo_named_query(model):
    return model.query.filter(like_any(model.nombre, DEMO_NAME_PATTERNS))


def demo_schedule_query(user_ids=None):
    conditions = [
        like_any(Horario.nombre, DEMO_SCHEDULE_PATTERNS),
        and_(Horario.fecha_inicio >= date(2026, 7, 6), Horario.fecha_fin <= WEEK_END),
    ]
    if user_ids:
        conditions.append(Horario.creado_por.in_(user_ids))
    return Horario.query.filter(or_(*conditions))


def count(model):
    return db.session.query(func.count(model.__mapper__.primary_key[0])).scalar() or 0


def database_target_display():
    uri = str(Config.SQLALCHEMY_DATABASE_URI)
    if "@" in uri:
        return uri.rsplit("@", 1)[-1]
    return uri


def table_counts():
    return {
        table.name: db.session.execute(
            text(f"SELECT COUNT(*) FROM `{table.name}`")
        ).scalar()
        for table in db.metadata.sorted_tables
        if table.name != "alembic_version"
    }


def active_count(model):
    if not hasattr(model, "activo"):
        return count(model)
    return model.query.filter(model.activo.is_(True)).count()


def delete_query(query, label):
    total = query.count()
    if total:
        query.delete(synchronize_session=False)
    print(f"[RESET] {label} eliminados: {total}")
    return total


def deactivate_records(records, label):
    now = utc_now()
    total = 0
    for record in records:
        if hasattr(record, "activo") and record.activo:
            record.activo = False
            total += 1
        if hasattr(record, "fecha_actualizacion"):
            record.fecha_actualizacion = now
    print(f"[RESET] {label} desactivados: {total}")
    return total


def status():
    print("== Estado demo IA OptiShift AI ==")
    print(f"Base de datos: {database_target_display()}")
    print(f"Semana demo oficial: {WEEK_LABEL} ({WEEK_START} a {WEEK_END})")
    rows = [
        ("roles", count(Rol)),
        ("usuarios", count(Usuario)),
        ("empleados", count(Empleado)),
        ("cargos", count(Cargo)),
        ("areas", count(Area)),
        ("turnos", count(Turno)),
        ("requerimientos activos", active_count(RequerimientoTurno)),
        ("permisos", count(SolicitudPermiso)),
        ("disponibilidades", count(Disponibilidad)),
        ("preferencias", count(PreferenciaTurno)),
        ("horarios", count(Horario)),
        ("detalles de horario", count(HorarioDetalle)),
        ("generaciones IA", count(GeneracionIA)),
        ("configuracion", count(Configuracion)),
    ]
    for label, value in rows:
        print(f"{label}: {value}")

    user_ids = ids(demo_users_query(), Usuario.id_usuario)
    employee_ids = ids(demo_employees_query(user_ids), Empleado.id_empleado)
    cargo_ids = ids(demo_named_query(Cargo), Cargo.id_cargo)
    area_ids = ids(demo_named_query(Area), Area.id_area)
    turno_ids = ids(demo_named_query(Turno), Turno.id_turno)
    req_conditions = []
    if cargo_ids:
        req_conditions.append(RequerimientoTurno.id_cargo.in_(cargo_ids))
    if area_ids:
        req_conditions.append(RequerimientoTurno.id_area.in_(area_ids))
    if turno_ids:
        req_conditions.append(RequerimientoTurno.id_turno.in_(turno_ids))
    demo_req_count = 0
    if req_conditions:
        demo_req_count = RequerimientoTurno.query.filter(
            RequerimientoTurno.activo.is_(True),
            or_(*req_conditions),
        ).count()
    demo_schedule_count = demo_schedule_query(user_ids).filter(
        Horario.activo.is_(True)
    ).count()
    print("empleados demo IA activos:", demo_employees_query(user_ids).filter(Empleado.activo.is_(True)).count())
    print("requerimientos demo IA activos:", demo_req_count)
    print("horarios demo IA activos:", demo_schedule_count)
    print("usuarios demo IA encontrados:", len(user_ids))
    print("empleados demo IA encontrados:", len(employee_ids))


def reset_demo():
    print("== Reset demo IA OptiShift AI ==")
    print("Alcance: solo datos marcados como demo IA.")

    user_ids = ids(demo_users_query(), Usuario.id_usuario)
    employee_ids = ids(demo_employees_query(user_ids), Empleado.id_empleado)
    cargo_ids = ids(demo_named_query(Cargo), Cargo.id_cargo)
    area_ids = ids(demo_named_query(Area), Area.id_area)
    turno_ids = ids(demo_named_query(Turno), Turno.id_turno)
    schedule_ids = ids(demo_schedule_query(user_ids), Horario.id_horario)

    if schedule_ids:
        delete_query(
            HorarioDetalle.query.filter(HorarioDetalle.id_horario.in_(schedule_ids)),
            "detalles de horario demo",
        )
        delete_query(
            Horario.query.filter(Horario.id_horario.in_(schedule_ids)),
            "horarios demo",
        )
    else:
        print("[RESET] horarios demo eliminados: 0")
        print("[RESET] detalles de horario demo eliminados: 0")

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
        print("[RESET] disponibilidades demo eliminados: 0")
        print("[RESET] preferencias demo eliminados: 0")
        print("[RESET] permisos demo eliminados: 0")

    req_conditions = []
    if cargo_ids:
        req_conditions.append(RequerimientoTurno.id_cargo.in_(cargo_ids))
    if area_ids:
        req_conditions.append(RequerimientoTurno.id_area.in_(area_ids))
    if turno_ids:
        req_conditions.append(RequerimientoTurno.id_turno.in_(turno_ids))
    if req_conditions:
        delete_query(
            RequerimientoTurno.query.filter(or_(*req_conditions)),
            "requerimientos demo",
        )
    else:
        print("[RESET] requerimientos demo eliminados: 0")

    deactivate_records(demo_employees_query(user_ids).all(), "empleados demo")
    deactivate_records(demo_users_query().all(), "usuarios demo")
    deactivate_records(demo_named_query(Cargo).all(), "cargos demo")
    deactivate_records(demo_named_query(Area).all(), "areas demo")
    deactivate_records(demo_named_query(Turno).all(), "turnos demo")
    db.session.commit()
    print("== Reset demo IA completado ==")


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
        rol.fecha_actualizacion = utc_now()
        log("OK", "Rol", nombre)
    return rol


def get_or_create_user(nombre_usuario, correo, rol, active=True):
    usuario = Usuario.query.filter(
        or_(Usuario.nombre_usuario == nombre_usuario, Usuario.correo == correo)
    ).first()
    now = utc_now()
    if not usuario:
        usuario = Usuario(
            id_rol=rol.id_rol,
            nombre_usuario=nombre_usuario,
            correo=correo,
            activo=active,
            fecha_creacion=now,
            fecha_actualizacion=now,
        )
        usuario.set_password(DEMO_PASSWORD)
        db.session.add(usuario)
        db.session.flush()
        log("CREADO", "Usuario", nombre_usuario)
    else:
        usuario.id_rol = rol.id_rol
        usuario.nombre_usuario = nombre_usuario
        usuario.correo = correo
        usuario.activo = active
        usuario.set_password(DEMO_PASSWORD)
        usuario.fecha_actualizacion = now
        log("OK", "Usuario", nombre_usuario)
    return usuario


def get_or_create_area(nombre, descripcion):
    area = Area.query.filter_by(nombre=nombre).first()
    now = utc_now()
    if not area:
        area = Area(nombre=nombre, descripcion=descripcion, activo=True)
        db.session.add(area)
        db.session.flush()
        log("CREADO", "Area", nombre)
    else:
        area.descripcion = descripcion
        area.activo = True
        area.fecha_actualizacion = now
        log("OK", "Area", nombre)
    return area


def get_or_create_cargo(nombre, descripcion, actor_id):
    cargo = Cargo.query.filter_by(nombre=nombre).first()
    now = utc_now()
    if not cargo:
        cargo = Cargo(
            nombre=nombre,
            descripcion=descripcion,
            activo=True,
            creado_por=actor_id,
            actualizado_por=actor_id,
            fecha_creacion=now,
            fecha_actualizacion=now,
        )
        db.session.add(cargo)
        db.session.flush()
        log("CREADO", "Cargo", nombre)
    else:
        cargo.descripcion = descripcion
        cargo.activo = True
        cargo.actualizado_por = actor_id
        cargo.fecha_actualizacion = now
        log("OK", "Cargo", nombre)
    return cargo


def get_or_create_turno(nombre, inicio_text, fin_text, actor_id):
    inicio = parse_time(inicio_text)
    fin = parse_time(fin_text)
    turno = Turno.query.filter_by(nombre=nombre).first()
    now = utc_now()
    if not turno:
        turno = Turno(
            nombre=nombre,
            hora_inicio=inicio,
            hora_fin=fin,
            duracion_horas=shift_duration(inicio, fin),
            cruza_medianoche=fin <= inicio,
            activo=True,
            creado_por=actor_id,
            actualizado_por=actor_id,
            fecha_creacion=now,
            fecha_actualizacion=now,
        )
        db.session.add(turno)
        db.session.flush()
        log("CREADO", "Turno", nombre)
    else:
        turno.hora_inicio = inicio
        turno.hora_fin = fin
        turno.duracion_horas = shift_duration(inicio, fin)
        turno.cruza_medianoche = fin <= inicio
        turno.activo = True
        turno.actualizado_por = actor_id
        turno.fecha_actualizacion = now
        log("OK", "Turno", nombre)
    return turno


def employee_rows():
    groups = [
        ("Enfermeria", 8, ["Emergencia", "Emergencia", "Emergencia", "Emergencia", "UCI", "UCI", "UCI", "UCI"]),
        ("Medico", 5, ["Emergencia", "Emergencia", "Emergencia", "UCI", "UCI"]),
        ("Auxiliar", 5, ["Hospitalizacion", "Hospitalizacion", "Hospitalizacion", "Hospitalizacion", "Emergencia"]),
        ("Tecnico", 4, ["Hospitalizacion", "Hospitalizacion", "UCI", "UCI"]),
        ("Terapia", 2, ["UCI", "Emergencia"]),
    ]
    rows = []
    index = 1
    for cargo, total, areas in groups:
        for offset in range(total):
            rows.append(
                {
                    "username": f"ia_demo_emp_{index:02d}",
                    "email": f"ia.demo.emp.{index:02d}@optishift.local",
                    "cedula": f"880000{index:04d}",
                    "nombres": f"IA Demo {cargo}",
                    "apellidos": f"Empleado {index:02d}",
                    "telefono": f"09988{index:05d}",
                    "cargo": cargo,
                    "area": areas[offset],
                    "horas_contratadas": Decimal("40.00"),
                    "horas_maximas_semana": Decimal("48.00"),
                    "activo": True,
                }
            )
            index += 1
    return rows


def get_or_create_employee(data, roles, cargos, areas, actor_id):
    usuario = get_or_create_user(
        data["username"],
        data["email"],
        roles["Empleado"],
        active=data["activo"],
    )
    empleado = Empleado.query.filter_by(cedula=data["cedula"]).first()
    now = utc_now()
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
            fecha_creacion=now,
            fecha_actualizacion=now,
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
        empleado.fecha_actualizacion = now
        log("OK", "Empleado", f"{data['nombres']} {data['apellidos']}")
    return empleado


def upsert_requirement(fecha, turno, cargo, area, cantidad, actor_id):
    req = RequerimientoTurno.query.filter_by(
        fecha=fecha,
        id_turno=turno.id_turno,
        id_cargo=cargo.id_cargo,
        id_area=area.id_area,
    ).first()
    now = utc_now()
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
            fecha_creacion=now,
            fecha_actualizacion=now,
        )
        db.session.add(req)
        db.session.flush()
        action = "CREADO"
    else:
        req.cantidad_requerida = cantidad
        req.activo = True
        req.actualizado_por = actor_id
        req.fecha_actualizacion = now
        action = "OK"
    log(
        action,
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
    now = utc_now()
    if not disponibilidad:
        disponibilidad = Disponibilidad(
            id_empleado=empleado.id_empleado,
            fecha=fecha,
            id_turno=turno.id_turno,
            disponible=disponible,
            motivo=motivo,
            creado_por=actor_id,
            actualizado_por=actor_id,
            fecha_creacion=now,
            fecha_actualizacion=now,
        )
        db.session.add(disponibilidad)
        db.session.flush()
        action = "CREADO"
    else:
        disponibilidad.disponible = disponible
        disponibilidad.motivo = motivo
        disponibilidad.actualizado_por = actor_id
        disponibilidad.fecha_actualizacion = now
        action = "OK"
    log(action, "Disponibilidad", f"{empleado.cedula} {fecha} {turno.nombre}")
    return disponibilidad


def upsert_preference(empleado, turno, tipo, peso, actor_id):
    preferencia = PreferenciaTurno.query.filter_by(
        id_empleado=empleado.id_empleado,
        id_turno=turno.id_turno,
    ).first()
    now = utc_now()
    if not preferencia:
        preferencia = PreferenciaTurno(
            id_empleado=empleado.id_empleado,
            id_turno=turno.id_turno,
            tipo_preferencia=tipo,
            peso=peso,
            activo=True,
            creado_por=actor_id,
            actualizado_por=actor_id,
            fecha_creacion=now,
            fecha_actualizacion=now,
        )
        db.session.add(preferencia)
        db.session.flush()
        action = "CREADO"
    else:
        preferencia.tipo_preferencia = tipo
        preferencia.peso = peso
        preferencia.activo = True
        preferencia.actualizado_por = actor_id
        preferencia.fecha_actualizacion = now
        action = "OK"
    log(action, "Preferencia", f"{empleado.cedula} {turno.nombre} {tipo}")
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
            observaciones=f"{DEMO_PREFIX}: aprobado por dataset oficial",
            fecha_creacion=now,
            fecha_actualizacion=now,
        )
        db.session.add(permiso)
        db.session.flush()
        action = "CREADO"
    else:
        permiso.motivo = f"{DEMO_PREFIX}: permiso aprobado para probar bloqueo IA"
        permiso.estado = "APROBADO"
        permiso.fecha_respuesta = now
        permiso.aprobado_por = actor_id
        permiso.observaciones = f"{DEMO_PREFIX}: aprobado por dataset oficial"
        permiso.fecha_actualizacion = now
        action = "OK"
    log(action, "Permiso aprobado", f"{empleado.cedula} {fecha_inicio}")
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
        "admin_demo",
        "admin.demo@optishift.local",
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
            "Area demo oficial para cobertura de emergencia.",
        ),
        "UCI": get_or_create_area(
            f"{DEMO_PREFIX} UCI",
            "Area demo oficial para cobertura critica.",
        ),
        "Hospitalizacion": get_or_create_area(
            f"{DEMO_PREFIX} Hospitalizacion",
            "Area demo oficial para cobertura hospitalaria.",
        ),
    }


def seed_cargos(actor_id):
    return {
        "Enfermeria": get_or_create_cargo(
            f"{DEMO_PREFIX} Enfermeria",
            "Cargo clinico principal para turnos 24/7.",
            actor_id,
        ),
        "Medico": get_or_create_cargo(
            f"{DEMO_PREFIX} Medico",
            "Cargo medico para cobertura asistencial.",
            actor_id,
        ),
        "Auxiliar": get_or_create_cargo(
            f"{DEMO_PREFIX} Auxiliar",
            "Cargo auxiliar para apoyo hospitalario.",
            actor_id,
        ),
        "Tecnico": get_or_create_cargo(
            f"{DEMO_PREFIX} Tecnico",
            "Cargo tecnico para requerimientos puntuales.",
            actor_id,
        ),
        "Terapia": get_or_create_cargo(
            f"{DEMO_PREFIX} Terapia Respiratoria",
            "Cargo especializado para pruebas de preferencias.",
            actor_id,
        ),
    }


def seed_turnos(actor_id):
    return {
        "Manana": get_or_create_turno(
            f"{DEMO_PREFIX} Manana", "07:00", "15:00", actor_id
        ),
        "Tarde": get_or_create_turno(
            f"{DEMO_PREFIX} Tarde", "15:00", "23:00", actor_id
        ),
        "Noche": get_or_create_turno(
            f"{DEMO_PREFIX} Noche", "23:00", "07:00", actor_id
        ),
    }


def seed_employees(roles, cargos, areas, actor_id):
    empleados = {}
    for row in employee_rows():
        empleados[row["username"]] = get_or_create_employee(
            row, roles, cargos, areas, actor_id
        )
    return empleados


def seed_requirements(cargos, areas, turnos, actor_id):
    for day in WEEK_DAYS:
        upsert_requirement(
            day, turnos["Manana"], cargos["Enfermeria"], areas["Emergencia"], 1, actor_id
        )
        upsert_requirement(
            day, turnos["Tarde"], cargos["Enfermeria"], areas["UCI"], 1, actor_id
        )
        upsert_requirement(
            day, turnos["Noche"], cargos["Medico"], areas["Emergencia"], 1, actor_id
        )

    for day in (WEEK_DAYS[0], WEEK_DAYS[2], WEEK_DAYS[4]):
        upsert_requirement(
            day, turnos["Manana"], cargos["Auxiliar"], areas["Hospitalizacion"], 1, actor_id
        )
    for day in (WEEK_DAYS[1], WEEK_DAYS[3]):
        upsert_requirement(
            day, turnos["Tarde"], cargos["Tecnico"], areas["Hospitalizacion"], 1, actor_id
        )


def seed_permissions(empleados, actor_id):
    rows = [
        ("ia_demo_emp_02", "Permiso IA Demo 01", WEEK_DAYS[0], WEEK_DAYS[0]),
        ("ia_demo_emp_10", "Permiso IA Demo 02", WEEK_DAYS[1], WEEK_DAYS[1]),
    ]
    for username, tipo, inicio, fin in rows:
        upsert_permission(empleados[username], tipo, inicio, fin, actor_id)


def seed_availabilities(empleados, turnos, actor_id):
    rows = [
        ("ia_demo_emp_01", WEEK_DAYS[0], "Manana"),
        ("ia_demo_emp_06", WEEK_DAYS[2], "Tarde"),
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
        ("ia_demo_emp_11", "Noche"),
        ("ia_demo_emp_16", "Manana"),
        ("ia_demo_emp_22", "Tarde"),
    ]
    avoid = [
        ("ia_demo_emp_04", "Noche"),
        ("ia_demo_emp_08", "Tarde"),
        ("ia_demo_emp_13", "Manana"),
        ("ia_demo_emp_18", "Noche"),
        ("ia_demo_emp_21", "Manana"),
    ]
    for username, turno_key in preferred:
        upsert_preference(empleados[username], turnos[turno_key], "PREFERIDO", 2, actor_id)
    for username, turno_key in avoid:
        upsert_preference(empleados[username], turnos[turno_key], "EVITAR", 3, actor_id)


def seed():
    print("== Seed demo IA oficial OptiShift AI ==")
    print(f"Periodo demo: {WEEK_START} a {WEEK_END} ({WEEK_LABEL})")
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
    print("== Seed demo IA oficial completado ==")
    print(f"Planificador: {planner.correo} / {DEMO_PASSWORD}")
    print(f"Semana: {WEEK_LABEL}")


def reset_seed():
    reset_demo()
    seed()
    status()


def ensure_reset_local_total_allowed(confirm):
    if confirm != "LIMPIAR_BD_LOCAL":
        raise RuntimeError(
            "reset-local-total requiere --confirm LIMPIAR_BD_LOCAL exactamente."
        )

    env_values = {
        "FLASK_ENV": os.getenv("FLASK_ENV", ""),
        "APP_ENV": os.getenv("APP_ENV", ""),
        "ENV": os.getenv("ENV", ""),
    }
    lowered = {key: value.lower() for key, value in env_values.items()}
    if any(value in {"prod", "production"} for value in lowered.values()):
        raise RuntimeError("reset-local-total bloqueado: entorno de produccion detectado.")

    host = (Config.MYSQL_HOST or "").lower()
    db_name = (Config.MYSQL_DB or "").lower()
    if "prod" in db_name or "production" in db_name:
        raise RuntimeError(
            "reset-local-total bloqueado: nombre de base con apariencia productiva."
        )
    local_host = host in {"localhost", "127.0.0.1", "::1"}
    local_env = any(value in {"dev", "development", "local", "test", "testing"} for value in lowered.values())
    local_db_name = any(token in db_name for token in ("dev", "local", "test", "demo", "opti"))
    if not (local_host or local_env or local_db_name):
        raise RuntimeError(
            "reset-local-total bloqueado: no se pudo garantizar entorno local/desarrollo."
        )


def reset_local_total(confirm):
    ensure_reset_local_total_allowed(confirm)
    print("== ADVERTENCIA: reset-local-total eliminara datos de la base local ==")
    print(f"Base objetivo: {database_target_display()}")
    print("No elimina archivos, migraciones de Alembic ni estructura de tablas.")
    tables = [
        table
        for table in reversed(db.metadata.sorted_tables)
        if table.name != "alembic_version"
    ]
    try:
        for table in tables:
            result = db.session.execute(table.delete())
            print(f"[RESET-LOCAL] {table.name}: {result.rowcount or 0}")
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
    print("== reset-local-total completado ==")


def reset_all_local(confirm):
    print("Aviso: reset-all-local es alias legacy. Use reset-local-total.")
    reset_local_total(confirm)


def parse_args():
    parser = argparse.ArgumentParser(description="Datos demo IA OptiShift AI")
    subparsers = parser.add_subparsers(dest="command", required=True)
    for command in ("status", "reset-demo", "seed", "reset-seed"):
        subparsers.add_parser(command)
    reset_local = subparsers.add_parser("reset-local-total")
    reset_local.add_argument("--confirm", required=True)
    reset_all = subparsers.add_parser("reset-all-local")
    reset_all.add_argument("--confirm", required=True)
    return parser.parse_args()


def main():
    args = parse_args()
    with app.app_context():
        try:
            if args.command == "status":
                status()
            elif args.command == "reset-demo":
                reset_demo()
            elif args.command == "seed":
                seed()
            elif args.command == "reset-seed":
                reset_seed()
            elif args.command == "reset-local-total":
                reset_local_total(args.confirm)
            elif args.command == "reset-all-local":
                reset_all_local(args.confirm)
        except Exception:
            db.session.rollback()
            raise


if __name__ == "__main__":
    main()
