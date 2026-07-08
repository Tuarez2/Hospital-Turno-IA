"""Load realistic academic initial data for local development."""

import argparse
import os
import sys
import unicodedata
from datetime import date, timedelta, time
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
from scripts.create_admin import create_admin
from utils.datetime_utils import utc_now


ACADEMIC_WEEK_START = date(2026, 7, 7)
ACADEMIC_WEEK_START_ENV = "OPTISHIFT_SEED_FECHA_INICIO"
EMPLOYEE_PASSWORD = "Empleado123!"

ROLES = {
    "Administrador": "Acceso administrativo al sistema",
    "Planificador": "Gestiona datos y genera horarios",
    "Empleado": "Consulta su informacion de planificacion",
}

AREAS = {
    "Emergencia": "Atencion inmediata y estabilizacion de pacientes.",
    "UCI": "Unidad de cuidados intensivos para pacientes criticos.",
    "Hospitalización": "Seguimiento clinico de pacientes internados.",
    "Pediatría": "Atencion clinica de pacientes pediatricos.",
    "Cirugía": "Soporte asistencial para procesos quirurgicos.",
    "Laboratorio": "Procesamiento y soporte diagnostico hospitalario.",
}

CARGOS = {
    "Médico General": "Atencion medica general por turno.",
    "Médico Intensivista": "Atencion especializada en cuidados criticos.",
    "Enfermero/a": "Cuidado directo y seguimiento de pacientes.",
    "Auxiliar de Enfermería": "Apoyo asistencial al equipo de enfermeria.",
    "Técnico de Laboratorio": "Procesamiento de muestras y apoyo diagnostico.",
    "Camillero": "Traslado interno seguro de pacientes.",
}

TURNOS = {
    "Mañana": (time(7, 0), time(15, 0)),
    "Tarde": (time(15, 0), time(23, 0)),
    "Noche": (time(23, 0), time(7, 0)),
}

EMPLOYEES = [
    ("ana.zambrano", "ana.zambrano@optishift.local", "Ana Belen", "Zambrano Vera", "1714382956", "0984627351", "Enfermero/a", "Emergencia"),
    ("luis.cedeno", "luis.cedeno@optishift.local", "Luis Fernando", "Cedeno Moreira", "0927461853", "0995832146", "Médico General", "Emergencia"),
    ("maria.intriago", "maria.intriago@optishift.local", "Maria Jose", "Intriago Santos", "1306829471", "0987153624", "Auxiliar de Enfermería", "Hospitalización"),
    ("carlos.mendoza", "carlos.mendoza@optishift.local", "Carlos Andres", "Mendoza Ruiz", "0915738624", "0992468135", "Médico Intensivista", "UCI"),
    ("valeria.molina", "valeria.molina@optishift.local", "Valeria Estefania", "Molina Castro", "1723958610", "0986392751", "Enfermero/a", "UCI"),
    ("jorge.paredes", "jorge.paredes@optishift.local", "Jorge Luis", "Paredes Velez", "1319246875", "0993275846", "Camillero", "Cirugía"),
    ("daniela.vera", "daniela.vera@optishift.local", "Daniela Carolina", "Vera Solorzano", "0926381745", "0985247193", "Enfermero/a", "Pediatría"),
    ("kevin.quiroz", "kevin.quiroz@optishift.local", "Kevin Alexander", "Quiroz Macias", "1718624509", "0996814275", "Técnico de Laboratorio", "Laboratorio"),
    ("andrea.delgado", "andrea.delgado@optishift.local", "Andrea Monserrate", "Delgado Choez", "1307592468", "0983746251", "Auxiliar de Enfermería", "Pediatría"),
    ("miguel.alcivar", "miguel.alcivar@optishift.local", "Miguel Angel", "Alcivar Zamora", "0918462735", "0997183642", "Médico General", "Hospitalización"),
    ("paola.macias", "paola.macias@optishift.local", "Paola Alejandra", "Macias Loor", "1726849130", "0982317645", "Enfermero/a", "Hospitalización"),
    ("ricardo.vera", "ricardo.vera@optishift.local", "Ricardo Javier", "Vera Andrade", "1304869275", "0994627183", "Médico General", "Pediatría"),
    ("sofia.castro", "sofia.castro@optishift.local", "Sofia Gabriela", "Castro Ponce", "0927153846", "0986972415", "Auxiliar de Enfermería", "Emergencia"),
    ("esteban.reyes", "esteban.reyes@optishift.local", "Esteban Daniel", "Reyes Palacios", "1715938462", "0998542631", "Médico Intensivista", "UCI"),
    ("camila.lopez", "camila.lopez@optishift.local", "Camila Fernanda", "Lopez Cevallos", "1309275846", "0985167429", "Técnico de Laboratorio", "Laboratorio"),
    ("gabriel.santos", "gabriel.santos@optishift.local", "Gabriel Eduardo", "Santos Zamora", "0924817365", "0996251748", "Camillero", "Emergencia"),
    ("natalia.mora", "natalia.mora@optishift.local", "Natalia Isabel", "Mora Cedeño", "1712468395", "0987426135", "Enfermero/a", "Cirugía"),
    ("oscar.bravo", "oscar.bravo@optishift.local", "Oscar Alejandro", "Bravo Mieles", "1306952847", "0993718526", "Médico General", "Cirugía"),
    ("karla.romero", "karla.romero@optishift.local", "Karla Michelle", "Romero Zambrano", "0928374615", "0982637194", "Auxiliar de Enfermería", "Hospitalización"),
    ("diego.mendoza", "diego.mendoza@optishift.local", "Diego Armando", "Mendoza Paredes", "1717846293", "0995362817", "Enfermero/a", "Emergencia"),
]


