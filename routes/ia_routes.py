"""Rutas API para generación inteligente de horarios.

Este módulo pertenece a la capa HTTP. Protege endpoints de IA y delega en el
controlador la generación, guardado de propuestas y consulta de trazabilidad.
"""

from flask import Blueprint, request

from controllers.ia_controller import IaController
from middleware.auth import active_user_required, role_required
from utils.request_helpers import parse_json_body
from utils.response import error_response


ia_bp = Blueprint("ia_api", __name__, url_prefix="/api/ia")
admin_required = role_required({"Administrador", "Planificador"})


@ia_bp.before_request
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


@ia_bp.route("/generar-horario", methods=["POST"])
@active_user_required
@admin_required
def generar_horario():
    """POST /api/ia/generar-horario: ejecuta el algoritmo de horarios."""

    data, error = _json_object_body()
    if error:
        return error
    return IaController.generar_horario(data)


@ia_bp.route("/guardar-borrador", methods=["POST"])
@active_user_required
@admin_required
def guardar_borrador():
    """POST /api/ia/guardar-borrador: persiste una propuesta revisada."""

    data, error = _json_object_body()
    if error:
        return error
    return IaController.guardar_borrador(data)


@ia_bp.route("/estado", methods=["GET"])
@active_user_required
@admin_required
def estado():
    """GET /api/ia/estado: diagnostica datos disponibles para generar."""

    return IaController.estado(
        fecha_inicio=request.args.get("fecha_inicio"),
        fecha_fin=request.args.get("fecha_fin"),
        id_area=request.args.get("id_area"),
    )


@ia_bp.route("/generaciones", methods=["GET"])
@active_user_required
@admin_required
def listar_generaciones():
    """GET /api/ia/generaciones: lista historial de ejecuciones."""

    return IaController.listar_generaciones(request.args.to_dict(flat=True))


@ia_bp.route("/generaciones/<int:id_generacion>", methods=["GET"])
@active_user_required
@admin_required
def obtener_generacion(id_generacion):
    """GET /api/ia/generaciones/<id>: obtiene una ejecución de IA."""

    return IaController.obtener_generacion(id_generacion)


# El guardado opcional se controla desde POST /api/ia/generar-horario con
# guardar_resultado=true.
