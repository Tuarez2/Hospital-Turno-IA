"""Load realistic academic initial data for local development."""

import sys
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
from models.preferencia_turno import PreferenciaTurno
from models.requerimiento_turno import RequerimientoTurno
from models.rol import Rol
from models.solicitud_permiso import SolicitudPermiso
from models.turno import Turno
from models.usuario import Usuario
from scripts.create_admin import create_admin
from utils.datetime_utils import utc_now


ACADEMIC_WEEK_START = date(2026, 7, 7)
EMPLOYEE_PASSWORD = "Empleado123!"

ROLES = {
    "Administrador": "Acceso administrativo al sistema",
    "Planificador": "Gestiona datos y genera horarios",
    "Empleado": "Consulta su informacion de planificacion",
}

AREAS = {
    "Emergencia": "Atencion inmediata y estabilizacion de pacientes.",
    "UCI": "Unidad de cuidados intensivos para pacientes criticos.",
    "Hospitalizacion": "Seguimiento clinico de pacientes internados.",
    "Pediatria": "Atencion clinica de pacientes pediatricos.",
    "Cirugia": "Soporte asistencial para procesos quirurgicos.",
    "Laboratorio": "Procesamiento y soporte diagnostico hospitalario.",
}

CARGOS = {
    "Medico General": "Atencion medica general por turno.",
    "Medico Intensivista": "Atencion especializada en cuidados criticos.",
    "Enfermero/a": "Cuidado directo y seguimiento de pacientes.",
    "Auxiliar de Enfermeria": "Apoyo asistencial al equipo de enfermeria.",
    "Tecnico de Laboratorio": "Procesamiento de muestras y apoyo diagnostico.",
    "Camillero": "Traslado interno seguro de pacientes.",
}

TURNOS = {
    "Mañana": (time(7, 0), time(15, 0)),
    "Tarde": (time(15, 0), time(23, 0)),
    "Noche": (time(23, 0), time(7, 0)),
}

EMPLOYEES = [
    ("ana.zambrano", "ana.zambrano@optishift.local", "Ana Belen", "Zambrano Vera", "1714382956", "0984627351", "Enfermero/a", "Emergencia"),
    ("luis.cedeno", "luis.cedeno@optishift.local", "Luis Fernando", "Cedeno Moreira", "0927461853", "0995832146", "Medico General", "Emergencia"),
    ("maria.intriago", "maria.intriago@optishift.local", "Maria Jose", "Intriago Santos", "1306829471", "0987153624", "Auxiliar de Enfermeria", "Hospitalizacion"),
    ("carlos.mendoza", "carlos.mendoza@optishift.local", "Carlos Andres", "Mendoza Ruiz", "0915738624", "0992468135", "Medico Intensivista", "UCI"),
    ("valeria.molina", "valeria.molina@optishift.local", "Valeria Estefania", "Molina Castro", "1723958610", "0986392751", "Enfermero/a", "UCI"),
    ("jorge.paredes", "jorge.paredes@optishift.local", "Jorge Luis", "Paredes Velez", "1319246875", "0993275846", "Camillero", "Cirugia"),
    ("daniela.vera", "daniela.vera@optishift.local", "Daniela Carolina", "Vera Solorzano", "0926381745", "0985247193", "Enfermero/a", "Pediatria"),
    ("kevin.quiroz", "kevin.quiroz@optishift.local", "Kevin Alexander", "Quiroz Macias", "1718624509", "0996814275", "Tecnico de Laboratorio", "Laboratorio"),
    ("andrea.delgado", "andrea.delgado@optishift.local", "Andrea Monserrate", "Delgado Choez", "1307592468", "0983746251", "Auxiliar de Enfermeria", "Pediatria"),
    ("miguel.alcivar", "miguel.alcivar@optishift.local", "Miguel Angel", "Alcivar Zamora", "0918462735", "0997183642", "Medico General", "Hospitalizacion"),
    ("paola.macias", "paola.macias@optishift.local", "Paola Alejandra", "Macias Loor", "1726849130", "0982317645", "Enfermero/a", "Hospitalizacion"),
    ("ricardo.vera", "ricardo.vera@optishift.local", "Ricardo Javier", "Vera Andrade", "1304869275", "0994627183", "Medico General", "Pediatria"),
    ("sofia.castro", "sofia.castro@optishift.local", "Sofia Gabriela", "Castro Ponce", "0927153846", "0986972415", "Auxiliar de Enfermeria", "Emergencia"),
    ("esteban.reyes", "esteban.reyes@optishift.local", "Esteban Daniel", "Reyes Palacios", "1715938462", "0998542631", "Medico Intensivista", "UCI"),
    ("camila.lopez", "camila.lopez@optishift.local", "Camila Fernanda", "Lopez Cevallos", "1309275846", "0985167429", "Tecnico de Laboratorio", "Laboratorio"),
    ("gabriel.santos", "gabriel.santos@optishift.local", "Gabriel Eduardo", "Santos Zamora", "0924817365", "0996251748", "Camillero", "Emergencia"),
    ("natalia.mora", "natalia.mora@optishift.local", "Natalia Isabel", "Mora Cedeño", "1712468395", "0987426135", "Enfermero/a", "Cirugia"),
    ("oscar.bravo", "oscar.bravo@optishift.local", "Oscar Alejandro", "Bravo Mieles", "1306952847", "0993718526", "Medico General", "Cirugia"),
    ("karla.romero", "karla.romero@optishift.local", "Karla Michelle", "Romero Zambrano", "0928374615", "0982637194", "Auxiliar de Enfermeria", "Hospitalizacion"),
    ("diego.mendoza", "diego.mendoza@optishift.local", "Diego Armando", "Mendoza Paredes", "1717846293", "0995362817", "Enfermero/a", "Emergencia"),
]


