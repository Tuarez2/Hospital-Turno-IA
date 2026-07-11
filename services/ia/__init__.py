"""Interfaz publica del modulo de generacion inteligente de horarios."""

__all__ = ["HorarioIAService", "HorarioIAServiceError"]


def __getattr__(name):
    if name == "HorarioIAService":
        from services.ia.horario_ia_service import HorarioIAService

        return HorarioIAService
    if name == "HorarioIAServiceError":
        from services.ia.excepciones import HorarioIAServiceError

        return HorarioIAServiceError
    raise AttributeError(name)
