"""Rutas API para empleados.

Este módulo pertenece a la capa HTTP. Expone administración de fichas laborales,
registro completo con usuario y operaciones de acceso asociado.
"""

from flask import Blueprint, request

from controllers.empleados_controller import EmpleadosController
from middleware.auth import active_user_required, role_required
from utils.request_helpers import parse_json_body
from utils.response import error_response


empleados_bp = Blueprint("empleados", __name__, url_prefix="/api/empleados")
admin_required = role_required({"Administrador", "Planificador"})


@empleados_bp.before_request
@active_user_required
@admin_required
def require_admin_role():
    """Aplica autorización de administrador o planificador a todo el blueprint."""

    return None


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


@empleados_bp.route("", methods=["GET"])
@active_user_required
def list_empleados():
    """GET /api/empleados: lista empleados por estado activo."""

    activo_param = request.args.get("activo", "true").strip().lower()
    filters = {"true": True, "false": False, "all": None}
    if activo_param not in filters:
        return error_response(
            "El parámetro activo debe ser true, false o all",
            "INVALID_ACTIVE_FILTER",
            400,
        )
    return EmpleadosController.list_empleados(filters[activo_param])


@empleados_bp.route("/<int:id_empleado>", methods=["GET"])
@active_user_required
def get_empleado(id_empleado):
    """GET /api/empleados/<id>: obtiene la ficha laboral."""

    return EmpleadosController.get_empleado(id_empleado)


@empleados_bp.route("", methods=["POST"])
@active_user_required
def create_empleado():
    """POST /api/empleados: crea ficha para un usuario existente."""

    data, error = _json_object_body()
    if error:
        return error
    return EmpleadosController.create_empleado(data)


@empleados_bp.route("/registrar-completo", methods=["POST"])
@active_user_required
def registrar_empleado_completo():
    """POST /api/empleados/registrar-completo: crea usuario y empleado."""

    data, error = _json_object_body()
    if error:
        return error
    return EmpleadosController.registrar_empleado_completo(data)


@empleados_bp.route("/<int:id_empleado>", methods=["PUT", "PATCH"])
@active_user_required
def update_empleado(id_empleado):
    """PUT/PATCH /api/empleados/<id>: actualiza datos laborales."""

    data, error = _json_object_body()
    if error:
        return error
    return EmpleadosController.update_empleado(id_empleado, data)


@empleados_bp.route("/<int:id_empleado>/estado", methods=["PATCH"])
@active_user_required
def change_status(id_empleado):
    """PATCH /api/empleados/<id>/estado: cambia estado laboral."""

    data, error = _json_object_body()
    if error:
        return error
    return EmpleadosController.change_status(id_empleado, data)


@empleados_bp.route("/<int:id_empleado>/desactivar", methods=["PATCH"])
@active_user_required
def deactivate_empleado(id_empleado):
    """PATCH /api/empleados/<id>/desactivar: baja lógica del empleado."""

    return EmpleadosController.deactivate_empleado(id_empleado)


@empleados_bp.route("/<int:id_empleado>/usuario/estado", methods=["PATCH"])
@active_user_required
def change_user_access(id_empleado):
    """PATCH /api/empleados/<id>/usuario/estado: administra acceso."""

    data, error = _json_object_body()
    if error:
        return error
    return EmpleadosController.change_user_access(id_empleado, data)


@empleados_bp.route("/<int:id_empleado>/usuario/reset-password", methods=["PATCH"])
@active_user_required
def reset_user_password(id_empleado):
    """PATCH /api/empleados/<id>/usuario/reset-password: reinicia clave."""

    data, error = _json_object_body()
    if error:
        return error
    return EmpleadosController.reset_user_password(id_empleado, data)