def duration_hours(start, end):
    start_minutes = start.hour * 60 + start.minute
    end_minutes = end.hour * 60 + end.minute
    if end_minutes <= start_minutes:
        end_minutes += 24 * 60
    return Decimal(end_minutes - start_minutes) / Decimal(60)


def upsert_role(name, description):
    role = Rol.query.filter_by(nombre=name).first()
    now = utc_now()
    if role is None:
        role = Rol(nombre=name, descripcion=description, activo=True, fecha_creacion=now, fecha_actualizacion=now)
        db.session.add(role)
        db.session.flush()
    else:
        role.descripcion = description
        role.activo = True
        role.fecha_actualizacion = now
    return role


def upsert_named(model, name, description, actor_id=None):
    item = model.query.filter_by(nombre=name).first()
    now = utc_now()
    if item is None:
        item = model(nombre=name, descripcion=description, activo=True)
        if hasattr(item, "creado_por"):
            item.creado_por = actor_id
        if hasattr(item, "actualizado_por"):
            item.actualizado_por = actor_id
        db.session.add(item)
        db.session.flush()
    else:
        item.descripcion = description
        item.activo = True
        if hasattr(item, "actualizado_por"):
            item.actualizado_por = actor_id
        item.fecha_actualizacion = now
    return item


def upsert_turno(name, start, end, actor_id=None):
    turno = Turno.query.filter_by(nombre=name).first()
    now = utc_now()
    values = {
        "hora_inicio": start,
        "hora_fin": end,
        "duracion_horas": duration_hours(start, end).quantize(Decimal("0.01")),
        "cruza_medianoche": end <= start,
        "activo": True,
        "actualizado_por": actor_id,
        "fecha_actualizacion": now,
    }
    if turno is None:
        turno = Turno(nombre=name, creado_por=actor_id, fecha_creacion=now, **values)
        db.session.add(turno)
        db.session.flush()
    else:
        for key, value in values.items():
            setattr(turno, key, value)
    return turno


def upsert_employee(data, roles, cargos, areas, actor_id):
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
    else:
        user.nombre_usuario = username
        user.correo = email
        user.id_rol = roles["Empleado"].id_rol
        user.activo = True
        user.fecha_actualizacion = now
        user.set_password(EMPLOYEE_PASSWORD)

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
        "fecha_actualizacion": now,
    }
    if employee is None:
        employee = Empleado(cedula=cedula, creado_por=actor_id, fecha_creacion=now, **values)
        db.session.add(employee)
        db.session.flush()
    else:
        for key, value in values.items():
            setattr(employee, key, value)
    return employee


