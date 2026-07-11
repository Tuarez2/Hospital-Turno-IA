from database.connection import db
from models.horario import Horario


class HorarioBorradorService:
    @staticmethod
    def guardar_borrador(id_horario):
        horario = db.session.get(Horario, id_horario)
        if horario is None:
            return None
        horario.estado = "BORRADOR"
        horario.activo = True
        db.session.commit()
        return horario

    @staticmethod
    def descartar(id_horario):
        horario = db.session.get(Horario, id_horario)
        if horario is None:
            return None
        horario.activo = False
        horario.estado = "CANCELADO"
        db.session.commit()
        return horario
