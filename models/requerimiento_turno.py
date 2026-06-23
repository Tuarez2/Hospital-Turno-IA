from datetime import datetime

from database.connection import db


class RequerimientoTurno(db.Model):
    __tablename__ = "requerimientos_turno"

    id_requerimiento = db.Column(db.Integer, primary_key=True, autoincrement=True)
    fecha = db.Column(db.Date, nullable=False)
    id_turno = db.Column(db.Integer, db.ForeignKey("turnos.id_turno"), nullable=False)
    id_cargo = db.Column(db.Integer, db.ForeignKey("cargos.id_cargo"), nullable=False)
    cantidad_requerida = db.Column(db.Integer, nullable=False)
    activo = db.Column(db.Boolean, nullable=False, default=True)
    fecha_creacion = db.Column(db.DateTime, default=datetime.utcnow)
    fecha_actualizacion = db.Column(
        db.DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
    )

    __table_args__ = (
        db.UniqueConstraint(
            "fecha",
            "id_turno",
            "id_cargo",
            name="uq_requerimientos_turno_fecha_turno_cargo",
        ),
    )

    turno = db.relationship("Turno", back_populates="requerimientos_turno", lazy=True)
    cargo = db.relationship("Cargo", back_populates="requerimientos_turno", lazy=True)

    def __repr__(self):
        return f"<RequerimientoTurno Turno {self.id_turno} - Cargo {self.id_cargo}>"

    def to_dict(self):
        return {
            "id_requerimiento": self.id_requerimiento,
            "fecha": self.fecha.isoformat() if self.fecha else None,
            "id_turno": self.id_turno,
            "id_cargo": self.id_cargo,
            "cantidad_requerida": self.cantidad_requerida,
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
