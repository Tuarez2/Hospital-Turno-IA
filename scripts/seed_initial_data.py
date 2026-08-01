"""Carga un escenario académico realista para desarrollo local.

Este script pertenece a herramientas operativas. Crea roles, catálogos,
empleados, requerimientos, permisos y preferencias suficientes para demostrar
el flujo completo de planificación e IA.
"""

import argparse
import os
import sys
import unicodedata
from collections import defaultdict
from datetime import date, time, timedelta
from decimal import Decimal
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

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
from scripts.create_admin import (
    ADMIN_PASSWORD_ENV,
    create_admin,
    resolve_admin_credentials,
)
from utils.datetime_utils import utc_now


ACADEMIC_WEEK_START = date(2026, 7, 7)
ACADEMIC_WEEK_START_ENV = "OPTISHIFT_SEED_FECHA_INICIO"
EMPLOYEE_PASSWORD_ENV = "OPTISHIFT_SEED_EMPLOYEE_PASSWORD"
ACADEMIC_CONTRACTED_HOURS = Decimal("48.00")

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

STAFFING_PLAN = {
    "Emergencia": {
        "Médico General": 6,
        "Enfermero/a": 10,
        "Auxiliar de Enfermería": 6,
        "Camillero": 4,
    },
    "UCI": {
        "Médico Intensivista": 4,
        "Enfermero/a": 9,
        "Auxiliar de Enfermería": 6,
    },
    "Hospitalización": {
        "Médico General": 3,
        "Enfermero/a": 9,
        "Auxiliar de Enfermería": 6,
        "Camillero": 3,
    },
    "Pediatría": {
        "Médico General": 3,
        "Enfermero/a": 6,
        "Auxiliar de Enfermería": 4,
    },
    "Cirugía": {
        "Médico General": 3,
        "Enfermero/a": 6,
        "Auxiliar de Enfermería": 4,
        "Camillero": 2,
    },
    "Laboratorio": {
        "Técnico de Laboratorio": 6,
    },
}

REQUIREMENT_TEMPLATE = {
    "Emergencia": {
        "Mañana": {
            "Médico General": 2,
            "Enfermero/a": 3,
            "Auxiliar de Enfermería": 2,
            "Camillero": 1,
        },
        "Tarde": {
            "Médico General": 2,
            "Enfermero/a": 3,
            "Auxiliar de Enfermería": 2,
            "Camillero": 1,
        },
        "Noche": {
            "Médico General": 1,
            "Enfermero/a": 2,
            "Auxiliar de Enfermería": 1,
            "Camillero": 1,
        },
    },
    "UCI": {
        "Mañana": {
            "Médico Intensivista": 1,
            "Enfermero/a": 3,
            "Auxiliar de Enfermería": 2,
        },
        "Tarde": {
            "Médico Intensivista": 1,
            "Enfermero/a": 3,
            "Auxiliar de Enfermería": 2,
        },
        "Noche": {
            "Médico Intensivista": 1,
            "Enfermero/a": 1,
            "Auxiliar de Enfermería": 1,
        },
    },
    "Hospitalización": {
        "Mañana": {
            "Médico General": 1,
            "Enfermero/a": 3,
            "Auxiliar de Enfermería": 2,
            "Camillero": 1,
        },
        "Tarde": {
            "Médico General": 1,
            "Enfermero/a": 3,
            "Auxiliar de Enfermería": 2,
            "Camillero": 1,
        },
        "Noche": {
            "Enfermero/a": 1,
            "Auxiliar de Enfermería": 1,
        },
    },
    "Pediatría": {
        "Mañana": {
            "Médico General": 1,
            "Enfermero/a": 2,
            "Auxiliar de Enfermería": 1,
        },
        "Tarde": {
            "Médico General": 1,
            "Enfermero/a": 2,
            "Auxiliar de Enfermería": 1,
        },
        "Noche": {
            "Enfermero/a": 1,
            "Auxiliar de Enfermería": 1,
        },
    },
    "Cirugía": {
        "Mañana": {
            "Médico General": 1,
            "Enfermero/a": 2,
            "Auxiliar de Enfermería": 1,
            "Camillero": 1,
        },
        "Tarde": {
            "Médico General": 1,
            "Enfermero/a": 2,
            "Auxiliar de Enfermería": 1,
        },
        "Noche": {
            "Enfermero/a": 1,
            "Auxiliar de Enfermería": 1,
        },
    },
    "Laboratorio": {
        "Mañana": {"Técnico de Laboratorio": 2},
        "Tarde": {"Técnico de Laboratorio": 2},
        "Noche": {"Técnico de Laboratorio": 1},
    },
}

