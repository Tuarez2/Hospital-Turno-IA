"""Modelo de roles de seguridad.

Este módulo pertenece a la capa de datos. Los roles controlan permisos de acceso
en middleware, rutas administrativas y portal de empleados.
"""

from database.connection import db
from utils.datetime_utils import utc_now


class Rol(db.Model):
    """Rol asignable a usuarios autenticados."""

    __tablename__ = "roles"

    id_rol = db.Column(db.Integer, primary_key=True, autoincrement=True)
    nombre = db.Column(db.String(50), unique=True, nullable=False)
    descripcion = db.Column(db.Text, nullable=True)
    activo = db.Column(db.Boolean, nullable=False, default=True)
    fecha_creacion = db.Column(db.DateTime, default=utc_now)
    fecha_actualizacion = db.Column(
        db.DateTime,
        default=utc_now,
        onupdate=utc_now,
    )

    # Un rol puede agrupar muchos usuarios; la autorización se resuelve por nombre.
    usuarios = db.relationship(
        "Usuario",
        back_populates="rol",
        lazy=True
    )

    def __repr__(self):
        """Devuelve una representación corta útil para depuración."""

        return f"<Rol {self.nombre}>"

    def to_dict(self):
        """Serializa el rol para catálogos y administración de usuarios."""

        return {
            "id_rol": self.id_rol,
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
