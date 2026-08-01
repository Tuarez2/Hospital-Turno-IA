"""Rutas API para requerimientos de cobertura.

Este módulo pertenece a la capa HTTP. Gestiona reglas que alimentan el tablero
operativo y el algoritmo de generación de horarios.
"""

from flask import Blueprint, request

from controllers.requerimientos_controller import RequerimientosController
from middleware.auth import active_user_required, role_required
from utils.request_helpers import parse_json_body
from utils.response import error_response


requerimientos_bp = Blueprint(
    "requerimientos",
    __name__,
    url_prefix="/api/requerimientos",
)
admin_required = role_required({"Administrador", "Planificador"})


@requerimientos_bp.before_request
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


@requerimientos_bp.route("", methods=["GET"])
@active_user_required
def listar_requerimientos():
    """GET /api/requerimientos: lista requerimientos filtrables."""

    return RequerimientosController.listar_requerimientos(
        request.args.to_dict(flat=True)
    )


@requerimientos_bp.route("/resumen", methods=["GET"])
@active_user_required
def resumen_requerimientos():
    """GET /api/requerimientos/resumen: agrupa cobertura requerida."""

    return RequerimientosController.resumen_requerimientos(
        request.args.to_dict(flat=True)
    )


@requerimientos_bp.route("/<int:id_requerimiento>", methods=["GET"])
@active_user_required
def obtener_requerimiento(id_requerimiento):
    """GET /api/requerimientos/<id>: obtiene un requerimiento."""

    return RequerimientosController.obtener_requerimiento(id_requerimiento)


@requerimientos_bp.route("", methods=["POST"])
@active_user_required
def crear_requerimiento():
    """POST /api/requerimientos: crea regla global o por fecha."""

    data, error = _json_object_body()
    if error:
        return error
    return RequerimientosController.crear_requerimiento(data)


@requerimientos_bp.route("/<int:id_requerimiento>", methods=["PUT"])
@active_user_required
def actualizar_requerimiento(id_requerimiento):
    """PUT /api/requerimientos/<id>: actualiza una regla."""

    data, error = _json_object_body()
    if error:
        return error
    return RequerimientosController.actualizar_requerimiento(
        id_requerimiento,
        data,
    )


@requerimientos_bp.route(
    "/<int:id_requerimiento>/desactivar",
    methods=["PATCH"],
)
@active_user_required
def desactivar_requerimiento(id_requerimiento):
    """PATCH /api/requerimientos/<id>/desactivar: baja lógica."""

    return RequerimientosController.desactivar_requerimiento(
        id_requerimiento
    )


@requerimientos_bp.route(
    "/<int:id_requerimiento>/activar",
    methods=["PATCH"],
)
@active_user_required
def activar_requerimiento(id_requerimiento):
    """PATCH /api/requerimientos/<id>/activar: reactiva la regla."""

    return RequerimientosController.activar_requerimiento(id_requerimiento)
