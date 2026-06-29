from flask import Blueprint

from controllers.empleado_portal_controller import EmpleadoPortalController
from middleware.auth import active_user_required


empleado_portal_bp = Blueprint(
    "empleado_portal_api",
    __name__,
    url_prefix="/api/empleado",
)


@empleado_portal_bp.route("/mi-horario", methods=["GET"])
@active_user_required
def mi_horario():
    return EmpleadoPortalController.mi_horario()


@empleado_portal_bp.route("/mi-perfil", methods=["GET"])
@active_user_required
def mi_perfil():
    return EmpleadoPortalController.mi_perfil()
