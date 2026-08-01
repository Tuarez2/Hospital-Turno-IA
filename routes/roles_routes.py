"""Rutas API para roles.

Este módulo pertenece a la capa HTTP. Expone el catálogo de roles a usuarios
con permisos de catálogo.
"""

from flask import Blueprint, request

from controllers.roles_controller import RolesController
from middleware.auth import active_user_required, role_required
from utils.response import error_response


roles_bp = Blueprint("roles", __name__, url_prefix="/api/roles")
catalog_required = role_required({"Administrador", "Planificador"})


@roles_bp.before_request
@active_user_required
@catalog_required
def require_catalog_role():
    """Aplica autorización de administrador o planificador a todo el blueprint."""

    return None


@roles_bp.route("", methods=["GET"])
@active_user_required
def listar_roles():
    """GET /api/roles: lista roles por filtro de estado."""

    activo_param = request.args.get("activo", "all").strip().lower()
    filters = {"true": True, "false": False, "all": None}
    if activo_param not in filters:
        return error_response(
            "El parámetro activo debe ser true, false o all",
            "INVALID_ACTIVE_FILTER",
            400,
        )
    return RolesController.listar_roles(filters[activo_param])
