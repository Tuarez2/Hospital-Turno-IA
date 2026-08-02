"""Rutas API para permisos laborales.

Este módulo pertenece a la capa HTTP. Permite a administración listar,
registrar y resolver solicitudes de permiso.
"""

from flask import Blueprint, request

from controllers.permisos_controller import PermisosController
from middleware.auth import active_user_required, role_required
from utils.request_helpers import parse_json_body
from utils.response import error_response


permisos_bp = Blueprint("permisos", __name__, url_prefix="/api/permisos")
admin_required = role_required({"Administrador", "Planificador"})


@permisos_bp.before_request
@active_user_required
@admin_required
def require_admin_role():
    """Aplica autorización de administrador o planificador a todo el blueprint."""

    return None


def _json_object_body(required=False):
    """Acepta cuerpo opcional en acciones y obligatorio en creación."""

    if not request.is_json:
        if required:
            return None, error_response(
                "Se requiere Content-Type application/json",
                "UNSUPPORTED_MEDIA_TYPE",
                415,
            )
        return {}, None
    data, error = parse_json_body()
    if error:
        if not required:
            return {}, None
        return None, error
    if not isinstance(data, dict):
        return None, error_response(
            "El cuerpo de la solicitud debe ser un objeto JSON",
            "BAD_REQUEST",
            400,
        )
    return data, None


@permisos_bp.route("", methods=["GET"])
@active_user_required
def listar_permisos():
    """GET /api/permisos: lista solicitudes."""

    return PermisosController.listar_permisos()


@permisos_bp.route("/<int:id_permiso>", methods=["GET"])
@active_user_required
def obtener_permiso(id_permiso):
    """GET /api/permisos/<id>: obtiene una solicitud."""

    return PermisosController.obtener_permiso(id_permiso)


@permisos_bp.route("", methods=["POST"])
@active_user_required
def crear_permiso():
    """POST /api/permisos: crea permiso administrativo."""

    data, error = _json_object_body(required=True)
    if error:
        return error
    return PermisosController.crear_permiso(data)


@permisos_bp.route("/<int:id_permiso>/aprobar", methods=["PATCH"])
@active_user_required
def aprobar_permiso(id_permiso):
    """PATCH /api/permisos/<id>/aprobar: aprueba solicitud."""

    data, error = _json_object_body()
    if error:
        return error
    return PermisosController.aprobar_permiso(id_permiso, data)


@permisos_bp.route("/<int:id_permiso>/rechazar", methods=["PATCH"])
@active_user_required
def rechazar_permiso(id_permiso):
    """PATCH /api/permisos/<id>/rechazar: rechaza solicitud."""

    data, error = _json_object_body()
    if error:
        return error
    return PermisosController.rechazar_permiso(id_permiso, data)