def duration_hours(start, end):
    start_minutes = start.hour * 60 + start.minute
    end_minutes = end.hour * 60 + end.minute
    if end_minutes <= start_minutes:
        end_minutes += 24 * 60
    return Decimal(end_minutes - start_minutes) / Decimal(60)


def new_stats():
    return {
        "roles": {"creados": 0, "actualizados": 0, "existentes": 0},
        "areas": {"creados": 0, "actualizados": 0, "existentes": 0, "normalizados": 0},
        "cargos": {"creados": 0, "actualizados": 0, "existentes": 0, "normalizados": 0},
        "turnos": {"creados": 0, "actualizados": 0, "existentes": 0},
        "usuarios_empleado": {"creados": 0, "actualizados": 0, "existentes": 0},
        "empleados": {"creados": 0, "actualizados": 0, "existentes": 0},
        "requerimientos": {"creados": 0, "actualizados": 0, "existentes": 0},
        "preferencias": {"creados": 0, "actualizados": 0, "existentes": 0},
        "disponibilidades": {"creados": 0, "actualizados": 0, "existentes": 0},
        "permisos": {"creados": 0, "actualizados": 0, "existentes": 0},
    }


def _normalized_name(value):
    without_accents = "".join(
        char
        for char in unicodedata.normalize("NFKD", value or "")
        if not unicodedata.combining(char)
    )
    return " ".join(without_accents.lower().split())


def _same_values(item, values):
    return all(getattr(item, key) == value for key, value in values.items())


def _bump(stats, section, action):
    stats[section][action] += 1


def _merge_requirement_for_area(requirement, target_area_id):
    duplicate = RequerimientoTurno.query.filter_by(
        fecha=requirement.fecha,
        id_turno=requirement.id_turno,
        id_cargo=requirement.id_cargo,
        id_area=target_area_id,
        activo=requirement.activo,
    ).first()
    if duplicate and duplicate.id_requerimiento != requirement.id_requerimiento:
        duplicate.cantidad_requerida = max(
            duplicate.cantidad_requerida,
            requirement.cantidad_requerida,
        )
        db.session.delete(requirement)
    else:
        requirement.id_area = target_area_id


