"""Interfaz pública del módulo de generación inteligente de horarios.

Este módulo pertenece a la capa de IA. Expone importación diferida para evitar
ciclos al cargar servicios y modelos durante el arranque de Flask.
"""

__all__ = ["HorarioIAService", "HorarioIAServiceError"]


def __getattr__(name):
    """Carga clases públicas bajo demanda para reducir dependencias circulares."""

    if name == "HorarioIAService":
        from services.ia.horario_ia_service import HorarioIAService

        return HorarioIAService
    if name == "HorarioIAServiceError":
        from services.ia.excepciones import HorarioIAServiceError

        return HorarioIAServiceError
    raise AttributeError(name)
