"""Rutas API para horarios y asignaciones.

Este módulo pertenece a la capa HTTP. Expone gestión de horarios, detalles,
borradores y resolución de conflictos de cobertura.
"""

from flask import Blueprint, request

from controllers.horarios_controller import HorariosController
from middleware.auth import active_user_required, role_required
from utils.request_helpers import parse_json_body
from utils.response import error_response


horarios_bp = Blueprint("horarios", __name__, url_prefix="/api/horarios")
admin_required = role_required({"Administrador", "Planificador"})


@horarios_bp.before_request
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


@horarios_bp.route("", methods=["GET"])
@active_user_required
def listar_horarios():
    """GET /api/horarios: lista horarios filtrados."""

    return HorariosController.listar_horarios(request.args.to_dict(flat=True))


@horarios_bp.route("/existente", methods=["GET"])
@active_user_required
def consultar_horario_existente():
    """GET /api/horarios/existente: detecta duplicados por área y rango."""

    return HorariosController.consultar_horario_existente(
        request.args.to_dict(flat=True)
    )


@horarios_bp.route("/<int:id_horario>", methods=["GET"])
@active_user_required
def obtener_horario(id_horario):
    """GET /api/horarios/<id>: obtiene horario completo."""

    return HorariosController.obtener_horario(id_horario)


@horarios_bp.route("", methods=["POST"])
@active_user_required
def crear_horario():
    """POST /api/horarios: crea una cabecera de horario."""

    data, error = _json_object_body()
    if error:
        return error
    return HorariosController.crear_horario(data)


@horarios_bp.route("/<int:id_horario>", methods=["PUT"])
@active_user_required
def actualizar_horario(id_horario):
    """PUT /api/horarios/<id>: actualiza una cabecera."""

    data, error = _json_object_body()
    if error:
        return error
    return HorariosController.actualizar_horario(id_horario, data)


@horarios_bp.route("/<int:id_horario>/desactivar", methods=["PATCH"])
@active_user_required
def desactivar_horario(id_horario):
    """PATCH /api/horarios/<id>/desactivar: baja lógica."""

    return HorariosController.desactivar_horario(id_horario)


@horarios_bp.route("/<int:id_horario>/cancelar", methods=["PATCH", "DELETE"])
@active_user_required
def cancelar_horario(id_horario):
    """PATCH/DELETE /api/horarios/<id>/cancelar: libera el rango."""

    return HorariosController.cancelar_horario(id_horario)


@horarios_bp.route("/<int:id_horario>/guardar-borrador", methods=["PATCH"])
@active_user_required
def guardar_borrador(id_horario):
    """PATCH /api/horarios/<id>/guardar-borrador: marca como borrador."""

    return HorariosController.guardar_borrador(id_horario)


@horarios_bp.route("/<int:id_horario>/descartar", methods=["PATCH", "DELETE"])
@active_user_required
def descartar_borrador(id_horario):
    """PATCH/DELETE /api/horarios/<id>/descartar: cancela borrador."""

    return HorariosController.descartar_borrador(id_horario)


@horarios_bp.route("/<int:id_horario>/detalles", methods=["GET"])
@active_user_required
def listar_detalles(id_horario):
    """GET /api/horarios/<id>/detalles: lista asignaciones."""

    return HorariosController.listar_detalles(
        id_horario, request.args.to_dict(flat=True)
    )


@horarios_bp.route("/<int:id_horario>/detalles", methods=["POST"])
@active_user_required
def agregar_detalle(id_horario):
    """POST /api/horarios/<id>/detalles: agrega asignación manual."""

    data, error = _json_object_body()
    if error:
        return error
    return HorariosController.agregar_detalle(id_horario, data)


@horarios_bp.route("/<int:id_horario>/conflictos/candidatos", methods=["GET"])
@active_user_required
def listar_candidatos_conflicto(id_horario):
    """GET /api/horarios/<id>/conflictos/candidatos: clasifica empleados."""

    return HorariosController.listar_candidatos_conflicto(
        id_horario, request.args.to_dict(flat=True)
    )


@horarios_bp.route("/<int:id_horario>/resolver-conflicto", methods=["POST"])
@active_user_required
def resolver_conflicto(id_horario):
    """POST /api/horarios/<id>/resolver-conflicto: asigna candidato elegible."""

    data, error = _json_object_body()
    if error:
        return error
    return HorariosController.resolver_conflicto(id_horario, data)


@horarios_bp.route(
    "/<int:id_horario>/detalles/<int:id_detalle>", methods=["DELETE"]
)
@active_user_required
def eliminar_detalle(id_horario, id_detalle):
    """DELETE /api/horarios/<id>/detalles/<id>: elimina asignación."""

    return HorariosController.eliminar_detalle(id_horario, id_detalle)
