from flask import request
from flask_login import current_user

from services.dashboard_service import DashboardService, GeneradorIaService
from services.ia.horario_ia_service import HorarioIaServiceError
from utils.response import error_response, success_response


class DashboardController:
    @staticmethod
    def resumen():
        try:
            return success_response(
                "Resumen obtenido correctamente",
                DashboardService.resumen(request.args.get("fecha")),
                200,
            )
        except ValueError:
            return error_response(
                "La fecha debe usar el formato YYYY-MM-DD",
                "INVALID_DATE",
                400,
            )
        except Exception:
            return error_response(
                "Error interno al obtener el resumen",
                "INTERNAL_ERROR",
                500,
            )


class GeneradorIaController:
    @staticmethod
    def datos_base():
        try:
            return success_response(
                "Datos base obtenidos correctamente",
                GeneradorIaService.datos_base(),
                200,
            )
        except Exception:
            return error_response(
                "Error interno al obtener datos base",
                "INTERNAL_ERROR",
                500,
            )

    @staticmethod
    def generar_borrador(data):
        try:
            return success_response(
                "Borrador generado correctamente",
                GeneradorIaService.generar_borrador(
                    data,
                    current_user.id_usuario,
                ),
                201,
            )
        except HorarioIaServiceError as exc:
            return error_response(
                exc.message, exc.error_code, exc.status_code, exc.data
            )
        except Exception:
            return error_response(
                "Error interno al generar borrador",
                "INTERNAL_ERROR",
                500,
            )
