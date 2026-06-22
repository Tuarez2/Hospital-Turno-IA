from datetime import datetime, timezone

from database.connection import db


def utc_now():
    """Retorna UTC sin zona para mantener compatibilidad con DateTime actual."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Cargo(db.Model):
    __tablename__ = "cargos"

    id_cargo = db.Column(db.Integer, primary_key=True, autoincrement=True)
    nombre = db.Column(db.String(100), unique=True, nullable=False)
    descripcion = db.Column(db.Text, nullable=True)
    activo = db.Column(db.Boolean, nullable=False, default=True)
    fecha_creacion = db.Column(db.DateTime, nullable=True, default=utc_now)
    fecha_actualizacion = db.Column(
        db.DateTime,
        nullable=True,
        default=utc_now,
        onupdate=utc_now,
    )

    empleados = db.relationship("Empleado", back_populates="cargo", lazy=True)
    requerimientos_turno = db.relationship(
        "RequerimientoTurno",
        back_populates="cargo",
        lazy=True
    )

    def __repr__(self):
        return f"<Cargo {self.nombre}>"

    def to_dict(self):
        return {
            "id_cargo": self.id_cargo,
            "nombre": self.nombre,
            "descripcion": self.descripcion,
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
