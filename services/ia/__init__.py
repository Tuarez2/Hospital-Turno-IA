"""Interfaz publica del modulo de generacion inteligente de horarios."""

__all__ = ["HorarioService", "HorarioServiceError"]


def __getattr__(name):
    if name in __all__:
        from services.ia.horario_service import HorarioService, HorarioServiceError

        exports = {
            "HorarioService": HorarioService,
            "HorarioServiceError": HorarioServiceError,
        }
        return exports[name]
    raise AttributeError(name)
