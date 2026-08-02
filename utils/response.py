"""Utilidades de respuesta JSON.

Este módulo pertenece a utilidades transversales. Define el formato uniforme de
éxito y error que consumen frontend, pruebas y controladores.
"""

from typing import Optional, Dict, Any


def success_response(message: str, data: Optional[Dict[str, Any]] = None, status_code: int = 200) -> tuple:
    """Construye una respuesta JSON exitosa con status HTTP explícito."""

    return {
        "success": True,
        "message": message,
        "data": data
    }, status_code


def error_response(
    message: str,
    error_code: str = "ERROR",
    status_code: int = 400,
    data: Optional[Dict[str, Any]] = None,
) -> tuple:
    """Construye una respuesta JSON de error con código de negocio."""

    return {
        "success": False,
        "message": message,
        "error_code": error_code,
        "data": data
    }, status_code
