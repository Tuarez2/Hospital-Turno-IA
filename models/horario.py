from datetime import datetime

from database.connection import db


class Horario(db.Model):
    __tablename__ = "horarios"

    id_horario = db.Column(db.Integer, primary_key=True, autoincrement=True)
    fecha_inicio = db.Column(db.Date, nullable=False)
    fecha_fin = db.Column(db.Date, nullable=False)
    estado = db.Column(db.String(30), nullable=False, default="generado")
    fitness_score = db.Column(db.Numeric(10, 2), nullable=True)
    total_penalizaciones = db.Column(db.Integer, nullable=True)
    observaciones = db.Column(db.Text, nullable=True)
    creado_por = db.Column(
        db.Integer,
        db.ForeignKey("usuarios.id_usuario"),
        nullable=True,
    )
    fecha_creacion = db.Column(db.DateTime, default=datetime.utcnow)
    fecha_actualizacion = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    detalles = db.relationship(
        "HorarioDetalle",
        back_populates="horario",
        lazy=True,
    )
    creador = db.relationship(
        "Usuario",
        foreign_keys=[creado_por],
        back_populates="horarios_creados",
        lazy=True,
    )

    def __repr__(self):
        return f"<Horario {self.fecha_inicio} - {self.fecha_fin}>"

    def to_dict(self):
        return {
            "id_horario": self.id_horario,
            "fecha_inicio": (
                self.fecha_inicio.isoformat() if self.fecha_inicio else None
            ),
            "fecha_fin": self.fecha_fin.isoformat() if self.fecha_fin else None,
            "estado": self.estado,
            "fitness_score": (
                float(self.fitness_score) if self.fitness_score is not None else None
            ),
            "total_penalizaciones": self.total_penalizaciones,
            "observaciones": self.observaciones,
            "creado_por": self.creado_por,
            "fecha_creacion": (
                self.fecha_creacion.isoformat() if self.fecha_creacion else None
            ),
            "fecha_actualizacion": (
                self.fecha_actualizacion.isoformat()
                if self.fecha_actualizacion
                else None
            ),
        }
