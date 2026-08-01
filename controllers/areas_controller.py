"""Controlador HTTP para áreas.

Este módulo pertenece a la capa de controladores. Traduce resultados y errores
de AreaService al contrato JSON estándar usado por las rutas.
"""

from services.area_service import AreaService, AreaServiceError
from utils.response import error_response, success_response


class AreasController:
    """Adaptador entre rutas de áreas y el servicio de negocio."""

    @staticmethod
    def list_areas(incluir_inactivos=False):
        try:
            areas = AreaService.list_areas(incluir_inactivos)
            return success_response(
                "Áreas obtenidas correctamente",
                {
                    "areas": [area.to_dict() for area in areas],
                    "total": len(areas),
                },
                200,
            )
        except AreaServiceError as exc:
            return AreasController._service_error(exc)
        except Exception:
            return AreasController._internal_error()

    @staticmethod
    def get_area(id_area):
        try:
            area = AreaService.get_area_by_id(id_area)
            return success_response(
                "Área obtenida correctamente",
                area.to_dict(),
                200,
            )
        except AreaServiceError as exc:
            return AreasController._service_error(exc)
        except Exception:
            return AreasController._internal_error()

    @staticmethod
    def create_area(data):
        try:
            area = AreaService.create_area(data)
            return success_response(
                "Área creada correctamente",
                area.to_dict(),
                201,
            )
        except AreaServiceError as exc:
            return AreasController._service_error(exc)
        except Exception:
            return AreasController._internal_error()

    @staticmethod
    def update_area(id_area, data):
        try:
            area = AreaService.update_area(id_area, data)
            return success_response(
                "Área actualizada correctamente",
                area.to_dict(),
                200,
            )
        except AreaServiceError as exc:
            return AreasController._service_error(exc)
        except Exception:
            return AreasController._internal_error()

    @staticmethod
    def deactivate_area(id_area):
        try:
            area = AreaService.deactivate_area(id_area)
            return success_response(
                "Área desactivada correctamente",
                area.to_dict(),
                200,
            )
        except AreaServiceError as exc:
            return AreasController._service_error(exc)
        except Exception:
            return AreasController._internal_error()

    @staticmethod
    def activate_area(id_area):
        try:
            area = AreaService.activate_area(id_area)
            return success_response(
                "Área activada correctamente",
                area.to_dict(),
                200,
            )
        except AreaServiceError as exc:
            return AreasController._service_error(exc)
        except Exception:
            return AreasController._internal_error()

    @staticmethod
    def _service_error(exc):
        return error_response(exc.message, exc.error_code, exc.status_code)

    @staticmethod
    def _internal_error():
        return error_response(
            "Error interno al procesar el área",
            "INTERNAL_ERROR",
            500,
        )
