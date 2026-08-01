"""Controlador HTTP para el dashboard administrativo.

Este módulo pertenece a la capa de controladores. Expone el resumen operativo
calculado por DashboardService y normaliza errores de fecha.
"""

from flask import request

from services.dashboard_service import DashboardService
from utils.response import error_response, success_response


class DashboardController:
    """Adaptador entre la ruta de dashboard y sus métricas de servicio."""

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
