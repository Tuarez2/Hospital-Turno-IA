from flask import Blueprint, request

from controllers.areas_controller import AreasController
from middleware.auth import active_user_required, role_required
from utils.request_helpers import parse_json_body
from utils.response import error_response


areas_bp = Blueprint("areas", __name__, url_prefix="/api/areas")
admin_required = role_required({"Administrador", "Planificador"})


@areas_bp.before_request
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


def _parse_incluir_inactivos():
    raw = request.args.get("incluir_inactivos", "false").strip().lower()
    if raw in {"true", "1", "si", "sí"}:
        return True, None
    if raw in {"false", "0", "no"}:
        return False, None
    return None, error_response(
        "El parámetro incluir_inactivos debe ser true o false",
        "INVALID_INACTIVE_FILTER",
        400,
    )


@areas_bp.route("", methods=["GET"])
@active_user_required
def list_areas():
    incluir_inactivos, error = _parse_incluir_inactivos()
    if error:
        return error
    return AreasController.list_areas(incluir_inactivos)


@areas_bp.route("/<int:id_area>", methods=["GET"])
@active_user_required
def get_area(id_area):
    return AreasController.get_area(id_area)


@areas_bp.route("", methods=["POST"])
@active_user_required
def create_area():
    data, error = _json_object_body()
    if error:
        return error
    return AreasController.create_area(data)


@areas_bp.route("/<int:id_area>", methods=["PUT"])
@active_user_required
def update_area(id_area):
    data, error = _json_object_body()
    if error:
        return error
    return AreasController.update_area(id_area, data)


@areas_bp.route("/<int:id_area>/desactivar", methods=["PATCH"])
@active_user_required
def deactivate_area(id_area):
    return AreasController.deactivate_area(id_area)


@areas_bp.route("/<int:id_area>/activar", methods=["PATCH"])
@active_user_required
def activate_area(id_area):
    return AreasController.activate_area(id_area)