def _merge_requirement_for_cargo(requirement, target_cargo_id):
    duplicate = RequerimientoTurno.query.filter_by(
        fecha=requirement.fecha,
        id_turno=requirement.id_turno,
        id_cargo=target_cargo_id,
        id_area=requirement.id_area,
        activo=requirement.activo,
    ).first()
    if duplicate and duplicate.id_requerimiento != requirement.id_requerimiento:
        duplicate.cantidad_requerida = max(
            duplicate.cantidad_requerida,
            requirement.cantidad_requerida,
        )
        db.session.delete(requirement)
    else:
        requirement.id_cargo = target_cargo_id


def _merge_catalog_duplicate(model, source, target):
    if isinstance(source, Area):
        Empleado.query.filter_by(id_area=source.id_area).update(
            {"id_area": target.id_area}
        )
        Horario.query.filter_by(id_area=source.id_area).update(
            {"id_area": target.id_area}
        )
        HorarioDetalle.query.filter_by(id_area=source.id_area).update(
            {"id_area": target.id_area}
        )
        for requirement in RequerimientoTurno.query.filter_by(
            id_area=source.id_area
        ).all():
            _merge_requirement_for_area(requirement, target.id_area)
    elif isinstance(source, Cargo):
        Empleado.query.filter_by(id_cargo=source.id_cargo).update(
            {"id_cargo": target.id_cargo}
        )
        HorarioDetalle.query.filter_by(id_cargo=source.id_cargo).update(
            {"id_cargo": target.id_cargo}
        )
        for requirement in RequerimientoTurno.query.filter_by(
            id_cargo=source.id_cargo
        ).all():
            _merge_requirement_for_cargo(requirement, target.id_cargo)
    else:
        return
    db.session.delete(source)


def upsert_role(name, description, stats):
    role = Rol.query.filter_by(nombre=name).first()
    now = utc_now()
    if role is None:
        role = Rol(nombre=name, descripcion=description, activo=True, fecha_creacion=now, fecha_actualizacion=now)
        db.session.add(role)
        db.session.flush()
        _bump(stats, "roles", "creados")
    else:
        values = {
            "descripcion": description,
            "activo": True,
        }
        action = "existentes" if _same_values(role, values) else "actualizados"
        role.descripcion = description
        role.activo = True
        if action != "existentes":
            role.fecha_actualizacion = now
        _bump(stats, "roles", action)
    return role


def upsert_named(model, name, description, actor_id, stats, section):
    canonical = _normalized_name(name)
    matches = [
        item
        for item in model.query.all()
        if _normalized_name(item.nombre) == canonical
    ]
    item = next((match for match in matches if match.nombre == name), None)
    item = item or (matches[0] if matches else None)
    now = utc_now()
    if item is None:
        item = model(nombre=name, descripcion=description, activo=True)
        if hasattr(item, "creado_por"):
            item.creado_por = actor_id
        if hasattr(item, "actualizado_por"):
            item.actualizado_por = actor_id
        db.session.add(item)
        db.session.flush()
        _bump(stats, section, "creados")
    else:
        values = {"nombre": name, "descripcion": description, "activo": True}
        if hasattr(item, "actualizado_por"):
            values["actualizado_por"] = actor_id
        action = "existentes" if _same_values(item, values) else "actualizados"
        if item.nombre != name:
            action = "normalizados"
        item.descripcion = description
        item.activo = True
        item.nombre = name
        if hasattr(item, "actualizado_por"):
            item.actualizado_por = actor_id
        if action != "existentes":
            item.fecha_actualizacion = now
        _bump(stats, section, action)

    for duplicate in matches:
        if duplicate is not item:
            _merge_catalog_duplicate(model, duplicate, item)
            _bump(stats, section, "normalizados")
    return item


def upsert_turno(name, start, end, actor_id, stats):
    turno = Turno.query.filter_by(nombre=name).first()
    now = utc_now()
    values = {
        "hora_inicio": start,
        "hora_fin": end,
        "duracion_horas": duration_hours(start, end).quantize(Decimal("0.01")),
        "cruza_medianoche": end <= start,
        "activo": True,
        "actualizado_por": actor_id,
    }
    if turno is None:
        turno = Turno(
            nombre=name,
            creado_por=actor_id,
            fecha_creacion=now,
            fecha_actualizacion=now,
            **values,
        )
        db.session.add(turno)
        db.session.flush()
        _bump(stats, "turnos", "creados")
    else:
        action = "existentes" if _same_values(turno, values) else "actualizados"
        for key, value in values.items():
            setattr(turno, key, value)
        if action != "existentes":
            turno.fecha_actualizacion = now
        _bump(stats, "turnos", action)
    return turno


