from database.connection import db
from flask_login import UserMixin
from utils.security import hash_password, verify_password


class Usuario(UserMixin, db.Model):
    __tablename__ = "usuarios"

    id_usuario = db.Column(db.Integer, primary_key=True, autoincrement=True)
    nombre_usuario = db.Column(db.String(50), unique=True, nullable=False)
    correo = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    id_rol = db.Column(db.Integer, db.ForeignKey("roles.id_rol"), nullable=False)
    activo = db.Column(db.Boolean, nullable=False, default=True)
    ultimo_login = db.Column(db.DateTime, nullable=True)
    fecha_creacion = db.Column(db.DateTime, nullable=True)
    fecha_actualizacion = db.Column(db.DateTime, nullable=True)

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
    horarios = db.relationship("Horario", back_populates="generador", lazy=True)
    permisos_aprobados = db.relationship(
        "SolicitudPermiso",
        foreign_keys="SolicitudPermiso.aprobado_por",
        back_populates="aprobador",
        lazy=True
    )

    def set_password(self, password: str) -> None:
        self.password_hash = hash_password(password)

    def check_password(self, password: str) -> bool:
        return verify_password(self.password_hash, password)

    def get_id(self):
        return str(self.id_usuario)

    @property
    def is_authenticated(self):
        return True

    @property
    def is_active(self):
        return self.activo

    @property
    def is_anonymous(self):
        return False

    def __repr__(self):
        return f"<Usuario {self.nombre_usuario}>"
