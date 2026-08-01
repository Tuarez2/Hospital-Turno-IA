"""Crea o actualiza el administrador inicial local.

Este script pertenece a herramientas operativas. Las credenciales están pensadas
solo para desarrollo local y demostraciones académicas.
"""

import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app import create_app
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


def ensure_base_roles():
    """Asegura que existan los roles mínimos requeridos por la aplicación."""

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
    """Crea o actualiza la cuenta administradora semilla."""

    username = DEFAULT_ADMIN_USERNAME
    email = DEFAULT_ADMIN_EMAIL
    password = DEFAULT_ADMIN_PASSWORD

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
    app = create_app()
    with app.app_context():
        try:
            create_admin()
        except Exception:
            db.session.rollback()
            raise
