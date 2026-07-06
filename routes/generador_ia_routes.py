from flask import Blueprint

from controllers.dashboard_controller import GeneradorIaController
from middleware.auth import active_user_required, role_required
from utils.request_helpers import parse_json_body
from utils.response import error_response


generador_ia_bp = Blueprint(
    "generador_ia_api",
    __name__,
    url_prefix="/api/generador-ia",
)
admin_required = role_required({"Administrador", "Planificador"})


@generador_ia_bp.before_request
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


@generador_ia_bp.route("/datos-base", methods=["GET"])
@active_user_required
def datos_base():
    return GeneradorIaController.datos_base()


@generador_ia_bp.route("/generar-borrador", methods=["POST"])
@active_user_required
def generar_borrador():
    data, error = _json_object_body()
    if error:
        return error
    return GeneradorIaController.generar_borrador(data)
