"""Controlador HTTP para cargos.

Este módulo pertenece a la capa de controladores. Convierte operaciones de
CargoService en respuestas JSON y asocia auditoría al usuario autenticado.
"""

from flask_login import current_user

from services.cargo_service import CargoService, CargoServiceError
from utils.response import error_response, success_response


class CargosController:
    """Adaptador entre rutas de cargos y el servicio de negocio."""

    @staticmethod
    def list_cargos(activo=True):
        try:
            cargos = CargoService.list_cargos(activo)
            return success_response(
                "Cargos obtenidos correctamente",
                {
                    "cargos": [cargo.to_dict() for cargo in cargos],
                    "total": len(cargos),
                },
                200,
            )
        except CargoServiceError as exc:
            return CargosController._service_error(exc)
        except Exception:
            return CargosController._internal_error()

    @staticmethod
    def get_cargo(id_cargo):
        try:
            cargo = CargoService.get_cargo_by_id(id_cargo)
            return success_response(
                "Cargo obtenido correctamente",
                cargo.to_dict(),
                200,
            )
        except CargoServiceError as exc:
            return CargosController._service_error(exc)
        except Exception:
            return CargosController._internal_error()

    @staticmethod
    def create_cargo(data):
        try:
            cargo = CargoService.create_cargo(
                data,
                current_user.id_usuario,
            )
            return success_response(
                "Cargo creado correctamente",
                cargo.to_dict(),
                201,
            )
        except CargoServiceError as exc:
            return CargosController._service_error(exc)
        except Exception:
            return CargosController._internal_error()

    @staticmethod
    def update_cargo(id_cargo, data):
        try:
            cargo = CargoService.update_cargo(
                id_cargo,
                data,
                current_user.id_usuario,
            )
            return success_response(
                "Cargo actualizado correctamente",
                cargo.to_dict(),
                200,
            )
        except CargoServiceError as exc:
            return CargosController._service_error(exc)
        except Exception:
            return CargosController._internal_error()

    @staticmethod
    def change_status(id_cargo, data):
        try:
            if "activo" not in data:
                raise CargoServiceError(
                    "El campo activo es obligatorio",
                    "MISSING_FIELDS",
                    400,
                )
            if set(data) - {"activo"}:
                raise CargoServiceError(
                    "Solo se permite modificar el campo activo",
                    "INVALID_FIELDS",
                    400,
                )

            cargo = CargoService.change_status(
                id_cargo,
                data["activo"],
                current_user.id_usuario,
            )
            return success_response(
                "Estado del cargo actualizado correctamente",
                cargo.to_dict(),
                200,
            )
        except CargoServiceError as exc:
            return CargosController._service_error(exc)
        except Exception:
            return CargosController._internal_error()

    @staticmethod
    def deactivate_cargo(id_cargo):
        try:
            cargo = CargoService.deactivate_cargo(
                id_cargo,
                current_user.id_usuario,
            )
            return success_response(
                "Cargo desactivado correctamente",
                cargo.to_dict(),
                200,
            )
        except CargoServiceError as exc:
            return CargosController._service_error(exc)
        except Exception:
            return CargosController._internal_error()

    @staticmethod
    def _service_error(exc):
        return error_response(exc.message, exc.error_code, exc.status_code)

    @staticmethod
    def _internal_error():
        return error_response(
            "Error interno al procesar el cargo",
            "INTERNAL_ERROR",
            500,
        )
