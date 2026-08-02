"""Rutas API para preferencias de turno.

Este módulo pertenece a la capa HTTP. Expone preferencias blandas por empleado
y turno para uso administrativo y del generador IA.
"""

from flask import Blueprint, request

from controllers.preferencias_controller import PreferenciasController
from middleware.auth import active_user_required, role_required
from utils.request_helpers import parse_json_body
from utils.response import error_response


preferencias_bp = Blueprint(
    "preferencias_turno",
    __name__,
    url_prefix="/api/preferencias-turno",
)
admin_required = role_required({"Administrador", "Planificador"})


@preferencias_bp.before_request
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


@preferencias_bp.route("", methods=["GET"])
@active_user_required
def listar_preferencias():
    """GET /api/preferencias-turno: lista preferencias filtrables."""

    return PreferenciasController.listar_preferencias(
        request.args.to_dict(flat=True)
    )


@preferencias_bp.route("/<int:id_preferencia>", methods=["GET"])
@active_user_required
def obtener_preferencia(id_preferencia):
    """GET /api/preferencias-turno/<id>: obtiene una preferencia."""

    return PreferenciasController.obtener_preferencia(id_preferencia)


@preferencias_bp.route("", methods=["POST"])
@active_user_required
def crear_preferencia():
    """POST /api/preferencias-turno: crea preferencia activa."""

    data, error = _json_object_body()
    if error:
        return error
    return PreferenciasController.crear_preferencia(data)


@preferencias_bp.route("/<int:id_preferencia>", methods=["PUT"])
@active_user_required
def actualizar_preferencia(id_preferencia):
    """PUT /api/preferencias-turno/<id>: actualiza preferencia."""

    data, error = _json_object_body()
    if error:
        return error
    return PreferenciasController.actualizar_preferencia(
        id_preferencia,
        data,
    )


@preferencias_bp.route(
    "/<int:id_preferencia>/desactivar",
    methods=["PATCH"],
)
@active_user_required
def desactivar_preferencia(id_preferencia):
    """PATCH /api/preferencias-turno/<id>/desactivar: baja lógica."""

    return PreferenciasController.desactivar_preferencia(id_preferencia)


@preferencias_bp.route(
    "/<int:id_preferencia>/activar",
    methods=["PATCH"],
)
@active_user_required
def activar_preferencia(id_preferencia):
    """PATCH /api/preferencias-turno/<id>/activar: reactiva preferencia."""

    return PreferenciasController.activar_preferencia(id_preferencia)
