"""Modelo de áreas operativas del hospital.

Este módulo pertenece a la capa de datos. Define las unidades físicas o
funcionales donde se organizan empleados, requerimientos y horarios.
"""

from database.connection import db
from utils.datetime_utils import utc_now


class Area(db.Model):
    """Representa un área donde se planifican turnos y cobertura."""

    __tablename__ = "areas"

    id_area = db.Column(db.Integer, primary_key=True, autoincrement=True)
    nombre = db.Column(db.String(100), unique=True, nullable=False)
    descripcion = db.Column(db.Text, nullable=True)
    activo = db.Column(db.Boolean, nullable=False, default=True)
    fecha_creacion = db.Column(db.DateTime, default=utc_now)
    fecha_actualizacion = db.Column(
        db.DateTime,
        default=utc_now,
        onupdate=utc_now,
    )

    empleados = db.relationship("Empleado", back_populates="area", lazy=True)
    requerimientos_turno = db.relationship(
        "RequerimientoTurno",
        back_populates="area",
        lazy=True,
    )
    horario_detalles = db.relationship(
        "HorarioDetalle",
        back_populates="area",
        lazy=True,
    )
    horarios = db.relationship("Horario", back_populates="area", lazy=True)

    def __repr__(self):
        """Devuelve una representación corta útil para depuración."""

        return f"<Area {self.nombre}>"

    def to_dict(self):
        """Serializa el área en el formato consumido por la API y el frontend."""

        return {
            "id_area": self.id_area,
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
