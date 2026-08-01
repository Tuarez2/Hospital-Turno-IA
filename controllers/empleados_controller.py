"""Controlador HTTP para empleados.

Este módulo pertenece a la capa de controladores. Maneja respuestas para ficha
laboral, registro completo y administración de acceso asociado.
"""

from flask_login import current_user

from services.empleado_service import EmpleadoService, EmpleadoServiceError
from utils.response import error_response, success_response


class EmpleadosController:
    """Adaptador entre rutas de empleados y EmpleadoService."""

    @staticmethod
    def list_empleados(activo=True):
        try:
            empleados = EmpleadoService.list_empleados(activo)
            return success_response(
                "Empleados obtenidos correctamente",
                {
                    "empleados": [empleado.to_dict() for empleado in empleados],
                    "total": len(empleados),
                },
                200,
            )
        except EmpleadoServiceError as exc:
            return EmpleadosController._service_error(exc)
        except Exception:
            return EmpleadosController._internal_error()

    @staticmethod
    def get_empleado(id_empleado):
        try:
            empleado = EmpleadoService.get_empleado_by_id(id_empleado)
            return success_response(
                "Empleado obtenido correctamente",
                empleado.to_dict(),
                200,
            )
        except EmpleadoServiceError as exc:
            return EmpleadosController._service_error(exc)
        except Exception:
            return EmpleadosController._internal_error()

    @staticmethod
    def create_empleado(data):
        try:
            empleado = EmpleadoService.create_empleado(
                data, current_user.id_usuario
            )
            return success_response(
                "Empleado creado correctamente",
                empleado.to_dict(),
                201,
            )
        except EmpleadoServiceError as exc:
            return EmpleadosController._service_error(exc)
        except Exception:
            return EmpleadosController._internal_error()

    @staticmethod
    def registrar_empleado_completo(data):
        try:
            empleado = EmpleadoService.registrar_empleado_completo(
                data, current_user.id_usuario
            )
            return success_response(
                "Empleado y usuario creados correctamente",
                empleado.to_dict(),
                201,
            )
        except EmpleadoServiceError as exc:
            return EmpleadosController._service_error(exc)
        except Exception:
            return EmpleadosController._internal_error()

    @staticmethod
    def update_empleado(id_empleado, data):
        try:
            empleado = EmpleadoService.update_empleado(
                id_empleado, data, current_user.id_usuario
            )
            return success_response(
                "Empleado actualizado correctamente",
                empleado.to_dict(),
                200,
            )
        except EmpleadoServiceError as exc:
            return EmpleadosController._service_error(exc)
        except Exception:
            return EmpleadosController._internal_error()

    @staticmethod
    def change_status(id_empleado, data):
        try:
            if "activo" not in data:
                raise EmpleadoServiceError(
                    "El campo activo es obligatorio",
                    "MISSING_FIELDS",
                    400,
                )
            if set(data) - {"activo"}:
                raise EmpleadoServiceError(
                    "Solo se permite modificar el campo activo",
                    "INVALID_FIELDS",
                    400,
                )
            empleado = EmpleadoService.change_status(
                id_empleado,
                data["activo"],
                current_user.id_usuario,
            )
            return success_response(
                "Estado del empleado actualizado correctamente",
                empleado.to_dict(),
                200,
            )
        except EmpleadoServiceError as exc:
            return EmpleadosController._service_error(exc)
        except Exception:
            return EmpleadosController._internal_error()

    @staticmethod
    def deactivate_empleado(id_empleado):
        try:
            empleado = EmpleadoService.deactivate_empleado(
                id_empleado,
                current_user.id_usuario,
            )
            return success_response(
                "Empleado desactivado correctamente",
                empleado.to_dict(),
                200,
            )
        except EmpleadoServiceError as exc:
            return EmpleadosController._service_error(exc)
        except Exception:
            return EmpleadosController._internal_error()

    @staticmethod
    def change_user_access(id_empleado, data):
        try:
            if "activo" not in data:
                raise EmpleadoServiceError(
                    "El campo activo es obligatorio",
                    "MISSING_FIELDS",
                    400,
                )
            if set(data) - {"activo"}:
                raise EmpleadoServiceError(
                    "Solo se permite modificar el campo activo",
                    "INVALID_FIELDS",
                    400,
                )
            empleado = EmpleadoService.change_user_access(
                id_empleado,
                data["activo"],
                current_user.id_usuario,
            )
            return success_response(
                "Acceso de usuario actualizado correctamente",
                empleado.to_dict(),
                200,
            )
        except EmpleadoServiceError as exc:
            return EmpleadosController._service_error(exc)
        except Exception:
            return EmpleadosController._internal_error()

    @staticmethod
    def reset_user_password(id_empleado, data):
        try:
            empleado = EmpleadoService.reset_user_password(
                id_empleado,
                data,
                current_user.id_usuario,
            )
            return success_response(
                "Contraseña del usuario actualizada correctamente",
                empleado.to_dict(),
                200,
            )
        except EmpleadoServiceError as exc:
            return EmpleadosController._service_error(exc)
        except Exception:
            return EmpleadosController._internal_error()

    @staticmethod
    def _service_error(exc):
        return error_response(exc.message, exc.error_code, exc.status_code)

    @staticmethod
    def _internal_error():
        return error_response(
            "Error interno al procesar el empleado",
            "INTERNAL_ERROR",
            500,
        )
