"""Modelo de cargos laborales.

Este módulo pertenece a la capa de datos. Los cargos definen la competencia
principal requerida por turnos, empleados y reglas de cobertura.
"""

from database.connection import db
from utils.datetime_utils import utc_now


class Cargo(db.Model):
    """Representa un rol operativo asignable a empleados y requerimientos."""

    __tablename__ = "cargos"

    id_cargo = db.Column(db.Integer, primary_key=True, autoincrement=True)
    nombre = db.Column(db.String(100), unique=True, nullable=False)
    descripcion = db.Column(db.Text, nullable=True)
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
    fecha_creacion = db.Column(db.DateTime, default=utc_now)
    fecha_actualizacion = db.Column(
        db.DateTime,
        default=utc_now,
        onupdate=utc_now,
    )

    empleados = db.relationship("Empleado", back_populates="cargo", lazy=True)
    requerimientos_turno = db.relationship(
        "RequerimientoTurno",
        back_populates="cargo",
        lazy=True
    )
    horario_detalles = db.relationship(
        "HorarioDetalle",
        back_populates="cargo",
        lazy=True,
    )
    creador = db.relationship(
        "Usuario",
        foreign_keys=[creado_por],
        back_populates="cargos_creados",
        lazy=True,
    )
    actualizador = db.relationship(
        "Usuario",
        foreign_keys=[actualizado_por],
        back_populates="cargos_actualizados",
        lazy=True,
    )

    def __repr__(self):
        """Devuelve una representación corta útil para depuración."""

        return f"<Cargo {self.nombre}>"

    def to_dict(self):
        """Serializa el cargo con campos de auditoría para respuestas JSON."""

        return {
            "id_cargo": self.id_cargo,
            "nombre": self.nombre,
            "descripcion": self.descripcion,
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
