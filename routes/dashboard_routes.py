"""Rutas API del dashboard administrativo.

Este módulo pertenece a la capa HTTP. Expone métricas operativas protegidas para
administradores y planificadores.
"""

from flask import Blueprint

from controllers.dashboard_controller import DashboardController
from middleware.auth import active_user_required, role_required


dashboard_bp = Blueprint(
    "dashboard_api",
    __name__,
    url_prefix="/api/dashboard",
)
admin_required = role_required({"Administrador", "Planificador"})


@dashboard_bp.before_request
@active_user_required
@admin_required
def require_admin_role():
    """Aplica autorización de administrador o planificador a todo el blueprint."""

    return None


@dashboard_bp.route("/resumen", methods=["GET"])
@active_user_required
def resumen():
    """GET /api/dashboard/resumen: retorna indicadores de la fecha solicitada."""

    return DashboardController.resumen()