NAME_POOL = [
    ("Ana Belen", "Zambrano Vera"),
    ("Luis Fernando", "Cedeno Moreira"),
    ("Maria Jose", "Intriago Santos"),
    ("Carlos Andres", "Mendoza Ruiz"),
    ("Valeria Estefania", "Molina Castro"),
    ("Jorge Luis", "Paredes Velez"),
    ("Daniela Carolina", "Vera Solorzano"),
    ("Kevin Alexander", "Quiroz Macias"),
    ("Andrea Monserrate", "Delgado Choez"),
    ("Miguel Angel", "Alcivar Zamora"),
    ("Paola Alejandra", "Macias Loor"),
    ("Ricardo Javier", "Vera Andrade"),
    ("Sofia Gabriela", "Castro Ponce"),
    ("Esteban Daniel", "Reyes Palacios"),
    ("Camila Fernanda", "Lopez Cevallos"),
    ("Gabriel Eduardo", "Santos Zamora"),
    ("Natalia Isabel", "Mora Cedeno"),
    ("Oscar Alejandro", "Bravo Mieles"),
    ("Karla Michelle", "Romero Zambrano"),
    ("Diego Armando", "Mendoza Paredes"),
    ("Lorena Patricia", "Viteri Andrade"),
    ("Julio Cesar", "Espinoza Mera"),
    ("Marcia Elena", "Cedeño Parrales"),
    ("Fabricio Ivan", "Ortega Salinas"),
    ("Adriana Lucia", "Cabrera Pino"),
    ("Sebastian Ignacio", "Rivas Chica"),
    ("Monica Abigail", "Navarrete Burgos"),
    ("Patricio David", "Guerrero Lema"),
    ("Fernanda Alejandra", "Salazar Jaramillo"),
    ("Raul Santiago", "Benitez Castro"),
    ("Gabriela Victoria", "Montalvo Rios"),
    ("Ivan Mauricio", "Valencia Cordero"),
    ("Silvana Maribel", "Vargas Hidalgo"),
    ("Cristian Xavier", "Cevallos Roldan"),
    ("Elena Beatriz", "Pacheco Molina"),
    ("Ruben Dario", "Palma Zamora"),
    ("Priscila Daniela", "Morales Vinueza"),
    ("Mario Alberto", "Tobar Almeida"),
    ("Veronica Paola", "Cantos Ayala"),
    ("Juan Pablo", "Naranjo Vera"),
    ("Diana Carolina", "Lara Benavides"),
    ("Hector Manuel", "Figueroa Cedeño"),
    ("Rocio Alexandra", "Mejia Quintero"),
    ("Alvaro Nicolas", "Velasco Bravo"),
    ("Marcela Alejandra", "Cornejo Tapia"),
    ("Byron Andres", "Pazmiño Delgado"),
    ("Cecilia Maritza", "Galarza Mora"),
    ("Gustavo Adolfo", "Andrade Viteri"),
    ("Jessenia Pilar", "Rendon Chavez"),
    ("Nicolas Eduardo", "Garcia Ponce"),
    ("Tamara Lizbeth", "Sanchez Loor"),
    ("Victor Hugo", "Menendez Ruiz"),
    ("Lissette Anahi", "Velez Castro"),
    ("Andres Felipe", "Pino Cevallos"),
    ("Mayra Alejandra", "Ponce Solis"),
    ("Franklin Roberto", "Mora Intriago"),
    ("Erika Marisol", "Cedeño Santos"),
    ("Leonardo Javier", "Macas Romero"),
    ("Pamela Cristina", "Recalde Flores"),
    ("Milton Patricio", "Rosales Mero"),
    ("Viviana Estefania", "Chavez Aguilar"),
    ("Eduardo Sebastian", "Cueva Molina"),
    ("Claudia Vanessa", "Hurtado Quimis"),
    ("Nelson Enrique", "Baque Vera"),
    ("Tatiana Elizabeth", "Suarez Moreira"),
    ("Santiago Ariel", "Mera Alvarado"),
    ("Martha Cecilia", "Palacios Castro"),
    ("Jonathan Ariel", "Barcia Zambrano"),
    ("Angie Nicole", "Loor Cedeño"),
    ("Pablo Emilio", "Rivadeneira Torres"),
    ("Alejandra Noemi", "Saltos Paredes"),
    ("Marcos Vinicio", "Cantos Velez"),
    ("Johana Maricela", "Cevallos Reyes"),
    ("Henry Alexander", "Quijije Pinargote"),
    ("Belinda Raquel", "Mendoza Alcivar"),
    ("Rodrigo Daniel", "Zapata Villacis"),
    ("Irene Tatiana", "Villacres Cordero"),
    ("Cristina Fernanda", "Arroyo Delgado"),
    ("Mauricio Javier", "Burgos Arteaga"),
    ("Norma Patricia", "Zuniga Carrillo"),
    ("Alexis Daniel", "Ramos Paredes"),
    ("Gina Lourdes", "Cedeño Farias"),
    ("Fausto Enrique", "Cordero Silva"),
    ("Carolina Abigail", "Valarezo Ponce"),
    ("Omar Vicente", "Espinel Calderon"),
    ("Lucia Mercedes", "Villamar Cevallos"),
    ("Mateo Sebastian", "Ordonez Hidalgo"),
    ("Noemi Abigail", "Robles Mera"),
    ("Ernesto Gabriel", "Zamora Almeida"),
    ("Katherine Julissa", "Solis Garces"),
    ("Wilson Javier", "Tigua Vera"),
    ("Melanie Stefania", "Lema Quishpe"),
    ("Hugo Marcelo", "Riera Bravo"),
    ("Yadira Isabel", "Vera Jaramillo"),
    ("Joel Matias", "Valverde Pino"),
    ("Silvia Janeth", "Cantos Mendoza"),
    ("Bryan Alejandro", "Paz Cevallos"),
    ("Ariana Lisbeth", "Mora Franco"),
    ("Edwin Rolando", "Cabrera Solorzano"),
    ("Nathaly Valeria", "Paredes Quimis"),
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
        "requerimientos": {"creados": 0, "actualizados": 0, "existentes": 0, "desactivados": 0},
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


def _slug(value):
    text = _normalized_name(value)
    return ".".join(part for part in text.replace("-", " ").split() if part)


def _same_values(item, values):
    return all(getattr(item, key) == value for key, value in values.items())


def _bump(stats, section, action):
    stats[section][action] += 1


def require_seed_credentials(env=None):
    """Obtiene credenciales requeridas del seed antes de modificar datos."""

    env = os.environ if env is None else env
    missing = [
        name
        for name in (ADMIN_PASSWORD_ENV, EMPLOYEE_PASSWORD_ENV)
        if not env.get(name)
    ]
    if missing:
        raise RuntimeError(
            "Falta variable de entorno requerida: " + ", ".join(sorted(missing))
        )
    return {
        "admin_password": env[ADMIN_PASSWORD_ENV],
        "employee_password": env[EMPLOYEE_PASSWORD_ENV],
    }


def _cedula_checksum(first_nine_digits):
    coefficients = (2, 1, 2, 1, 2, 1, 2, 1, 2)
    total = 0
    for digit, coefficient in zip(first_nine_digits, coefficients):
        value = int(digit) * coefficient
        total += value - 9 if value > 9 else value
    return (10 - (total % 10)) % 10


def _fake_ec_cedula(index):
    provinces = (17, 9, 13, 1, 2, 6, 7, 8, 10, 11, 12, 18, 23, 24)
    province = provinces[(index - 1) % len(provinces)]
    first_nine = f"{province:02d}{index % 6}{120000 + index:06d}"
    return f"{first_nine}{_cedula_checksum(first_nine)}"


def _fake_phone(index):
    number = (81234567 + index * 35791) % 100000000
    return f"09{number:08d}"


def build_academic_employees():
    """Genera empleados sintéticos balanceados por área y cargo."""

    total_needed = sum(sum(cargos.values()) for cargos in STAFFING_PLAN.values())
    if len(NAME_POOL) < total_needed:
        raise RuntimeError("NAME_POOL no tiene suficientes empleados ficticios.")

    employees = []
    used_usernames = set()
    index = 0
    for area_name, cargos in STAFFING_PLAN.items():
        for cargo_name, amount in cargos.items():
            for _ in range(amount):
                index += 1
                names, last_names = NAME_POOL[index - 1]
                first_name = names.split()[0]
                first_last_name = last_names.split()[0]
                username = _slug(f"{first_name}.{first_last_name}")[:50]
                if username in used_usernames:
                    username = _slug(f"{first_name}.{first_last_name}.{index}")[:50]
                used_usernames.add(username)
                employees.append(
                    (
                        username,
                        f"{username}@optishift.local",
                        names,
                        last_names,
                        _fake_ec_cedula(index),
                        _fake_phone(index),
                        cargo_name,
                        area_name,
                        ACADEMIC_CONTRACTED_HOURS,
                    )
                )
    return employees


EMPLOYEES = build_academic_employees()


def expected_weekly_requirements():
    """Calcula horas requeridas por semana desde el plan de dotación."""

    total = 0
    for shifts in REQUIREMENT_TEMPLATE.values():
        for cargos in shifts.values():
            total += len(cargos)
    return total


def _merge_requirement_for_area(requirement, target_area_id):
    duplicate = RequerimientoTurno.query.filter_by(
        fecha=requirement.fecha,
        id_turno=requirement.id_turno,
        id_cargo=requirement.id_cargo,
        id_area=target_area_id,
        tipo_requerimiento=requirement.tipo_requerimiento,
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
        tipo_requerimiento=requirement.tipo_requerimiento,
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
    """Crea o actualiza un rol conservando identificadores existentes."""

    role = Rol.query.filter_by(nombre=name).first()
    now = utc_now()
    if role is None:
        role = Rol(
            nombre=name,
            descripcion=description,
            activo=True,
            fecha_creacion=now,
            fecha_actualizacion=now,
        )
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
    """Crea o actualiza catálogos nombrados como áreas y cargos."""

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
    """Crea o actualiza un turno calculando duración y cruce de medianoche."""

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


def upsert_employee(data, roles, cargos, areas, actor_id, stats, employee_password):
    """Crea o actualiza usuario y ficha laboral de empleado académico."""

    (
        username,
        email,
        names,
        last_names,
        cedula,
        phone,
        cargo_name,
        area_name,
        contracted_hours,
    ) = data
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
        user.set_password(employee_password)
        db.session.add(user)
        db.session.flush()
        _bump(stats, "usuarios_empleado", "creados")
    else:
        values = {
            "nombre_usuario": username,
            "correo": email,
            "id_rol": roles["Empleado"].id_rol,
            "activo": True,
        }
        action = "existentes" if _same_values(user, values) else "actualizados"
        for key, value in values.items():
            setattr(user, key, value)
        if not user.password_hash:
            user.set_password(employee_password)
            action = "actualizados"
        if action != "existentes":
            user.fecha_actualizacion = now
        _bump(stats, "usuarios_empleado", action)

    employee = Empleado.query.filter_by(cedula=cedula).first()
    if employee is None and user.id_usuario is not None:
        employee = Empleado.query.filter_by(id_usuario=user.id_usuario).first()
    values = {
        "id_usuario": user.id_usuario,
        "id_cargo": cargos[cargo_name].id_cargo,
        "id_area": areas[area_name].id_area,
        "nombres": names,
        "apellidos": last_names,
        "telefono": phone,
        "horas_contratadas": Decimal(contracted_hours).quantize(Decimal("0.01")),
        "horas_maximas_semana": Decimal(contracted_hours).quantize(Decimal("0.01")),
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


def get_or_create_requirement(turno, cargo, area, amount, actor_id, stats):
    req = RequerimientoTurno.query.filter_by(
        fecha=None,
        id_turno=turno.id_turno,
        id_cargo=cargo.id_cargo,
        id_area=area.id_area,
        tipo_requerimiento="GLOBAL",
        activo=True,
    ).first()
    if req is None:
        req = RequerimientoTurno(
            fecha=None,
            id_turno=turno.id_turno,
            id_cargo=cargo.id_cargo,
            id_area=area.id_area,
            cantidad_requerida=amount,
            tipo_requerimiento="GLOBAL",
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
    """Crea requerimientos globales y fechados del escenario académico."""

    expected_keys = set()
    expected_week_dates = {
        fecha_inicio + timedelta(days=offset)
        for offset in range(7)
    }
    for area_name, shifts in REQUIREMENT_TEMPLATE.items():
        for turno_name, cargo_amounts in shifts.items():
            for cargo_name, amount in cargo_amounts.items():
                expected_keys.add(
                    (
                        areas[area_name].id_area,
                        turnos[turno_name].id_turno,
                        cargos[cargo_name].id_cargo,
                    )
                )
                get_or_create_requirement(
                    turnos[turno_name],
                    cargos[cargo_name],
                    areas[area_name],
                    amount,
                    actor_id,
                    stats,
                )
    seeded_area_ids = [area.id_area for area in areas.values()]
    seeded_turno_ids = [turno.id_turno for turno in turnos.values()]
    seeded_cargo_ids = [cargo.id_cargo for cargo in cargos.values()]
    stale_requirements = RequerimientoTurno.query.filter(
        RequerimientoTurno.activo.is_(True),
        RequerimientoTurno.tipo_requerimiento == "GLOBAL",
        RequerimientoTurno.id_area.in_(seeded_area_ids),
        RequerimientoTurno.id_turno.in_(seeded_turno_ids),
        RequerimientoTurno.id_cargo.in_(seeded_cargo_ids),
    ).all()
    for requirement in stale_requirements:
        key = (
            requirement.id_area,
            requirement.id_turno,
            requirement.id_cargo,
        )
        if key in expected_keys:
            continue
        requirement.activo = False
        requirement.actualizado_por = actor_id
        requirement.fecha_actualizacion = utc_now()
        _bump(stats, "requerimientos", "desactivados")

    stale_requirements = RequerimientoTurno.query.filter(
        RequerimientoTurno.activo.is_(True),
        RequerimientoTurno.tipo_requerimiento == "FECHA",
        RequerimientoTurno.fecha.in_(expected_week_dates),
        RequerimientoTurno.id_area.in_(seeded_area_ids),
        RequerimientoTurno.id_turno.in_(seeded_turno_ids),
        RequerimientoTurno.id_cargo.in_(seeded_cargo_ids),
    ).all()
    for requirement in stale_requirements:
        key = (
            requirement.id_area,
            requirement.id_turno,
            requirement.id_cargo,
        )
        if key not in expected_keys:
            continue
        requirement.activo = False
        requirement.actualizado_por = actor_id
        requirement.fecha_actualizacion = utc_now()
        _bump(stats, "requerimientos", "desactivados")


def seed_preferences_and_exceptions(employees, turnos, actor_id, stats, fecha_inicio):
    """Carga preferencias y permisos que prueban restricciones de IA."""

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
        ("esteban.reyes", "Capacitacion academica", fecha_inicio + timedelta(days=2), fecha_inicio + timedelta(days=3), "APROBADO"),
        ("valeria.molina", "Permiso familiar", fecha_inicio + timedelta(days=5), fecha_inicio + timedelta(days=5), "APROBADO"),
        ("paola.macias", "Control medico", fecha_inicio + timedelta(days=4), fecha_inicio + timedelta(days=4), "PENDIENTE"),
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
            "motivo": "Registro académico ficticio para validar restricciones",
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


def calcular_cobertura_seed(fecha_inicio, dias=7):
    """Calcula capacidad disponible frente a demanda requerida del seed."""

    fecha_fin = fecha_inicio + timedelta(days=dias - 1)
    rows = defaultdict(
        lambda: {
            "area": None,
            "cargo": None,
            "empleados": 0,
            "horas_disponibles": 0.0,
            "horas_requeridas": 0.0,
            "cupos_requeridos": 0,
        }
    )

    empleados = Empleado.query.filter(Empleado.activo.is_(True)).all()
    for employee in empleados:
        area_name = employee.area.nombre if employee.area else "Sin area"
        cargo_name = employee.cargo.nombre if employee.cargo else "Sin cargo"
        key = (area_name, cargo_name)
        rows[key]["area"] = area_name
        rows[key]["cargo"] = cargo_name
        rows[key]["empleados"] += 1
        rows[key]["horas_disponibles"] += float(employee.horas_contratadas or 0)

    global_requirements = RequerimientoTurno.query.filter(
        RequerimientoTurno.activo.is_(True),
        RequerimientoTurno.tipo_requerimiento == "GLOBAL",
    ).all()
    dated_requirements = RequerimientoTurno.query.filter(
        RequerimientoTurno.activo.is_(True),
        RequerimientoTurno.tipo_requerimiento == "FECHA",
        RequerimientoTurno.fecha >= fecha_inicio,
        RequerimientoTurno.fecha <= fecha_fin,
    ).all()
    expanded_requirements = []
    global_keys_by_date = set()
    for requirement in global_requirements:
        for offset in range(dias):
            fecha = fecha_inicio + timedelta(days=offset)
            if requirement.dia_semana and requirement.dia_semana != fecha.isoweekday():
                continue
            global_keys_by_date.add(
                (
                    fecha,
                    requirement.id_area,
                    requirement.id_turno,
                    requirement.id_cargo,
                )
            )
            expanded_requirements.append(requirement)
    expanded_requirements.extend(
        requirement
        for requirement in dated_requirements
        if (
            requirement.fecha,
            requirement.id_area,
            requirement.id_turno,
            requirement.id_cargo,
        )
        not in global_keys_by_date
    )
    for requirement in expanded_requirements:
        area_name = requirement.area.nombre if requirement.area else "Sin area"
        cargo_name = requirement.cargo.nombre if requirement.cargo else "Sin cargo"
        key = (area_name, cargo_name)
        turno_hours = float(requirement.turno.duracion_horas or 0)
        rows[key]["area"] = area_name
        rows[key]["cargo"] = cargo_name
        rows[key]["horas_requeridas"] += requirement.cantidad_requerida * turno_hours
        rows[key]["cupos_requeridos"] += requirement.cantidad_requerida

    result = []
    for data in rows.values():
        deficit = data["horas_requeridas"] - data["horas_disponibles"]
        data["deficit_horas"] = round(max(0.0, deficit), 2)
        data["superavit_horas"] = round(max(0.0, -deficit), 2)
        data["horas_disponibles"] = round(data["horas_disponibles"], 2)
        data["horas_requeridas"] = round(data["horas_requeridas"], 2)
        result.append(data)
    return sorted(result, key=lambda item: (item["area"] or "", item["cargo"] or ""))


def clasificar_cobertura(rows):
    demanded = [row for row in rows if row["horas_requeridas"] > 0]
    if not demanded:
        return "INSUFICIENTE"
    if all(row["horas_disponibles"] >= row["horas_requeridas"] for row in demanded):
        return "APTO PARA GENERACIÓN"
    if all(row["horas_disponibles"] >= row["horas_requeridas"] * 0.95 for row in demanded):
        return "RIESGO DE COBERTURA PARCIAL"
    return "INSUFICIENTE"


def print_capacity_warnings(rows):
    for row in rows:
        if row["horas_requeridas"] > row["horas_disponibles"]:
            print(
                "Advertencia: "
                f"{row['area']} / {row['cargo']} requiere "
                f"{row['horas_requeridas']:.0f} horas semanales y sólo existen "
                f"{row['horas_disponibles']:.0f} horas disponibles."
            )


def print_summary(stats, fecha_inicio, capacity_rows):
    """Imprime un resumen humano del resultado del seed."""

    fecha_fin = fecha_inicio + timedelta(days=6)
    role_empleado = Rol.query.filter_by(nombre="Empleado").first()
    empleados_activos = Empleado.query.filter(Empleado.activo.is_(True)).count()
    usuarios_empleados = (
        Usuario.query.filter(
            Usuario.id_rol == role_empleado.id_rol,
            Usuario.activo.is_(True),
        ).count()
        if role_empleado
        else 0
    )
    requerimientos_semana = RequerimientoTurno.query.filter(
        RequerimientoTurno.activo.is_(True),
        RequerimientoTurno.tipo_requerimiento == "GLOBAL",
    ).count()
    req_touched = (
        stats["requerimientos"]["creados"]
        + stats["requerimientos"]["actualizados"]
        + stats["requerimientos"]["existentes"]
    )

    print("Seed académico completado.")
    print("")
    print(f"Áreas: {Area.query.filter(Area.activo.is_(True)).count()}")
    print(f"Cargos: {Cargo.query.filter(Cargo.activo.is_(True)).count()}")
    print(f"Turnos: {Turno.query.filter(Turno.activo.is_(True)).count()}")
    print(f"Empleados activos: {empleados_activos}")
    print(f"Usuarios empleados: {usuarios_empleados}")
    print(f"Requerimientos creados/actualizados: {req_touched}")
    print(f"Plantillas globales activas: {requerimientos_semana}")
    print(f"Semana base: {fecha_inicio.isoformat()}")
    print("")
    print("Capacidad vs demanda:")
    for row in capacity_rows:
        if row["horas_requeridas"] <= 0:
            continue
        print(
            f"{row['area']} / {row['cargo']}: "
            f"{row['horas_disponibles']:.0f}h disponibles / "
            f"{row['horas_requeridas']:.0f}h requeridas"
        )
    print("")
    print(f"Diagnóstico: {clasificar_cobertura(capacity_rows)}")
    print(
        "Las credenciales de acceso deben configurarse localmente mediante variables de entorno seguras."
    )


def seed_initial_data(fecha_inicio=ACADEMIC_WEEK_START):
    """Ejecuta la siembra completa dentro de una transacción controlada."""

    credentials = require_seed_credentials()
    create_admin(password=credentials["admin_password"])
    _, admin_email = resolve_admin_credentials()
    stats = new_stats()
    roles = {
        name: upsert_role(name, description, stats)
        for name, description in ROLES.items()
    }
    admin = Usuario.query.filter_by(correo=admin_email).one()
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
        item[0]: upsert_employee(
            item,
            roles,
            cargos,
            areas,
            admin.id_usuario,
            stats,
            credentials["employee_password"],
        )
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
    db.session.flush()
    capacity_rows = calcular_cobertura_seed(fecha_inicio)
    print_capacity_warnings(capacity_rows)
    db.session.commit()
    print_summary(stats, fecha_inicio, capacity_rows)


def parse_fecha_inicio(value):
    """Convierte la fecha de inicio recibida por CLI."""

    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError) as exc:
        raise argparse.ArgumentTypeError(
            "La fecha base debe usar formato YYYY-MM-DD"
        ) from exc


def parse_args():
    """Define argumentos del comando de seed académico."""

    parser = argparse.ArgumentParser(
        description="Carga datos académicos ficticios para OptiShift AI."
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
    from app import create_app

    app = create_app()
    with app.app_context():
        try:
            seed_initial_data(args.fecha_inicio)
        except Exception:
            db.session.rollback()
            raise
