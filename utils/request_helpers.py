from flask import request

from utils.response import error_response


def is_api_request() -> bool:
    return request.path.startswith("/api/")


def parse_json_body():
    """Retorna (data, error_response) — error_response es None si data es válido."""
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
