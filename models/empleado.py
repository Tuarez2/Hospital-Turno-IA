"""Modelo de empleados y sus relaciones operativas.

Este módulo pertenece a la capa de datos. Conecta la identidad de usuario con
la ficha laboral usada por cargos, áreas, disponibilidad, permisos y horarios.
"""

from decimal import Decimal

from database.connection import db
from utils.datetime_utils import utc_now


class Empleado(db.Model):
    """Ficha laboral de una persona planificable en turnos."""

    __tablename__ = "empleados"

    id_empleado = db.Column(db.Integer, primary_key=True, autoincrement=True)
    id_usuario = db.Column(db.Integer, db.ForeignKey("usuarios.id_usuario"), unique=True, nullable=False)
    id_cargo = db.Column(db.Integer, db.ForeignKey("cargos.id_cargo"), nullable=False)
    id_area = db.Column(db.Integer, db.ForeignKey("areas.id_area"), nullable=True)
    cedula = db.Column(db.String(20), unique=True, nullable=False)
    nombres = db.Column(db.String(100), nullable=False)
    apellidos = db.Column(db.String(100), nullable=False)
    telefono = db.Column(db.String(20), nullable=True)
    horas_contratadas = db.Column(
        db.Numeric(5, 2),
        nullable=False,
        default=Decimal("40.00"),
    )
    horas_maximas_semana = db.Column(
        db.Numeric(5, 2),
        nullable=False,
        default=Decimal("48.00"),
    )
    fecha_ingreso = db.Column(db.Date, nullable=True)
    activo = db.Column(db.Boolean, nullable=False, default=True)
    creado_por = db.Column(db.Integer, db.ForeignKey("usuarios.id_usuario"), nullable=True)
    actualizado_por = db.Column(db.Integer, db.ForeignKey("usuarios.id_usuario"), nullable=True)
    fecha_creacion = db.Column(db.DateTime, default=utc_now)
    fecha_actualizacion = db.Column(
        db.DateTime,
        default=utc_now,
        onupdate=utc_now,
    )

    usuario = db.relationship("Usuario", foreign_keys=[id_usuario], back_populates="empleado", lazy=True)
    cargo = db.relationship("Cargo", back_populates="empleados", lazy=True)
    area = db.relationship("Area", back_populates="empleados", lazy=True)
    creador = db.relationship(
        "Usuario",
        foreign_keys=[creado_por],
        back_populates="empleados_creados",
        lazy=True
    )
    actualizador = db.relationship(
        "Usuario",
        foreign_keys=[actualizado_por],
        back_populates="empleados_actualizados",
        lazy=True
    )
    disponibilidades = db.relationship("Disponibilidad", back_populates="empleado", lazy=True)
    preferencias_turno = db.relationship("PreferenciaTurno", back_populates="empleado", lazy=True)
    horario_detalles = db.relationship(
        "HorarioDetalle",
        back_populates="empleado",
        lazy=True,
    )
    solicitudes_permiso = db.relationship("SolicitudPermiso", back_populates="empleado", lazy=True)

    def __repr__(self):
        """Devuelve una representación corta útil para depuración."""

        return f"<Empleado {self.nombres} {self.apellidos}>"

    def to_dict(self):
        """Serializa datos laborales junto con cargo, área y usuario asociado."""

        return {
            "id_empleado": self.id_empleado,
            "id_usuario": self.id_usuario,
            "id_cargo": self.id_cargo,
            "id_area": self.id_area,
            "area_nombre": self.area.nombre if self.area else None,
            "cedula": self.cedula,
            "nombres": self.nombres,
            "apellidos": self.apellidos,
            "telefono": self.telefono,
            "horas_contratadas": (
                float(self.horas_contratadas)
                if self.horas_contratadas is not None
                else None
            ),
            "horas_maximas_semana": (
                float(self.horas_maximas_semana)
                if self.horas_maximas_semana is not None
                else None
            ),
            "fecha_ingreso": (
                self.fecha_ingreso.isoformat() if self.fecha_ingreso else None
            ),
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
            "cargo": (
                {
                    "id_cargo": self.cargo.id_cargo,
                    "nombre": self.cargo.nombre,
                    "activo": self.cargo.activo,
                }
                if self.cargo
                else None
            ),
            "area": (
                {
                    "id_area": self.area.id_area,
                    "nombre": self.area.nombre,
                    "activo": self.area.activo,
                }
                if self.area
                else None
            ),
            "usuario": (
                {
                    "id_usuario": self.usuario.id_usuario,
                    "id_rol": self.usuario.id_rol,
                    "nombre_usuario": self.usuario.nombre_usuario,
                    "correo": self.usuario.correo,
                    "activo": self.usuario.activo,
                    "rol": (
                        {
                            "id_rol": self.usuario.rol.id_rol,
                            "nombre": self.usuario.rol.nombre,
                        }
                        if self.usuario.rol
                        else None
                    ),
                }
                if self.usuario
                else None
            ),
        }
