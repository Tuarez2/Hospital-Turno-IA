from database.connection import db


class Turno(db.Model):
    __tablename__ = "turnos"

    id_turno = db.Column(db.Integer, primary_key=True, autoincrement=True)
    nombre = db.Column(db.String(50), nullable=False)
    hora_inicio = db.Column(db.Time, nullable=False)
    hora_fin = db.Column(db.Time, nullable=False)
    color = db.Column(db.String(20), nullable=True)
    activo = db.Column(db.Boolean, nullable=False, default=True)
    fecha_creacion = db.Column(db.DateTime, nullable=True)
    fecha_actualizacion = db.Column(db.DateTime, nullable=True)

    preferencias_turno = db.relationship("PreferenciaTurno", back_populates="turno", lazy=True)
    requerimientos_turno = db.relationship("RequerimientoTurno", back_populates="turno", lazy=True)
    horarios = db.relationship("Horario", back_populates="turno", lazy=True)

    def __repr__(self):
        return f"<Turno {self.nombre}>"
