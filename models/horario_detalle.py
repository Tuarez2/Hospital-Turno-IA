from datetime import datetime

from database.connection import db


class HorarioDetalle(db.Model):
    __tablename__ = "horario_detalles"

    id_detalle = db.Column(db.Integer, primary_key=True, autoincrement=True)
    id_horario = db.Column(
        db.Integer,
        db.ForeignKey("horarios.id_horario"),
        nullable=False,
    )
    fecha = db.Column(db.Date, nullable=False)
    id_turno = db.Column(
        db.Integer,
        db.ForeignKey("turnos.id_turno"),
        nullable=False,
    )
    id_empleado = db.Column(
        db.Integer,
        db.ForeignKey("empleados.id_empleado"),
        nullable=False,
    )
    id_cargo = db.Column(
        db.Integer,
        db.ForeignKey("cargos.id_cargo"),
        nullable=False,
    )
    penalizacion = db.Column(db.Integer, default=0)
    observacion = db.Column(db.Text, nullable=True)
    fecha_creacion = db.Column(db.DateTime, default=datetime.utcnow)

    __table_args__ = (
        db.UniqueConstraint(
            "id_horario",
            "fecha",
            "id_turno",
            "id_empleado",
            name="uq_horario_detalles_horario_fecha_turno_empleado",
        ),
    )

    horario = db.relationship("Horario", back_populates="detalles", lazy=True)
    turno = db.relationship("Turno", back_populates="horario_detalles", lazy=True)
    empleado = db.relationship(
        "Empleado",
        back_populates="horario_detalles",
        lazy=True,
    )
    cargo = db.relationship("Cargo", back_populates="horario_detalles", lazy=True)

    def __repr__(self):
        return f"<HorarioDetalle {self.id_horario} - {self.fecha}>"

    def to_dict(self):
        return {
            "id_detalle": self.id_detalle,
            "id_horario": self.id_horario,
            "fecha": self.fecha.isoformat() if self.fecha else None,
            "id_turno": self.id_turno,
            "id_empleado": self.id_empleado,
            "id_cargo": self.id_cargo,
            "penalizacion": self.penalizacion,
            "observacion": self.observacion,
            "fecha_creacion": (
                self.fecha_creacion.isoformat() if self.fecha_creacion else None
            ),
        }
