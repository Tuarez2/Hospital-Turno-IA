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
    return None


@empleado_portal_bp.route("/mi-horario", methods=["GET"])
@active_user_required
def mi_horario():
    return EmpleadoPortalController.mi_horario()


@empleado_portal_bp.route("/mi-perfil", methods=["GET"])
@active_user_required
def mi_perfil():
    return EmpleadoPortalController.mi_perfil()


def _json_object_body():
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
    return EmpleadoPortalController.mis_permisos()


@empleado_portal_bp.route("/mis-permisos", methods=["POST"])
@active_user_required
def solicitar_permiso():
    data, error = _json_object_body()
    if error:
        return error
    return EmpleadoPortalController.solicitar_permiso(data)


@empleado_portal_bp.route("/cambiar-password", methods=["POST"])
@active_user_required
def cambiar_password():
    data, error = _json_object_body()
    if error:
        return error
    return EmpleadoPortalController.cambiar_password(data)
