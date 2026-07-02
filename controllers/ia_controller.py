from flask_login import current_user

from services.ia.horario_ia_service import HorarioIaService, HorarioIaServiceError
from utils.response import error_response, success_response


class IaController:
    @staticmethod
    def generar_horario(data):
        try:
            actor_id = getattr(current_user, "id_usuario", None)
            service = HorarioIaService.desde_request(data, actor_id=actor_id)
            resultado = service.ejecutar()
            return success_response(
                "Horario generado correctamente",
                resultado,
                200,
            )
        except HorarioIaServiceError as exc:
            return error_response(exc.message, exc.error_code, exc.status_code)
        except Exception:
            return error_response(
                "Error interno al generar horario con IA",
                "INTERNAL_ERROR",
                500,
            )

    @staticmethod
    def estado():
        try:
            return success_response(
                "Estado del modulo IA obtenido correctamente",
                HorarioIaService.estado_modulo(),
                200,
            )
        except Exception:
            return error_response(
                "Error interno al consultar el estado de IA",
                "INTERNAL_ERROR",
                500,
            )
