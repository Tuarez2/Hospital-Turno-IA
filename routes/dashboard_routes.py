from flask import Blueprint

from controllers.dashboard_controller import DashboardController
from middleware.auth import active_user_required


dashboard_bp = Blueprint(
    "dashboard_api",
    __name__,
    url_prefix="/api/dashboard",
)


@dashboard_bp.route("/resumen", methods=["GET"])
@active_user_required
def resumen():
    return DashboardController.resumen()
