from flask import Blueprint, request

from controllers.turnos_controller import TurnosController
from middleware.auth import active_user_required, role_required
from utils.request_helpers import parse_json_body
from utils.response import error_response


turnos_bp = Blueprint("turnos", __name__, url_prefix="/api/turnos")
admin_required = role_required({"Administrador", "Planificador"})


@turnos_bp.before_request
@active_user_required
@admin_required
def require_admin_role():
    return None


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


@turnos_bp.route("", methods=["GET"])
@active_user_required
def list_turnos():
    activo_param = request.args.get("activo", "true").strip().lower()
    filters = {"true": True, "false": False, "all": None}
    if activo_param not in filters:
        return error_response(
            "El parámetro activo debe ser true, false o all",
            "INVALID_ACTIVE_FILTER",
            400,
        )
    return TurnosController.list_turnos(filters[activo_param])


@turnos_bp.route("/<int:id_turno>", methods=["GET"])
@active_user_required
def get_turno(id_turno):
    return TurnosController.get_turno(id_turno)


@turnos_bp.route("", methods=["POST"])
@active_user_required
def create_turno():
    data, error = _json_object_body()
    if error:
        return error
    return TurnosController.create_turno(data)


@turnos_bp.route("/<int:id_turno>", methods=["PUT"])
@active_user_required
def update_turno(id_turno):
    data, error = _json_object_body()
    if error:
        return error
    return TurnosController.update_turno(id_turno, data)


@turnos_bp.route("/<int:id_turno>/estado", methods=["PATCH"])
@active_user_required
def change_status(id_turno):
    data, error = _json_object_body()
    if error:
        return error
    return TurnosController.change_status(id_turno, data)


@turnos_bp.route("/<int:id_turno>/desactivar", methods=["PATCH"])
@active_user_required
def deactivate_turno(id_turno):
    return TurnosController.deactivate_turno(id_turno)
