"""Utilidades de seguridad para contraseñas.

Este módulo pertenece a utilidades transversales. Encapsula hashing y
verificación para que los modelos no dependan de detalles de Werkzeug.
"""

from flask import current_app, has_app_context
from werkzeug.security import generate_password_hash, check_password_hash


TEST_HASH_METHOD = "pbkdf2:sha256:1000"
DEFAULT_HASH_METHOD = "pbkdf2:sha256"


def hash_password(password: str) -> str:
    """Genera hash seguro, usando una variante rápida solo en pruebas."""

    method = DEFAULT_HASH_METHOD
    if has_app_context() and current_app.config.get("TESTING"):
        method = TEST_HASH_METHOD
    return generate_password_hash(password, method=method)


def verify_password(password_hash: str, password: str) -> bool:
    """Verifica credenciales y falla de forma cerrada ante hashes inválidos."""

    try:
        return check_password_hash(password_hash or "", password or "")
    except (TypeError, ValueError):
        return False