def get_or_create_requirement(fecha, turno, cargo, area, amount, actor_id):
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
    else:
        req.cantidad_requerida = amount
        req.actualizado_por = actor_id
    return req


def seed_requirements(cargos, areas, turnos, actor_id):
    plan = {
        "Emergencia": ["Medico General", "Enfermero/a", "Auxiliar de Enfermeria"],
        "UCI": ["Medico Intensivista", "Enfermero/a"],
        "Hospitalizacion": ["Medico General", "Enfermero/a", "Auxiliar de Enfermeria"],
        "Pediatria": ["Medico General", "Enfermero/a"],
        "Cirugia": ["Medico General", "Enfermero/a", "Camillero"],
        "Laboratorio": ["Tecnico de Laboratorio"],
    }
    for offset in range(7):
        fecha = ACADEMIC_WEEK_START + timedelta(days=offset)
        for area_name, cargo_names in plan.items():
            for turno in turnos.values():
                for cargo_name in cargo_names:
                    amount = 2 if cargo_name == "Enfermero/a" and turno.nombre != "Noche" else 1
                    get_or_create_requirement(fecha, turno, cargos[cargo_name], areas[area_name], amount, actor_id)


def seed_preferences_and_exceptions(employees, turnos, actor_id):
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
        else:
            pref.tipo_preferencia = preference_type
            pref.peso = weight
            pref.actualizado_por = actor_id

    availability_rows = [
        ("maria.intriago", ACADEMIC_WEEK_START + timedelta(days=1), "Noche", False, "Restriccion academica registrada"),
        ("gabriel.santos", ACADEMIC_WEEK_START + timedelta(days=2), "Tarde", False, "Capacitacion interna"),
        ("kevin.quiroz", ACADEMIC_WEEK_START + timedelta(days=3), "Mañana", True, "Disponibilidad confirmada"),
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
        else:
            for key, value in values.items():
                setattr(availability, key, value)

    permission_rows = [
        ("ana.zambrano", "Permiso medico", ACADEMIC_WEEK_START + timedelta(days=4), ACADEMIC_WEEK_START + timedelta(days=4), "PENDIENTE"),
        ("esteban.reyes", "Capacitacion", ACADEMIC_WEEK_START + timedelta(days=2), ACADEMIC_WEEK_START + timedelta(days=3), "APROBADO"),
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
        values = {
            "motivo": "Registro academico de prueba local",
            "estado": status,
            "fecha_solicitud": now,
            "fecha_respuesta": now if status == "APROBADO" else None,
            "aprobado_por": actor_id if status == "APROBADO" else None,
            "observaciones": "Aprobado para validar restricciones de IA" if status == "APROBADO" else None,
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
                    **values,
                )
            )
        else:
            for key, value in values.items():
                setattr(permit, key, value)


def seed_initial_data():
    create_admin()
    roles = {name: upsert_role(name, description) for name, description in ROLES.items()}
    admin = Usuario.query.filter_by(correo="admin@optishift.local").one()
    areas = {name: upsert_named(Area, name, description, admin.id_usuario) for name, description in AREAS.items()}
    cargos = {name: upsert_named(Cargo, name, description, admin.id_usuario) for name, description in CARGOS.items()}
    turnos = {name: upsert_turno(name, start, end, admin.id_usuario) for name, (start, end) in TURNOS.items()}
    employees = {
        item[0]: upsert_employee(item, roles, cargos, areas, admin.id_usuario)
        for item in EMPLOYEES
    }
    seed_requirements(cargos, areas, turnos, admin.id_usuario)
    seed_preferences_and_exceptions(employees, turnos, admin.id_usuario)
    db.session.commit()
    print("Datos iniciales academicos cargados correctamente.")
    print(f"Empleados activos creados/actualizados: {len(employees)}")
    print("Administrador disponible: admin@optishift.local / Admin123!")


if __name__ == "__main__":
    with app.app_context():
        try:
            seed_initial_data()
        except Exception:
            db.session.rollback()
            raise