def upsert_employee(data, roles, cargos, areas, actor_id, stats):
    username, email, names, last_names, cedula, phone, cargo_name, area_name = data
    now = utc_now()
    user = Usuario.query.filter_by(correo=email).first()
    if user is None:
        user = Usuario.query.filter_by(nombre_usuario=username).first()
    if user is None:
        user = Usuario(
            nombre_usuario=username,
            correo=email,
            id_rol=roles["Empleado"].id_rol,
            activo=True,
            fecha_creacion=now,
            fecha_actualizacion=now,
        )
        user.set_password(EMPLOYEE_PASSWORD)
        db.session.add(user)
        db.session.flush()
        _bump(stats, "usuarios_empleado", "creados")
    else:
        password_ok = user.check_password(EMPLOYEE_PASSWORD)
        action = (
            "existentes"
            if user.nombre_usuario == username
            and user.correo == email
            and user.id_rol == roles["Empleado"].id_rol
            and user.activo is True
            and password_ok
            else "actualizados"
        )
        user.nombre_usuario = username
        user.correo = email
        user.id_rol = roles["Empleado"].id_rol
        user.activo = True
        if action != "existentes":
            user.fecha_actualizacion = now
        if not password_ok:
            user.set_password(EMPLOYEE_PASSWORD)
        _bump(stats, "usuarios_empleado", action)

    employee = Empleado.query.filter_by(cedula=cedula).first()
    values = {
        "id_usuario": user.id_usuario,
        "id_cargo": cargos[cargo_name].id_cargo,
        "id_area": areas[area_name].id_area,
        "nombres": names,
        "apellidos": last_names,
        "telefono": phone,
        "horas_contratadas": Decimal("40.00"),
        "horas_maximas_semana": Decimal("48.00"),
        "fecha_ingreso": date(2026, 1, 15),
        "activo": True,
        "actualizado_por": actor_id,
    }
    if employee is None:
        employee = Empleado(
            cedula=cedula,
            creado_por=actor_id,
            fecha_creacion=now,
            fecha_actualizacion=now,
            **values,
        )
        db.session.add(employee)
        db.session.flush()
        _bump(stats, "empleados", "creados")
    else:
        action = "existentes" if _same_values(employee, values) else "actualizados"
        for key, value in values.items():
            setattr(employee, key, value)
        if action != "existentes":
            employee.fecha_actualizacion = now
        _bump(stats, "empleados", action)
    return employee


def get_or_create_requirement(fecha, turno, cargo, area, amount, actor_id, stats):
    req = RequerimientoTurno.query.filter_by(
        fecha=fecha,
        id_turno=turno.id_turno,
        id_cargo=cargo.id_cargo,
        id_area=area.id_area,
        activo=True,
    ).first()
    if req is None:
        req = RequerimientoTurno(
            fecha=fecha,
            id_turno=turno.id_turno,
            id_cargo=cargo.id_cargo,
            id_area=area.id_area,
            cantidad_requerida=amount,
            activo=True,
            creado_por=actor_id,
            actualizado_por=actor_id,
        )
        db.session.add(req)
        _bump(stats, "requerimientos", "creados")
    else:
        action = (
            "existentes"
            if req.cantidad_requerida == amount and req.actualizado_por == actor_id
            else "actualizados"
        )
        req.cantidad_requerida = amount
        req.actualizado_por = actor_id
        _bump(stats, "requerimientos", action)
    return req


