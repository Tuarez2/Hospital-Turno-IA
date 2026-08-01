"""Servicios mínimos para estado de borradores de horario.

Este módulo pertenece a la capa de servicios. Encapsula transiciones simples de
guardar y descartar propuestas sin pasar por toda la lógica de HorarioService.
"""

from database.connection import db
from models.horario import Horario


class HorarioBorradorService:
    """Operaciones directas sobre el estado de borrador de un horario."""

    @staticmethod
    def guardar_borrador(id_horario):
        """Marca un horario existente como borrador activo."""

        horario = db.session.get(Horario, id_horario)
        if horario is None:
            return None
        horario.estado = "BORRADOR"
        horario.activo = True
        db.session.commit()
        return horario

    @staticmethod
    def descartar(id_horario):
        """Cancela lógicamente un borrador para liberar su área y rango."""

        horario = db.session.get(Horario, id_horario)
        if horario is None:
            return None
        horario.activo = False
        horario.estado = "CANCELADO"
        db.session.commit()
        return horario
