"""Utilidades de lectura de requests HTTP.

Este módulo pertenece a utilidades transversales. Evita duplicar validaciones de
Content-Type y parsing JSON en cada blueprint.
"""

from flask import request

from utils.response import error_response


def is_api_request() -> bool:
    """Indica si la solicitud pertenece al espacio de API JSON."""

    return request.path.startswith("/api/")


def parse_json_body():
    """Retorna (data, error_response); el error es None si el JSON es válido."""

    if not request.is_json:
        return None, error_response(
            "Se requiere Content-Type application/json",
            "UNSUPPORTED_MEDIA_TYPE",
            415,
        )

    data = request.get_json(silent=True)
    if not data:
        return None, error_response(
            "El cuerpo de la solicitud no puede estar vacío",
            "BAD_REQUEST",
            400,
        )

    return data, None
