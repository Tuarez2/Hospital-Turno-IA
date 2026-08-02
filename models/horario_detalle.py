"""Modelo de asignaciones individuales dentro de un horario.

Este módulo pertenece a la capa de datos. Cada detalle vincula empleado, turno,
cargo, área y fecha dentro de una cabecera de Horario.
"""

from database.connection import db
from utils.datetime_utils import utc_now


class HorarioDetalle(db.Model):
    """Asignación concreta de un empleado a un turno en una fecha."""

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
    id_area = db.Column(
        db.Integer,
        db.ForeignKey("areas.id_area"),
        nullable=True,
    )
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
        # Un mismo empleado no puede repetirse en el mismo horario, día y turno.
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
    area = db.relationship("Area", back_populates="horario_detalles", lazy=True)

    def __repr__(self):
        """Devuelve una representación corta útil para depuración."""

        return f"<HorarioDetalle {self.id_horario} - {self.fecha}>"

    def to_dict(self):
        """Serializa la asignación con referencias usadas por API y frontend."""

        return {
            "id_detalle": self.id_detalle,
            "id_horario": self.id_horario,
            "fecha": self.fecha.isoformat() if self.fecha else None,
            "id_turno": self.id_turno,
            "id_empleado": self.id_empleado,
            "id_cargo": self.id_cargo,
            "id_area": self.id_area,
            "area_nombre": self.area.nombre if self.area else None,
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
