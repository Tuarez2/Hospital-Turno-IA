"""Controlador HTTP para permisos laborales.

Este módulo pertenece a la capa de controladores. Traduce solicitudes de
permiso, aprobación y rechazo al contrato JSON de la API.
"""

from flask_login import current_user

from services.permiso_service import PermisoService, PermisoServiceError
from utils.response import error_response, success_response


class PermisosController:
    """Adaptador entre rutas de permisos y PermisoService."""

    @staticmethod
    def listar_permisos():
        try:
            permisos = PermisoService.listar_permisos()
            return success_response(
                "Permisos obtenidos correctamente",
                {
                    "permisos": [permiso.to_dict() for permiso in permisos],
                    "total": len(permisos),
                },
                200,
            )
        except PermisoServiceError as exc:
            return PermisosController._service_error(exc)
        except Exception:
            return PermisosController._internal_error()

    @staticmethod
    def obtener_permiso(id_permiso):
        try:
            permiso = PermisoService.obtener_permiso(id_permiso)
            return success_response(
                "Permiso obtenido correctamente",
                permiso.to_dict(),
                200,
            )
        except PermisoServiceError as exc:
            return PermisosController._service_error(exc)
        except Exception:
            return PermisosController._internal_error()

    @staticmethod
    def crear_permiso(data):
        try:
            permiso = PermisoService.crear_permiso(data)
            return success_response(
                "Permiso creado correctamente",
                permiso.to_dict(),
                201,
            )
        except PermisoServiceError as exc:
            return PermisosController._service_error(exc)
        except Exception:
            return PermisosController._internal_error()

    @staticmethod
    def aprobar_permiso(id_permiso, data=None):
        try:
            permiso = PermisoService.aprobar_permiso(
                id_permiso,
                current_user.id_usuario,
                (data or {}).get("observaciones"),
            )
            return success_response(
                "Permiso aprobado correctamente",
                permiso.to_dict(),
                200,
            )
        except PermisoServiceError as exc:
            return PermisosController._service_error(exc)
        except Exception:
            return PermisosController._internal_error()

    @staticmethod
    def rechazar_permiso(id_permiso, data=None):
        try:
            permiso = PermisoService.rechazar_permiso(
                id_permiso,
                current_user.id_usuario,
                (data or {}).get("observaciones"),
            )
            return success_response(
                "Permiso rechazado correctamente",
                permiso.to_dict(),
                200,
            )
        except PermisoServiceError as exc:
            return PermisosController._service_error(exc)
        except Exception:
            return PermisosController._internal_error()

    @staticmethod
    def _service_error(exc):
        return error_response(exc.message, exc.error_code, exc.status_code)

    @staticmethod
    def _internal_error():
        return error_response(
            "Error interno al procesar el permiso",
            "INTERNAL_ERROR",
            500,
        )
