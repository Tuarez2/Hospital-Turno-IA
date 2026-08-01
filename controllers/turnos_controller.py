"""Controlador HTTP para turnos.

Este módulo pertenece a la capa de controladores. Expone el catálogo de turnos
y sus cambios de estado.
"""

from flask_login import current_user

from services.turno_service import TurnoService, TurnoServiceError
from utils.response import error_response, success_response


class TurnosController:
    """Adaptador entre rutas de turnos y TurnoService."""

    @staticmethod
    def list_turnos(activo=True):
        try:
            turnos = TurnoService.list_turnos(activo)
            return success_response(
                "Turnos obtenidos correctamente",
                {
                    "turnos": [turno.to_dict() for turno in turnos],
                    "total": len(turnos),
                },
                200,
            )
        except TurnoServiceError as exc:
            return TurnosController._service_error(exc)
        except Exception:
            return TurnosController._internal_error()

    @staticmethod
    def get_turno(id_turno):
        try:
            turno = TurnoService.get_turno_by_id(id_turno)
            return success_response(
                "Turno obtenido correctamente",
                turno.to_dict(),
                200,
            )
        except TurnoServiceError as exc:
            return TurnosController._service_error(exc)
        except Exception:
            return TurnosController._internal_error()

    @staticmethod
    def create_turno(data):
        try:
            turno = TurnoService.create_turno(
                data, current_user.id_usuario
            )
            return success_response(
                "Turno creado correctamente",
                turno.to_dict(),
                201,
            )
        except TurnoServiceError as exc:
            return TurnosController._service_error(exc)
        except Exception:
            return TurnosController._internal_error()

    @staticmethod
    def update_turno(id_turno, data):
        try:
            turno = TurnoService.update_turno(
                id_turno, data, current_user.id_usuario
            )
            return success_response(
                "Turno actualizado correctamente",
                turno.to_dict(),
                200,
            )
        except TurnoServiceError as exc:
            return TurnosController._service_error(exc)
        except Exception:
            return TurnosController._internal_error()

    @staticmethod
    def change_status(id_turno, data):
        try:
            if "activo" not in data:
                raise TurnoServiceError(
                    "El campo activo es obligatorio",
                    "MISSING_FIELDS",
                    400,
                )
            if set(data) - {"activo"}:
                raise TurnoServiceError(
                    "Solo se permite modificar el campo activo",
                    "INVALID_FIELDS",
                    400,
                )
            turno = TurnoService.change_status(
                id_turno,
                data["activo"],
                current_user.id_usuario,
            )
            return success_response(
                "Estado del turno actualizado correctamente",
                turno.to_dict(),
                200,
            )
        except TurnoServiceError as exc:
            return TurnosController._service_error(exc)
        except Exception:
            return TurnosController._internal_error()

    @staticmethod
    def deactivate_turno(id_turno):
        try:
            turno = TurnoService.deactivate_turno(
                id_turno, current_user.id_usuario
            )
            return success_response(
                "Turno desactivado correctamente",
                turno.to_dict(),
                200,
            )
        except TurnoServiceError as exc:
            return TurnosController._service_error(exc)
        except Exception:
            return TurnosController._internal_error()

    @staticmethod
    def _service_error(exc):
        return error_response(exc.message, exc.error_code, exc.status_code)

    @staticmethod
    def _internal_error():
        return error_response(
            "Error interno al procesar el turno",
            "INTERNAL_ERROR",
            500,
        )
