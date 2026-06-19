from datetime import datetime, timezone

from models.usuario import Usuario
from models.rol import Rol
from database.connection import db
from utils.validators import validate_username, validate_email, validate_password


def _utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class AuthService:
    @staticmethod
    def register_user(username: str, email: str, password: str, id_rol: int = None) -> tuple[Usuario, str]:
        valid_username, msg = validate_username(username)
        if not valid_username:
            return None, msg

        valid_email, msg = validate_email(email)
        if not valid_email:
            return None, msg

        valid_password, msg = validate_password(password)
        if not valid_password:
            return None, msg

        if Usuario.query.filter_by(nombre_usuario=username).first():
            return None, "El nombre de usuario ya está en uso"

        if Usuario.query.filter_by(correo=email).first():
            return None, "El correo electrónico ya está registrado"

        if id_rol is not None:
            if not db.session.get(Rol, id_rol):
                return None, "El rol especificado no existe"
        else:
            default_rol = Rol.query.filter_by(nombre="Usuario").first()
            if not default_rol:
                return None, "No existe rol por defecto disponible"
            id_rol = default_rol.id_rol

        try:
            usuario = Usuario(
                nombre_usuario=username,
                correo=email,
                id_rol=id_rol,
                activo=True,
                fecha_creacion=_utcnow(),
                fecha_actualizacion=_utcnow(),
            )
            usuario.set_password(password)

            db.session.add(usuario)
            db.session.commit()

            return usuario, None
        except Exception:
            db.session.rollback()
            return None, "Error al registrar usuario. Intente nuevamente"

    @staticmethod
    def login_user(username: str, password: str) -> tuple[Usuario, str]:
        if not username or not password:
            return None, "Usuario y contraseña son requeridos"

        usuario = Usuario.query.filter_by(nombre_usuario=username).first()

        if not usuario:
            return None, "Usuario o contraseña incorrectos"

        if not usuario.activo:
            return None, "La cuenta está desactivada"

        if not usuario.check_password(password):
            return None, "Usuario o contraseña incorrectos"

        try:
            usuario.ultimo_login = _utcnow()
            db.session.commit()
        except Exception:
            db.session.rollback()

        return usuario, None

    @staticmethod
    def get_user_by_id(id_usuario: int) -> Usuario:
        return db.session.get(Usuario, id_usuario)

    @staticmethod
    def get_user_by_username(username: str) -> Usuario:
        return Usuario.query.filter_by(nombre_usuario=username).first()

    @staticmethod
    def get_user_by_email(email: str) -> Usuario:
        return Usuario.query.filter_by(correo=email).first()