def seed_requirements(cargos, areas, turnos, actor_id, stats, fecha_inicio):
    plan = {
        "Emergencia": ["Médico General", "Enfermero/a", "Auxiliar de Enfermería"],
        "UCI": ["Médico Intensivista", "Enfermero/a"],
        "Hospitalización": ["Médico General", "Enfermero/a", "Auxiliar de Enfermería"],
        "Pediatría": ["Médico General", "Enfermero/a"],
        "Cirugía": ["Médico General", "Enfermero/a", "Camillero"],
        "Laboratorio": ["Técnico de Laboratorio"],
    }
    for offset in range(7):
        fecha = fecha_inicio + timedelta(days=offset)
        for area_name, cargo_names in plan.items():
            for turno in turnos.values():
                for cargo_name in cargo_names:
                    amount = 2 if cargo_name == "Enfermero/a" and turno.nombre != "Noche" else 1
                    get_or_create_requirement(
                        fecha,
                        turno,
                        cargos[cargo_name],
                        areas[area_name],
                        amount,
                        actor_id,
                        stats,
                    )


def seed_preferences_and_exceptions(employees, turnos, actor_id, stats, fecha_inicio):
    preference_rows = [
        ("ana.zambrano", "Mañana", "PREFERIDO", 3),
        ("carlos.mendoza", "Noche", "PREFERIDO", 2),
        ("maria.intriago", "Noche", "EVITAR", 2),
        ("natalia.mora", "Tarde", "PREFERIDO", 2),
    ]
    for username, turno_name, preference_type, weight in preference_rows:
        employee = employees[username]
        turno = turnos[turno_name]
        pref = PreferenciaTurno.query.filter_by(
            id_empleado=employee.id_empleado,
            id_turno=turno.id_turno,
            activo=True,
        ).first()
        if pref is None:
            db.session.add(
                PreferenciaTurno(
                    id_empleado=employee.id_empleado,
                    id_turno=turno.id_turno,
                    tipo_preferencia=preference_type,
                    peso=weight,
                    activo=True,
                    creado_por=actor_id,
                    actualizado_por=actor_id,
                )
            )
            _bump(stats, "preferencias", "creados")
        else:
            action = (
                "existentes"
                if pref.tipo_preferencia == preference_type
                and pref.peso == weight
                and pref.actualizado_por == actor_id
                else "actualizados"
            )
            pref.tipo_preferencia = preference_type
            pref.peso = weight
            pref.actualizado_por = actor_id
            _bump(stats, "preferencias", action)

    availability_rows = [
        ("maria.intriago", fecha_inicio + timedelta(days=1), "Noche", False, "Restriccion academica registrada"),
        ("gabriel.santos", fecha_inicio + timedelta(days=2), "Tarde", False, "Capacitacion interna"),
        ("kevin.quiroz", fecha_inicio + timedelta(days=3), "Mañana", True, "Disponibilidad confirmada"),
    ]
    for username, fecha, turno_name, available, reason in availability_rows:
        employee = employees[username]
        turno = turnos[turno_name]
        availability = Disponibilidad.query.filter_by(
            id_empleado=employee.id_empleado,
            fecha=fecha,
            id_turno=turno.id_turno,
        ).first()
        values = {
            "disponible": available,
            "motivo": reason,
            "actualizado_por": actor_id,
        }
        if availability is None:
            db.session.add(
                Disponibilidad(
                    id_empleado=employee.id_empleado,
                    fecha=fecha,
                    id_turno=turno.id_turno,
                    creado_por=actor_id,
                    **values,
                )
            )
            _bump(stats, "disponibilidades", "creados")
        else:
            action = "existentes" if _same_values(availability, values) else "actualizados"
            for key, value in values.items():
                setattr(availability, key, value)
            _bump(stats, "disponibilidades", action)

    permission_rows = [
        ("ana.zambrano", "Permiso medico", fecha_inicio + timedelta(days=4), fecha_inicio + timedelta(days=4), "PENDIENTE"),
        ("esteban.reyes", "Capacitacion", fecha_inicio + timedelta(days=2), fecha_inicio + timedelta(days=3), "APROBADO"),
    ]
    now = utc_now()
    for username, permit_type, start, end, status in permission_rows:
        employee = employees[username]
        permit = SolicitudPermiso.query.filter_by(
            id_empleado=employee.id_empleado,
            tipo=permit_type,
            fecha_inicio=start,
            fecha_fin=end,
        ).first()
        stable_values = {
            "motivo": "Registro academico de prueba local",
            "estado": status,
            "aprobado_por": actor_id if status == "APROBADO" else None,
            "observaciones": "Aprobado para validar restricciones de IA" if status == "APROBADO" else None,
        }
        create_values = {
            **stable_values,
            "fecha_solicitud": now,
            "fecha_respuesta": now if status == "APROBADO" else None,
            "fecha_actualizacion": now,
        }
        if permit is None:
            db.session.add(
                SolicitudPermiso(
                    id_empleado=employee.id_empleado,
                    tipo=permit_type,
                    fecha_inicio=start,
                    fecha_fin=end,
                    fecha_creacion=now,
                    **create_values,
                )
            )
            _bump(stats, "permisos", "creados")
        else:
            needs_response_date = status == "APROBADO" and permit.fecha_respuesta is None
            action = (
                "existentes"
                if _same_values(permit, stable_values) and not needs_response_date
                else "actualizados"
            )
            for key, value in stable_values.items():
                setattr(permit, key, value)
            if needs_response_date:
                permit.fecha_respuesta = now
            if action != "existentes":
                permit.fecha_actualizacion = now
            _bump(stats, "permisos", action)


