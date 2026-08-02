"""Delegador de operaciones de borrador sobre la lógica común de horarios."""

from services.horario_service import HorarioService


class HorarioBorradorService:
    """Mantiene el contrato actual delegando al servicio común de horarios."""

    @staticmethod
    def guardar_borrador(id_horario, actor_id=None):
        """Marca un horario como borrador usando validaciones de negocio."""

        return HorarioService.guardar_borrador(id_horario, actor_id)

    @staticmethod
    def descartar(id_horario, actor_id=None):
        """Descarta un borrador o generación usando validaciones comunes."""

        return HorarioService.descartar_horario(id_horario, actor_id)
