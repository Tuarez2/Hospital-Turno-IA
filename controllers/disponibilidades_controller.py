"""Controlador HTTP para disponibilidades.

Este módulo pertenece a la capa de controladores. Entrega CRUD de disponibilidad
administrativa con respuestas JSON uniformes.
"""

from flask_login import current_user

from services.disponibilidad_service import (
    DisponibilidadService,
    DisponibilidadServiceError,
)
from utils.response import error_response, success_response


class DisponibilidadesController:
    """Adaptador entre rutas de disponibilidad y el servicio de negocio."""

    @staticmethod
    def listar_disponibilidades(filtros=None):
        try:
            disponibilidades = DisponibilidadService.listar_disponibilidades(
                filtros or {}
            )
            return success_response(
                "Disponibilidades obtenidas correctamente",
                {
                    "disponibilidades": [
                        disponibilidad.to_dict()
                        for disponibilidad in disponibilidades
                    ],
                    "total": len(disponibilidades),
                },
                200,
            )
        except DisponibilidadServiceError as exc:
            return DisponibilidadesController._service_error(exc)
        except Exception:
            return DisponibilidadesController._internal_error()

    @staticmethod
    def obtener_disponibilidad(id_disponibilidad):
        try:
            disponibilidad = (
                DisponibilidadService.obtener_disponibilidad_por_id(
                    id_disponibilidad
                )
            )
            return success_response(
                "Disponibilidad obtenida correctamente",
                disponibilidad.to_dict(),
                200,
            )
        except DisponibilidadServiceError as exc:
            return DisponibilidadesController._service_error(exc)
        except Exception:
            return DisponibilidadesController._internal_error()

    @staticmethod
    def crear_disponibilidad(data):
        try:
            disponibilidad = DisponibilidadService.crear_disponibilidad(
                data,
                current_user.id_usuario,
            )
            return success_response(
                "Disponibilidad creada correctamente",
                disponibilidad.to_dict(),
                201,
            )
        except DisponibilidadServiceError as exc:
            return DisponibilidadesController._service_error(exc)
        except Exception:
            return DisponibilidadesController._internal_error()

    @staticmethod
    def actualizar_disponibilidad(id_disponibilidad, data):
        try:
            disponibilidad = DisponibilidadService.actualizar_disponibilidad(
                id_disponibilidad,
                data,
                current_user.id_usuario,
            )
            return success_response(
                "Disponibilidad actualizada correctamente",
                disponibilidad.to_dict(),
                200,
            )
        except DisponibilidadServiceError as exc:
            return DisponibilidadesController._service_error(exc)
        except Exception:
            return DisponibilidadesController._internal_error()

    @staticmethod
    def eliminar_disponibilidad(id_disponibilidad):
        try:
            disponibilidad = DisponibilidadService.eliminar_disponibilidad(
                id_disponibilidad
            )
            return success_response(
                "Disponibilidad eliminada correctamente",
                disponibilidad.to_dict(),
                200,
            )
        except DisponibilidadServiceError as exc:
            return DisponibilidadesController._service_error(exc)
        except Exception:
            return DisponibilidadesController._internal_error()

    @staticmethod
    def _service_error(exc):
        return error_response(exc.message, exc.error_code, exc.status_code)

    @staticmethod
    def _internal_error():
        return error_response(
            "Error interno al procesar la disponibilidad",
            "INTERNAL_ERROR",
            500,
        )
