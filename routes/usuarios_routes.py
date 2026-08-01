"""Rutas API para usuarios.

Este módulo pertenece a la capa HTTP. Protege la administración de cuentas para
rol Administrador y delega reglas de seguridad al controlador.
"""

from flask import Blueprint

from controllers.usuarios_controller import UsuariosController
from middleware.auth import active_user_required, role_required
from utils.request_helpers import parse_json_body
from utils.response import error_response


usuarios_bp = Blueprint("usuarios", __name__, url_prefix="/api/usuarios")
admin_required = role_required({"Administrador"})


@usuarios_bp.before_request
@active_user_required
@admin_required
def require_admin_role():
    """Aplica autorización exclusiva de administrador a todo el blueprint."""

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


@usuarios_bp.route("", methods=["GET"])
@active_user_required
def listar_usuarios():
    """GET /api/usuarios: lista cuentas del sistema."""

    return UsuariosController.listar_usuarios()


@usuarios_bp.route("/<int:id_usuario>", methods=["GET"])
@active_user_required
def obtener_usuario(id_usuario):
    """GET /api/usuarios/<id>: obtiene una cuenta."""

    return UsuariosController.obtener_usuario(id_usuario)


@usuarios_bp.route("", methods=["POST"])
@active_user_required
def crear_usuario():
    """POST /api/usuarios: crea cuenta administrativa o planificadora."""

    data, error = _json_object_body()
    if error:
        return error
    return UsuariosController.crear_usuario(data)


@usuarios_bp.route("/<int:id_usuario>", methods=["PUT"])
@active_user_required
def actualizar_usuario(id_usuario):
    """PUT /api/usuarios/<id>: actualiza datos de cuenta."""

    data, error = _json_object_body()
    if error:
        return error
    return UsuariosController.actualizar_usuario(id_usuario, data)


@usuarios_bp.route("/<int:id_usuario>/activar", methods=["PATCH"])
@active_user_required
def activar_usuario(id_usuario):
    """PATCH /api/usuarios/<id>/activar: reactiva cuenta."""

    return UsuariosController.activar_usuario(id_usuario)


@usuarios_bp.route("/<int:id_usuario>/desactivar", methods=["PATCH"])
@active_user_required
def desactivar_usuario(id_usuario):
    """PATCH /api/usuarios/<id>/desactivar: desactiva cuenta."""

    return UsuariosController.desactivar_usuario(id_usuario)


@usuarios_bp.route("/<int:id_usuario>/reset-password", methods=["PATCH"])
@active_user_required
def reset_password(id_usuario):
    """PATCH /api/usuarios/<id>/reset-password: actualiza contraseña."""

    data, error = _json_object_body()
    if error:
        return error
    return UsuariosController.reset_password(id_usuario, data)
