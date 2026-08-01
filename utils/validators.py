"""Validadores reutilizables de datos de usuario.

Este módulo pertenece a utilidades transversales. Centraliza reglas de formato
para nombre de usuario, correo y contraseña usadas por autenticación y empleados.
"""

import re
from typing import Tuple


def validate_username(username: str) -> Tuple[bool, str]:
    """Valida longitud y caracteres permitidos para nombres de usuario."""

    if not username or len(username) < 3:
        return False, "El nombre de usuario debe tener al menos 3 caracteres"
    if len(username) > 50:
        return False, "El nombre de usuario no puede exceder 50 caracteres"
    if not re.match(r"^[a-zA-Z0-9_.-]+$", username):
        return False, "El nombre de usuario solo puede contener letras, números, puntos, guiones y guiones bajos"
    return True, ""


def validate_email(email: str) -> Tuple[bool, str]:
    """Valida formato y tamaño del correo electrónico."""

    if not email or len(email) < 5:
        return False, "El correo electrónico no es válido"
    if len(email) > 100:
        return False, "El correo electrónico no puede exceder 100 caracteres"
    pattern = r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$"
    if not re.match(pattern, email):
        return False, "El correo electrónico no es válido"
    return True, ""


def validate_password(password: str) -> Tuple[bool, str]:
    """Valida la política mínima de contraseña del sistema."""

    if not password or len(password) < 8:
        return False, "La contraseña debe tener al menos 8 caracteres"
    if len(password) > 255:
        return False, "La contraseña no puede exceder 255 caracteres"
    if not re.search(r"[a-z]", password):
        return False, "La contraseña debe contener al menos una letra minúscula"
    if not re.search(r"[A-Z]", password):
        return False, "La contraseña debe contener al menos una letra mayúscula"
    if not re.search(r"\d", password):
        return False, "La contraseña debe contener al menos un número"
    return True, ""
