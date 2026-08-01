"""Crea o actualiza el administrador inicial local.

Este script pertenece a herramientas operativas. Las credenciales están pensadas
solo para desarrollo local y demostraciones académicas.
"""

import getpass
import os
import sys
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from database.connection import db
from models.rol import Rol
from models.usuario import Usuario
from utils.datetime_utils import utc_now
from utils.validators import validate_email, validate_password, validate_username


DEFAULT_ADMIN_USERNAME = "admin"
DEFAULT_ADMIN_EMAIL = "admin@optishift.local"
ADMIN_PASSWORD_ENV = "OPTISHIFT_ADMIN_PASSWORD"
ADMIN_USERNAME_ENV = "OPTISHIFT_ADMIN_USERNAME"
ADMIN_EMAIL_ENV = "OPTISHIFT_ADMIN_EMAIL"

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


def resolve_admin_credentials(env=None):
    """Resuelve identidad no secreta del administrador inicial."""

    env = os.environ if env is None else env
    username = (env.get(ADMIN_USERNAME_ENV) or DEFAULT_ADMIN_USERNAME).strip()
    email = (env.get(ADMIN_EMAIL_ENV) or DEFAULT_ADMIN_EMAIL).strip().lower()
    return username, email


def resolve_admin_password(password=None, env=None, stdin=None, getpass_fn=None):
    """Obtiene la contraseña del administrador sin exponerla en argumentos visibles."""

    if password is not None:
        return password
    env = os.environ if env is None else env
    env_password = env.get(ADMIN_PASSWORD_ENV)
    if env_password:
        return env_password
    stdin = stdin or sys.stdin
    if stdin is None or not stdin.isatty():
        raise RuntimeError(
            "Falta variable de entorno requerida: " + ADMIN_PASSWORD_ENV
        )
    getpass_fn = getpass_fn or getpass.getpass
    password = getpass_fn("Contraseña del administrador: ")
    confirm_password = getpass_fn("Confirmar contraseña: ")
    if password != confirm_password:
        raise RuntimeError("La confirmación de la contraseña no coincide")
    return password


def create_admin(password=None, env=None, stdin=None, getpass_fn=None):
    """Crea o actualiza la cuenta administradora semilla."""

    username, email = resolve_admin_credentials(env)
    password = resolve_admin_password(password, env, stdin, getpass_fn)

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
    print("Credenciales actualizadas correctamente.")


if __name__ == "__main__":
    from app import create_app

    app = create_app()
    with app.app_context():
        try:
            create_admin()
        except Exception:
            db.session.rollback()
            raise
