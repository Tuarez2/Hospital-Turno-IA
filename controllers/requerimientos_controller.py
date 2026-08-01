"""Controlador HTTP para requerimientos de cobertura.

Este módulo pertenece a la capa de controladores. Expone CRUD y resúmenes de
requerimientos usados por planificación e IA.
"""

from flask_login import current_user

from services.requerimiento_service import (
    RequerimientoService,
    RequerimientoServiceError,
)
from utils.response import error_response, success_response


class RequerimientosController:
    """Adaptador entre rutas de requerimientos y RequerimientoService."""

    @staticmethod
    def listar_requerimientos(filtros=None):
        try:
            requerimientos = RequerimientoService.listar_requerimientos(
                filtros or {}
            )
            return success_response(
                "Requerimientos obtenidos correctamente",
                {
                    "requerimientos": [
                        requerimiento.to_dict()
                        for requerimiento in requerimientos
                    ],
                    "total": len(requerimientos),
                },
                200,
            )
        except RequerimientoServiceError as exc:
            return RequerimientosController._service_error(exc)
        except Exception:
            return RequerimientosController._internal_error()

    @staticmethod
    def resumen_requerimientos(filtros=None):
        try:
            return success_response(
                "Resumen de requerimientos obtenido correctamente",
                RequerimientoService.resumen_requerimientos(filtros or {}),
                200,
            )
        except RequerimientoServiceError as exc:
            return RequerimientosController._service_error(exc)
        except Exception:
            return RequerimientosController._internal_error()

    @staticmethod
    def obtener_requerimiento(id_requerimiento):
        try:
            requerimiento = (
                RequerimientoService.obtener_requerimiento_por_id(
                    id_requerimiento
                )
            )
            return success_response(
                "Requerimiento obtenido correctamente",
                requerimiento.to_dict(),
                200,
            )
        except RequerimientoServiceError as exc:
            return RequerimientosController._service_error(exc)
        except Exception:
            return RequerimientosController._internal_error()

    @staticmethod
    def crear_requerimiento(data):
        try:
            requerimiento = RequerimientoService.crear_requerimiento(
                data,
                current_user.id_usuario,
            )
            return success_response(
                "Requerimiento creado correctamente",
                requerimiento.to_dict(),
                201,
            )
        except RequerimientoServiceError as exc:
            return RequerimientosController._service_error(exc)
        except Exception:
            return RequerimientosController._internal_error()

    @staticmethod
    def actualizar_requerimiento(id_requerimiento, data):
        try:
            requerimiento = RequerimientoService.actualizar_requerimiento(
                id_requerimiento,
                data,
                current_user.id_usuario,
            )
            return success_response(
                "Requerimiento actualizado correctamente",
                requerimiento.to_dict(),
                200,
            )
        except RequerimientoServiceError as exc:
            return RequerimientosController._service_error(exc)
        except Exception:
            return RequerimientosController._internal_error()

    @staticmethod
    def desactivar_requerimiento(id_requerimiento):
        try:
            requerimiento = RequerimientoService.desactivar_requerimiento(
                id_requerimiento,
                current_user.id_usuario,
            )
            return success_response(
                "Requerimiento desactivado correctamente",
                requerimiento.to_dict(),
                200,
            )
        except RequerimientoServiceError as exc:
            return RequerimientosController._service_error(exc)
        except Exception:
            return RequerimientosController._internal_error()

    @staticmethod
    def activar_requerimiento(id_requerimiento):
        try:
            requerimiento = RequerimientoService.activar_requerimiento(
                id_requerimiento,
                current_user.id_usuario,
            )
            return success_response(
                "Requerimiento activado correctamente",
                requerimiento.to_dict(),
                200,
            )
        except RequerimientoServiceError as exc:
            return RequerimientosController._service_error(exc)
        except Exception:
            return RequerimientosController._internal_error()

    @staticmethod
    def _service_error(exc):
        return error_response(exc.message, exc.error_code, exc.status_code)

    @staticmethod
    def _internal_error():
        return error_response(
            "Error interno al procesar el requerimiento",
            "INTERNAL_ERROR",
            500,
        )
