"""Create or update the local initial administrator.

Defaults are intended for academic/local development only and can be
overridden with OPTISHIFT_ADMIN_* environment variables.
"""

import os
import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app import app
from database.connection import db
from models.rol import Rol
from models.usuario import Usuario
from utils.datetime_utils import utc_now
from utils.validators import validate_email, validate_password, validate_username


DEFAULT_ADMIN_USERNAME = "admin"
DEFAULT_ADMIN_EMAIL = "admin@optishift.local"
DEFAULT_ADMIN_PASSWORD = "Admin123!"

BASE_ROLES = {
    "Administrador": "Acceso administrativo al sistema",
    "Planificador": "Gestiona datos y genera horarios",
    "Empleado": "Consulta su informacion de planificacion",
}


def config_value(name, default):
    return (os.environ.get(name) or default).strip()


def ensure_base_roles():
    roles = {}
    now = utc_now()
    for name, description in BASE_ROLES.items():
        role = Rol.query.filter_by(nombre=name).first()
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
        else:
            role.descripcion = role.descripcion or description
            role.activo = True
            role.fecha_actualizacion = now
        roles[name] = role
    return roles


def create_admin():
    username = config_value("OPTISHIFT_ADMIN_USERNAME", DEFAULT_ADMIN_USERNAME)
    email = config_value("OPTISHIFT_ADMIN_EMAIL", DEFAULT_ADMIN_EMAIL).lower()
    password = config_value("OPTISHIFT_ADMIN_PASSWORD", DEFAULT_ADMIN_PASSWORD)

    valid, message = validate_username(username)
    if not valid:
        raise RuntimeError(message)
    valid, message = validate_email(email)
    if not valid:
        raise RuntimeError(message)
    valid, message = validate_password(password)
    if not valid:
        raise RuntimeError(message)

    roles = ensure_base_roles()
    role = roles["Administrador"]

    user = Usuario.query.filter_by(correo=email).first()
    if user is None:
        user = Usuario.query.filter_by(nombre_usuario=username).first()
    now = utc_now()
    if user is None:
        user = Usuario(
            nombre_usuario=username,
            correo=email,
            id_rol=role.id_rol,
            activo=True,
            fecha_creacion=now,
            fecha_actualizacion=now,
        )
        db.session.add(user)
        action = "creado"
    else:
        user.nombre_usuario = username
        user.correo = email
        user.id_rol = role.id_rol
        user.activo = True
        user.fecha_actualizacion = now
        action = "actualizado"

    user.set_password(password)
    db.session.commit()
    print(f"Administrador {action}: {email}")
    print("Rol asignado: Administrador")
    print("Contraseña actualizada correctamente.")


if __name__ == "__main__":
    with app.app_context():
        try:
            create_admin()
        except Exception:
            db.session.rollback()
            raise
