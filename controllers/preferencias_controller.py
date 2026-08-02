"""Controlador HTTP para preferencias de turno.

Este módulo pertenece a la capa de controladores. Expone las preferencias
blandas que luego usa el algoritmo de IA.
"""

from flask_login import current_user

from services.preferencia_service import (
    PreferenciaService,
    PreferenciaServiceError,
)
from utils.response import error_response, success_response


class PreferenciasController:
    """Adaptador entre rutas de preferencias y PreferenciaService."""

    @staticmethod
    def listar_preferencias(filtros=None):
        try:
            preferencias = PreferenciaService.listar_preferencias_turno(
                filtros or {}
            )
            return success_response(
                "Preferencias de turno obtenidas correctamente",
                {
                    "preferencias": [
                        preferencia.to_dict()
                        for preferencia in preferencias
                    ],
                    "total": len(preferencias),
                },
                200,
            )
        except PreferenciaServiceError as exc:
            return PreferenciasController._service_error(exc)
        except Exception:
            return PreferenciasController._internal_error()

    @staticmethod
    def obtener_preferencia(id_preferencia):
        try:
            preferencia = (
                PreferenciaService.obtener_preferencia_turno_por_id(
                    id_preferencia
                )
            )
            return success_response(
                "Preferencia de turno obtenida correctamente",
                preferencia.to_dict(),
                200,
            )
        except PreferenciaServiceError as exc:
            return PreferenciasController._service_error(exc)
        except Exception:
            return PreferenciasController._internal_error()

    @staticmethod
    def crear_preferencia(data):
        try:
            preferencia = PreferenciaService.crear_preferencia_turno(
                data,
                current_user.id_usuario,
            )
            return success_response(
                "Preferencia de turno creada correctamente",
                preferencia.to_dict(),
                201,
            )
        except PreferenciaServiceError as exc:
            return PreferenciasController._service_error(exc)
        except Exception:
            return PreferenciasController._internal_error()

    @staticmethod
    def actualizar_preferencia(id_preferencia, data):
        try:
            preferencia = PreferenciaService.actualizar_preferencia_turno(
                id_preferencia,
                data,
                current_user.id_usuario,
            )
            return success_response(
                "Preferencia de turno actualizada correctamente",
                preferencia.to_dict(),
                200,
            )
        except PreferenciaServiceError as exc:
            return PreferenciasController._service_error(exc)
        except Exception:
            return PreferenciasController._internal_error()

    @staticmethod
    def desactivar_preferencia(id_preferencia):
        try:
            preferencia = PreferenciaService.desactivar_preferencia_turno(
                id_preferencia,
                current_user.id_usuario,
            )
            return success_response(
                "Preferencia de turno desactivada correctamente",
                preferencia.to_dict(),
                200,
            )
        except PreferenciaServiceError as exc:
            return PreferenciasController._service_error(exc)
        except Exception:
            return PreferenciasController._internal_error()

    @staticmethod
    def activar_preferencia(id_preferencia):
        try:
            preferencia = PreferenciaService.activar_preferencia_turno(
                id_preferencia,
                current_user.id_usuario,
            )
            return success_response(
                "Preferencia de turno activada correctamente",
                preferencia.to_dict(),
                200,
            )
        except PreferenciaServiceError as exc:
            return PreferenciasController._service_error(exc)
        except Exception:
            return PreferenciasController._internal_error()

    @staticmethod
    def _service_error(exc):
        return error_response(exc.message, exc.error_code, exc.status_code)

    @staticmethod
    def _internal_error():
        return error_response(
            "Error interno al procesar la preferencia de turno",
            "INTERNAL_ERROR",
            500,
        )
