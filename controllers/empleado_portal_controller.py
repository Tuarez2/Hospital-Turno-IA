from flask_login import current_user

from services.empleado_portal_service import EmpleadoPortalService
from utils.response import error_response, success_response


class EmpleadoPortalController:
    @staticmethod
    def mi_horario():
        try:
            return success_response(
                "Horario del empleado obtenido correctamente",
                EmpleadoPortalService.mi_horario(current_user),
                200,
            )
        except Exception:
            return error_response(
                "Error interno al obtener el horario del empleado",
                "INTERNAL_ERROR",
                500,
            )

    @staticmethod
    def mi_perfil():
        try:
            return success_response(
                "Perfil del empleado obtenido correctamente",
                EmpleadoPortalService.perfil(current_user),
                200,
            )
        except Exception:
            return error_response(
                "Error interno al obtener el perfil del empleado",
                "INTERNAL_ERROR",
                500,
            )