def print_summary(stats, fecha_inicio):
    print("Datos iniciales academicos ficticios procesados correctamente.")
    print(f"Semana base cargada: {fecha_inicio.isoformat()}")
    print("Resumen:")
    for section, values in stats.items():
        details = ", ".join(
            f"{label}: {total}"
            for label, total in values.items()
            if total
        )
        print(f"- {section}: {details or 'sin cambios'}")
    print("Administrador disponible: admin@optishift.local / Admin123!")
    print("Contraseña por defecto de empleados ficticios: Empleado123!")


def seed_initial_data(fecha_inicio=ACADEMIC_WEEK_START):
    create_admin()
    stats = new_stats()
    roles = {
        name: upsert_role(name, description, stats)
        for name, description in ROLES.items()
    }
    admin = Usuario.query.filter_by(correo="admin@optishift.local").one()
    areas = {
        name: upsert_named(Area, name, description, admin.id_usuario, stats, "areas")
        for name, description in AREAS.items()
    }
    cargos = {
        name: upsert_named(Cargo, name, description, admin.id_usuario, stats, "cargos")
        for name, description in CARGOS.items()
    }
    turnos = {
        name: upsert_turno(name, start, end, admin.id_usuario, stats)
        for name, (start, end) in TURNOS.items()
    }
    employees = {
        item[0]: upsert_employee(item, roles, cargos, areas, admin.id_usuario, stats)
        for item in EMPLOYEES
    }
    seed_requirements(cargos, areas, turnos, admin.id_usuario, stats, fecha_inicio)
    seed_preferences_and_exceptions(
        employees,
        turnos,
        admin.id_usuario,
        stats,
        fecha_inicio,
    )
    db.session.commit()
    print_summary(stats, fecha_inicio)


def parse_fecha_inicio(value):
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError) as exc:
        raise argparse.ArgumentTypeError(
            "La fecha base debe usar formato YYYY-MM-DD"
        ) from exc


def parse_args():
    parser = argparse.ArgumentParser(
        description="Carga datos academicos ficticios para OptiShift AI."
    )
    parser.add_argument(
        "--fecha-inicio",
        default=os.getenv(
            ACADEMIC_WEEK_START_ENV,
            ACADEMIC_WEEK_START.isoformat(),
        ),
        type=parse_fecha_inicio,
        help=(
            "Fecha base de la semana academica en formato YYYY-MM-DD. "
            f"Tambien puede definirse con {ACADEMIC_WEEK_START_ENV}. "
            f"Valor por defecto: {ACADEMIC_WEEK_START.isoformat()}."
        ),
    )
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    with app.app_context():
        try:
            seed_initial_data(args.fecha_inicio)
        except Exception:
            db.session.rollback()
            raise
