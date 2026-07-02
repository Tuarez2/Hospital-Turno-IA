from flask import Blueprint, request

from controllers.disponibilidades_controller import (
    DisponibilidadesController,
)
from middleware.auth import active_user_required, role_required
from utils.request_helpers import parse_json_body
from utils.response import error_response


disponibilidades_bp = Blueprint(
    "disponibilidades",
    __name__,
    url_prefix="/api/disponibilidades",
)
admin_required = role_required({"Administrador", "Planificador"})


@disponibilidades_bp.before_request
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


@disponibilidades_bp.route("", methods=["GET"])
@active_user_required
def listar_disponibilidades():
    return DisponibilidadesController.listar_disponibilidades(
        request.args.to_dict(flat=True)
    )


@disponibilidades_bp.route("/<int:id_disponibilidad>", methods=["GET"])
@active_user_required
def obtener_disponibilidad(id_disponibilidad):
    return DisponibilidadesController.obtener_disponibilidad(
        id_disponibilidad
    )


@disponibilidades_bp.route("", methods=["POST"])
@active_user_required
def crear_disponibilidad():
    data, error = _json_object_body()
    if error:
        return error
    return DisponibilidadesController.crear_disponibilidad(data)


@disponibilidades_bp.route("/<int:id_disponibilidad>", methods=["PUT"])
@active_user_required
def actualizar_disponibilidad(id_disponibilidad):
    data, error = _json_object_body()
    if error:
        return error
    return DisponibilidadesController.actualizar_disponibilidad(
        id_disponibilidad,
        data,
    )


@disponibilidades_bp.route(
    "/<int:id_disponibilidad>",
    methods=["DELETE"],
)
@active_user_required
def eliminar_disponibilidad(id_disponibilidad):
    return DisponibilidadesController.eliminar_disponibilidad(
        id_disponibilidad
    )
