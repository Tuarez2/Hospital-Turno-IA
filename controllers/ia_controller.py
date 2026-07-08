from flask_login import current_user

from services.ia.horario_ia_service import HorarioIaService, HorarioIaServiceError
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
            resultado = HorarioIaService.ejecutar_desde_request(
                data,
                actor_id=getattr(user, "id_usuario", None),
            )
            return success_response(
                resultado.get("mensaje") or "Horario generado correctamente",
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
    def guardar_borrador(data):
        try:
            user = IaController._current_user_object()
            resultado = HorarioIaService.guardar_propuesta_desde_request(
                data,
                actor_id=getattr(user, "id_usuario", None),
            )
            return success_response(
                "Borrador guardado correctamente",
                resultado,
                201,
            )
        except HorarioIaServiceError as exc:
            return error_response(
                exc.message, exc.error_code, exc.status_code, exc.data
            )
        except Exception:
            return error_response(
                "Error interno al guardar el borrador IA",
                "INTERNAL_ERROR",
                500,
            )

    @staticmethod
    def estado(fecha_inicio=None, fecha_fin=None, id_area=None):
        try:
            return success_response(
                "Estado del modulo IA obtenido correctamente",
                HorarioIaService.estado_modulo(
                    fecha_inicio,
                    fecha_fin,
                    id_area,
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

    @staticmethod
    def listar_generaciones(filtros=None):
        try:
            return success_response(
                "Generaciones IA obtenidas correctamente",
                HorarioIaService.listar_generaciones(filtros or {}),
                200,
            )
        except HorarioIaServiceError as exc:
            return error_response(exc.message, exc.error_code, exc.status_code)
        except Exception:
            return error_response(
                "Error interno al consultar generaciones IA",
                "INTERNAL_ERROR",
                500,
            )

    @staticmethod
    def obtener_generacion(id_generacion):
        try:
            return success_response(
                "Generación IA obtenida correctamente",
                HorarioIaService.obtener_generacion(id_generacion),
                200,
            )
        except HorarioIaServiceError as exc:
            return error_response(exc.message, exc.error_code, exc.status_code)
        except Exception:
            return error_response(
                "Error interno al consultar generación IA",
                "INTERNAL_ERROR",
                500,
            )
