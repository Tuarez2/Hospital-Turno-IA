"""Modelo de usuarios autenticables.

Este módulo pertenece a la capa de datos y seguridad. Integra Flask-Login con
roles, hash de contraseña y relaciones de auditoría hacia entidades creadas o
actualizadas por cada usuario.
"""

from database.connection import db
from flask_login import UserMixin
from utils.datetime_utils import utc_now
from utils.security import hash_password, verify_password


class Usuario(UserMixin, db.Model):
    """Cuenta de acceso al sistema con rol y estado activo/inactivo."""

    __tablename__ = "usuarios"

    id_usuario = db.Column(db.Integer, primary_key=True, autoincrement=True)
    id_rol = db.Column(db.Integer, db.ForeignKey("roles.id_rol"), nullable=False)
    nombre_usuario = db.Column(db.String(50), unique=True, nullable=False)
    correo = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    activo = db.Column(db.Boolean, nullable=False, default=True)
    ultimo_login = db.Column(db.DateTime, nullable=True)
    fecha_creacion = db.Column(db.DateTime, default=utc_now)
    fecha_actualizacion = db.Column(
        db.DateTime,
        default=utc_now,
        onupdate=utc_now,
    )

    rol = db.relationship("Rol", back_populates="usuarios", lazy=True)
    empleado = db.relationship(
        "Empleado",
        foreign_keys="Empleado.id_usuario",
        back_populates="usuario",
        lazy=True,
        uselist=False
    )
    empleados_creados = db.relationship(
        "Empleado",
        foreign_keys="Empleado.creado_por",
        back_populates="creador",
        lazy=True
    )
    empleados_actualizados = db.relationship(
        "Empleado",
        foreign_keys="Empleado.actualizado_por",
        back_populates="actualizador",
        lazy=True
    )
    cargos_creados = db.relationship(
        "Cargo",
        foreign_keys="Cargo.creado_por",
        back_populates="creador",
        lazy=True,
    )
    cargos_actualizados = db.relationship(
        "Cargo",
        foreign_keys="Cargo.actualizado_por",
        back_populates="actualizador",
        lazy=True,
    )
    turnos_creados = db.relationship(
        "Turno",
        foreign_keys="Turno.creado_por",
        back_populates="creador",
        lazy=True,
    )
    turnos_actualizados = db.relationship(
        "Turno",
        foreign_keys="Turno.actualizado_por",
        back_populates="actualizador",
        lazy=True,
    )
    disponibilidades_creadas = db.relationship(
        "Disponibilidad",
        foreign_keys="Disponibilidad.creado_por",
        back_populates="creador",
        lazy=True,
    )
    disponibilidades_actualizadas = db.relationship(
        "Disponibilidad",
        foreign_keys="Disponibilidad.actualizado_por",
        back_populates="actualizador",
        lazy=True,
    )
    requerimientos_creados = db.relationship(
        "RequerimientoTurno",
        foreign_keys="RequerimientoTurno.creado_por",
        back_populates="creador",
        lazy=True,
    )
    requerimientos_actualizados = db.relationship(
        "RequerimientoTurno",
        foreign_keys="RequerimientoTurno.actualizado_por",
        back_populates="actualizador",
        lazy=True,
    )
    preferencias_creadas = db.relationship(
        "PreferenciaTurno",
        foreign_keys="PreferenciaTurno.creado_por",
        back_populates="creador",
        lazy=True,
    )
    preferencias_actualizadas = db.relationship(
        "PreferenciaTurno",
        foreign_keys="PreferenciaTurno.actualizado_por",
        back_populates="actualizador",
        lazy=True,
    )
    horarios_creados = db.relationship(
        "Horario",
        foreign_keys="Horario.creado_por",
        back_populates="creador",
        lazy=True,
    )
    permisos_aprobados = db.relationship(
        "SolicitudPermiso",
        foreign_keys="SolicitudPermiso.aprobado_por",
        back_populates="aprobador",
        lazy=True
    )

    def set_password(self, password: str) -> None:
        """Almacena únicamente el hash seguro de la contraseña."""

        self.password_hash = hash_password(password)

    def check_password(self, password: str) -> bool:
        """Verifica una contraseña en texto plano contra el hash persistido."""

        return verify_password(self.password_hash, password)

    def get_id(self):
        """Devuelve el identificador que Flask-Login guarda en sesión."""

        return str(self.id_usuario)

    @property
    def is_authenticated(self):
        return True

    @property
    def is_active(self):
        """Indica a Flask-Login si la cuenta puede operar en el sistema."""

        return self.activo

    @property
    def is_anonymous(self):
        return False

    def __repr__(self):
        """Devuelve una representación corta útil para depuración."""

        return f"<Usuario {self.nombre_usuario}>"

    def to_dict(self):
        """Serializa datos públicos de la cuenta sin exponer el hash."""

        return {
            "id_usuario": self.id_usuario,
            "id_rol": self.id_rol,
            "nombre_usuario": self.nombre_usuario,
            "correo": self.correo,
            "activo": self.activo,
            "ultimo_login": (
                self.ultimo_login.isoformat() if self.ultimo_login else None
            ),
            "fecha_creacion": (
                self.fecha_creacion.isoformat() if self.fecha_creacion else None
            ),
            "fecha_actualizacion": (
                self.fecha_actualizacion.isoformat()
                if self.fecha_actualizacion
                else None
            ),
        }
