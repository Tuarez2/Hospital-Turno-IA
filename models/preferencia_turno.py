from datetime import datetime

from database.connection import db


class PreferenciaTurno(db.Model):
    __tablename__ = "preferencias_turno"

    id_preferencia = db.Column(db.Integer, primary_key=True, autoincrement=True)
    id_empleado = db.Column(db.Integer, db.ForeignKey("empleados.id_empleado"), nullable=False)
    id_turno = db.Column(db.Integer, db.ForeignKey("turnos.id_turno"), nullable=False)
    nivel_preferencia = db.Column(db.Integer, nullable=False, default=0)
    activo = db.Column(db.Boolean, nullable=False, default=True)
    fecha_creacion = db.Column(db.DateTime, default=datetime.utcnow)
    fecha_actualizacion = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    __table_args__ = (
        db.UniqueConstraint(
            "id_empleado",
            "id_turno",
            name="uq_preferencias_turno_empleado_turno",
        ),
    )

    empleado = db.relationship("Empleado", back_populates="preferencias_turno", lazy=True)
    turno = db.relationship("Turno", back_populates="preferencias_turno", lazy=True)

    def __repr__(self):
        return f"<PreferenciaTurno {self.id_empleado} - Turno {self.id_turno}>"

    def to_dict(self):
        return {
            "id_preferencia": self.id_preferencia,
            "id_empleado": self.id_empleado,
            "id_turno": self.id_turno,
            "nivel_preferencia": self.nivel_preferencia,
            "activo": self.activo,
            "fecha_creacion": (
                self.fecha_creacion.isoformat() if self.fecha_creacion else None
            ),
            "fecha_actualizacion": (
                self.fecha_actualizacion.isoformat()
                if self.fecha_actualizacion
                else None
            ),
        }
