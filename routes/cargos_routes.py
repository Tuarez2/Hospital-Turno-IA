from flask import Blueprint, request

from controllers.cargos_controller import CargosController
from middleware.auth import active_user_required, role_required
from utils.request_helpers import parse_json_body
from utils.response import error_response


cargos_bp = Blueprint("cargos", __name__, url_prefix="/api/cargos")
admin_required = role_required({"Administrador", "Planificador"})


@cargos_bp.before_request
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


@cargos_bp.route("", methods=["GET"])
@active_user_required
def list_cargos():
    activo_param = request.args.get("activo", "true").strip().lower()
    filters = {"true": True, "false": False, "all": None}
    if activo_param not in filters:
        return error_response(
            "El parámetro activo debe ser true, false o all",
            "INVALID_ACTIVE_FILTER",
            400,
        )
    return CargosController.list_cargos(filters[activo_param])


@cargos_bp.route("/<int:id_cargo>", methods=["GET"])
@active_user_required
def get_cargo(id_cargo):
    return CargosController.get_cargo(id_cargo)


@cargos_bp.route("", methods=["POST"])
@active_user_required
def create_cargo():
    data, error = _json_object_body()
    if error:
        return error
    return CargosController.create_cargo(data)


@cargos_bp.route("/<int:id_cargo>", methods=["PUT", "PATCH"])
@active_user_required
def update_cargo(id_cargo):
    data, error = _json_object_body()
    if error:
        return error
    return CargosController.update_cargo(id_cargo, data)


@cargos_bp.route("/<int:id_cargo>/estado", methods=["PATCH"])
@active_user_required
def change_status(id_cargo):
    data, error = _json_object_body()
    if error:
        return error
    return CargosController.change_status(id_cargo, data)


@cargos_bp.route("/<int:id_cargo>/desactivar", methods=["PATCH"])
@active_user_required
def deactivate_cargo(id_cargo):
    return CargosController.deactivate_cargo(id_cargo)
