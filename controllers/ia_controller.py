from flask_login import current_user

from services.ia.horario_ia_service import HorarioIaService, HorarioIaServiceError
from utils.demo_context import is_demo_user
from utils.response import error_response, success_response


class IaController:
    @staticmethod
    def _current_user_object():
        return (
            current_user._get_current_object()
            if hasattr(current_user, "_get_current_object")
            else current_user
        )

    @staticmethod
    def generar_horario(data):
        try:
            user = IaController._current_user_object()
            actor_id = getattr(user, "id_usuario", None)
            service = HorarioIaService.desde_request(
                data,
                actor_id=actor_id,
                modo_demo=is_demo_user(user),
            )
            resultado = service.ejecutar()
            return success_response(
                "Horario generado correctamente",
                resultado,
                200,
            )
        except HorarioIaServiceError as exc:
            return error_response(
                exc.message, exc.error_code, exc.status_code, exc.data
            )
        except Exception:
            return error_response(
                "Error interno al generar horario con IA",
                "INTERNAL_ERROR",
                500,
            )

    @staticmethod
    def estado(fecha_inicio=None, fecha_fin=None, id_area=None):
        try:
            user = IaController._current_user_object()
            return success_response(
                "Estado del modulo IA obtenido correctamente",
                HorarioIaService.estado_modulo(
                    fecha_inicio,
                    fecha_fin,
                    id_area,
                    modo_demo=is_demo_user(user),
                ),
                200,
            )
        except HorarioIaServiceError as exc:
            return error_response(exc.message, exc.error_code, exc.status_code)
        except Exception:
            return error_response(
                "Error interno al consultar el estado de IA",
                "INTERNAL_ERROR",
                500,
            )
