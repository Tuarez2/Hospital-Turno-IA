"""Controlador HTTP para generación inteligente de horarios.

Este módulo pertenece a la capa de controladores. Invoca la fachada de IA,
devuelve trazabilidad y protege respuestas ante errores controlados.
"""

from flask_login import current_user

from services.ia.horario_ia_service import HorarioIAService, HorarioIAServiceError
from utils.response import error_response, success_response


class IaController:
    """Adaptador entre rutas de IA y HorarioIAService."""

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
            resultado = HorarioIAService.ejecutar_desde_request(
                data,
                actor_id=getattr(user, "id_usuario", None),
            )
            return success_response(
                resultado.get("mensaje") or "Horario generado correctamente",
                resultado,
                200,
            )
        except HorarioIAServiceError as exc:
            return error_response(
                exc.message, exc.error_code, exc.status_code, exc.data
            )
        except Exception:
            return error_response(
                "No fue posible generar el horario con IA en este momento.",
                "INTERNAL_ERROR",
                500,
            )

    @staticmethod
    def guardar_borrador(data):
        try:
            user = IaController._current_user_object()
            resultado = HorarioIAService.guardar_propuesta_desde_request(
                data,
                actor_id=getattr(user, "id_usuario", None),
            )
            return success_response(
                "Horario guardado como borrador correctamente",
                resultado,
                201,
            )
        except HorarioIAServiceError as exc:
            return error_response(
                exc.message, exc.error_code, exc.status_code, exc.data
            )
        except Exception:
            return error_response(
                "No fue posible guardar el borrador del horario en este momento.",
                "INTERNAL_ERROR",
                500,
            )

    @staticmethod
    def estado(fecha_inicio=None, fecha_fin=None, id_area=None):
        try:
            return success_response(
                "Estado del modulo IA obtenido correctamente",
                HorarioIAService.estado_modulo(
                    fecha_inicio,
                    fecha_fin,
                    id_area,
                ),
                200,
            )
        except HorarioIAServiceError as exc:
            return error_response(exc.message, exc.error_code, exc.status_code)
        except Exception:
            return error_response(
                "No fue posible consultar el estado de generación.",
                "INTERNAL_ERROR",
                500,
            )

    @staticmethod
    def listar_generaciones(filtros=None):
        try:
            return success_response(
                "Generaciones IA obtenidas correctamente",
                HorarioIAService.listar_generaciones(filtros or {}),
                200,
            )
        except HorarioIAServiceError as exc:
            return error_response(exc.message, exc.error_code, exc.status_code)
        except Exception:
            return error_response(
                "No fue posible consultar el historial de generaciones.",
                "INTERNAL_ERROR",
                500,
            )

    @staticmethod
    def obtener_generacion(id_generacion):
        try:
            return success_response(
                "Generación IA obtenida correctamente",
                HorarioIAService.obtener_generacion(id_generacion),
                200,
            )
        except HorarioIAServiceError as exc:
            return error_response(exc.message, exc.error_code, exc.status_code)
        except Exception:
            return error_response(
                "No fue posible consultar el detalle de la generación.",
                "INTERNAL_ERROR",
                500,
            )
