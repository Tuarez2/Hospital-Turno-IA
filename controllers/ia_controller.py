from services.ia.genetic_scheduler import (
    GeneticSchedulerService,
    GeneticSchedulerServiceError,
)
from utils.response import error_response, success_response


class IaController:
    @staticmethod
    def generar_horario(data):
        try:
            service = GeneticSchedulerService.desde_request(data)
            resultado = service.ejecutar()
            return success_response(
                "Horario generado correctamente",
                resultado,
                200,
            )
        except GeneticSchedulerServiceError as exc:
            return error_response(exc.message, exc.error_code, exc.status_code)
        except Exception:
            return error_response(
                "Error interno al generar horario con IA",
                "INTERNAL_ERROR",
                500,
            )
