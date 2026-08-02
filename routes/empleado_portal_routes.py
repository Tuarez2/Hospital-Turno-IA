"""Rutas API del portal de empleado.

Este módulo pertenece a la capa HTTP. Limita los endpoints al usuario con rol
Empleado y evita exponer datos de otros colaboradores.
"""

from flask import Blueprint

from controllers.empleado_portal_controller import EmpleadoPortalController
from middleware.auth import active_user_required, role_required
from utils.request_helpers import parse_json_body
from utils.response import error_response


empleado_portal_bp = Blueprint(
    "empleado_portal_api",
    __name__,
    url_prefix="/api/empleado",
)
employee_required = role_required({"Empleado"})


@empleado_portal_bp.before_request
@active_user_required
@employee_required
def require_employee_role():
    """Aplica autorización exclusiva de empleado a todo el blueprint."""

    return None


@empleado_portal_bp.route("/mi-horario", methods=["GET"])
@active_user_required
def mi_horario():
    """GET /api/empleado/mi-horario: horario aprobado del empleado actual."""

    return EmpleadoPortalController.mi_horario()


@empleado_portal_bp.route("/mi-perfil", methods=["GET"])
@active_user_required
def mi_perfil():
    """GET /api/empleado/mi-perfil: ficha del empleado actual."""

    return EmpleadoPortalController.mi_perfil()


def _json_object_body():
    """Lee y valida que el cuerpo recibido sea un objeto JSON."""

    data, error = parse_json_body()
    if error:
        return None, error
    if not isinstance(data, dict):
        return None, error_response(
            "El cuerpo de la solicitud debe ser un objeto JSON",
            "BAD_REQUEST",
            400,
        )
    return data, None


@empleado_portal_bp.route("/mis-permisos", methods=["GET"])
@active_user_required
def mis_permisos():
    """GET /api/empleado/mis-permisos: permisos propios."""

    return EmpleadoPortalController.mis_permisos()


@empleado_portal_bp.route("/mis-permisos", methods=["POST"])
@active_user_required
def solicitar_permiso():
    """POST /api/empleado/mis-permisos: crea solicitud propia."""

    data, error = _json_object_body()
    if error:
        return error
    return EmpleadoPortalController.solicitar_permiso(data)


@empleado_portal_bp.route("/cambiar-password", methods=["POST"])
@active_user_required
def cambiar_password():
    """POST /api/empleado/cambiar-password: actualiza clave propia."""

    data, error = _json_object_body()
    if error:
        return error
    return EmpleadoPortalController.cambiar_password(data)
