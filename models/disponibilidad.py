"""Modelo de disponibilidad administrativa por empleado, fecha y turno.

Este módulo pertenece a la capa de datos. Registra bloqueos o habilitaciones
explícitas que el algoritmo y los flujos manuales deben respetar al asignar
personal.
"""

from database.connection import db
from utils.datetime_utils import utc_now


class Disponibilidad(db.Model):
    """Disponibilidad declarada para un empleado en una fecha y turno concretos."""

    __tablename__ = "disponibilidades"

    id_disponibilidad = db.Column(db.Integer, primary_key=True, autoincrement=True)
    id_empleado = db.Column(db.Integer, db.ForeignKey("empleados.id_empleado"), nullable=False)
    fecha = db.Column(db.Date, nullable=False)
    id_turno = db.Column(db.Integer, db.ForeignKey("turnos.id_turno"), nullable=False)
    disponible = db.Column(db.Boolean, nullable=False, default=True)
    motivo = db.Column(db.Text, nullable=True)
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
    fecha_creacion = db.Column(db.DateTime, default=utc_now)
    fecha_actualizacion = db.Column(
        db.DateTime,
        default=utc_now,
        onupdate=utc_now,
    )

    __table_args__ = (
        # Un empleado solo puede tener una regla administrativa para el mismo
        # día y turno; esto evita decisiones ambiguas al validar elegibilidad.
        db.UniqueConstraint(
            "id_empleado",
            "fecha",
            "id_turno",
            name="uq_disponibilidades_empleado_fecha_turno",
        ),
    )

    empleado = db.relationship("Empleado", back_populates="disponibilidades", lazy=True)
    turno = db.relationship("Turno", back_populates="disponibilidades", lazy=True)
    creador = db.relationship(
        "Usuario",
        foreign_keys=[creado_por],
        back_populates="disponibilidades_creadas",
        lazy=True,
    )
    actualizador = db.relationship(
        "Usuario",
        foreign_keys=[actualizado_por],
        back_populates="disponibilidades_actualizadas",
        lazy=True,
    )

    def __repr__(self):
        """Devuelve una representación corta útil para depuración."""

        return f"<Disponibilidad {self.id_empleado} - {self.fecha}>"

    def to_dict(self):
        """Serializa la disponibilidad para API administrativa y frontend."""

        return {
            "id_disponibilidad": self.id_disponibilidad,
            "id_empleado": self.id_empleado,
            "fecha": self.fecha.isoformat() if self.fecha else None,
            "id_turno": self.id_turno,
            "disponible": self.disponible,
            "motivo": self.motivo,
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
