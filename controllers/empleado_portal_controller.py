"""Controlador HTTP del portal de empleado.

Este módulo pertenece a la capa de controladores. Expone perfil, horario,
permisos y cambio de contraseña del usuario autenticado.
"""

from flask_login import current_user

from services.empleado_portal_service import (
    EmpleadoPortalService,
    EmpleadoPortalServiceError,
)
from services.permiso_service import PermisoServiceError
from utils.response import error_response, success_response


class EmpleadoPortalController:
    """Adaptador entre rutas del portal y EmpleadoPortalService."""

    @staticmethod
    def mi_horario():
        try:
            return success_response(
                "Horario del empleado obtenido correctamente",
                EmpleadoPortalService.mi_horario(current_user),
                200,
            )
        except EmpleadoPortalServiceError as exc:
            return error_response(exc.message, exc.error_code, exc.status_code)
        except Exception:
            return error_response(
                "Error interno al obtener el horario del empleado",
                "INTERNAL_ERROR",
                500,
            )

    @staticmethod
    def mi_perfil():
        try:
            return success_response(
                "Perfil del empleado obtenido correctamente",
                EmpleadoPortalService.perfil(current_user),
                200,
            )
        except EmpleadoPortalServiceError as exc:
            return error_response(exc.message, exc.error_code, exc.status_code)
        except Exception:
            return error_response(
                "Error interno al obtener el perfil del empleado",
                "INTERNAL_ERROR",
                500,
            )

    @staticmethod
    def mis_permisos():
        try:
            return success_response(
                "Permisos del empleado obtenidos correctamente",
                EmpleadoPortalService.mis_permisos(current_user),
                200,
            )
        except EmpleadoPortalServiceError as exc:
            return error_response(exc.message, exc.error_code, exc.status_code)
        except Exception:
            return error_response(
                "Error interno al obtener los permisos del empleado",
                "INTERNAL_ERROR",
                500,
            )

    @staticmethod
    def solicitar_permiso(data):
        try:
            return success_response(
                "Solicitud de permiso enviada para revisión.",
                EmpleadoPortalService.solicitar_permiso(current_user, data),
                201,
            )
        except EmpleadoPortalServiceError as exc:
            return error_response(exc.message, exc.error_code, exc.status_code)
        except PermisoServiceError as exc:
            return error_response(exc.message, exc.error_code, exc.status_code)
        except Exception:
            return error_response(
                "Error interno al registrar la solicitud de permiso",
                "INTERNAL_ERROR",
                500,
            )

    @staticmethod
    def cambiar_password(data):
        try:
            return success_response(
                "Contraseña actualizada correctamente",
                EmpleadoPortalService.cambiar_password(current_user, data),
                200,
            )
        except EmpleadoPortalServiceError as exc:
            return error_response(exc.message, exc.error_code, exc.status_code)
        except Exception:
            return error_response(
                "Error interno al cambiar la contraseña",
                "INTERNAL_ERROR",
                500,
            )
