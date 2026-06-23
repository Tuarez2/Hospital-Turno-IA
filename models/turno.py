from datetime import datetime

from database.connection import db


class Turno(db.Model):
    __tablename__ = "turnos"

    id_turno = db.Column(db.Integer, primary_key=True, autoincrement=True)
    nombre = db.Column(db.String(50), unique=True, nullable=False)
    hora_inicio = db.Column(db.Time, nullable=False)
    hora_fin = db.Column(db.Time, nullable=False)
    duracion_horas = db.Column(db.Numeric(4, 2), nullable=False)
    cruza_medianoche = db.Column(db.Boolean, nullable=False, default=False)
    activo = db.Column(db.Boolean, nullable=False, default=True)
    creado_por = db.Column(
        db.Integer,
        db.ForeignKey("usuarios.id_usuario"),
        nullable=True,
    )
    actualizado_por = db.Column(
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

    disponibilidades = db.relationship("Disponibilidad", back_populates="turno", lazy=True)
    preferencias_turno = db.relationship("PreferenciaTurno", back_populates="turno", lazy=True)
    requerimientos_turno = db.relationship("RequerimientoTurno", back_populates="turno", lazy=True)
    horario_detalles = db.relationship("HorarioDetalle", back_populates="turno", lazy=True)
    creador = db.relationship(
        "Usuario",
        foreign_keys=[creado_por],
        back_populates="turnos_creados",
        lazy=True,
    )
    actualizador = db.relationship(
        "Usuario",
        foreign_keys=[actualizado_por],
        back_populates="turnos_actualizados",
        lazy=True,
    )

    def __repr__(self):
        return f"<Turno {self.nombre}>"

    def to_dict(self):
        return {
            "id_turno": self.id_turno,
            "nombre": self.nombre,
            "hora_inicio": self.hora_inicio.isoformat() if self.hora_inicio else None,
            "hora_fin": self.hora_fin.isoformat() if self.hora_fin else None,
            "duracion_horas": (
                float(self.duracion_horas) if self.duracion_horas is not None else None
            ),
            "cruza_medianoche": self.cruza_medianoche,
            "activo": self.activo,
            "creado_por": self.creado_por,
            "actualizado_por": self.actualizado_por,
            "fecha_creacion": (
                self.fecha_creacion.isoformat() if self.fecha_creacion else None
            ),
            "fecha_actualizacion": (
                self.fecha_actualizacion.isoformat()
                if self.fecha_actualizacion
                else None
            ),
        }
