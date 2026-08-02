"""Servicios de autenticación de usuarios.

Este módulo pertenece a la capa de servicios. Valida credenciales, crea cuentas
cuando un flujo interno lo permite y actualiza el último acceso de usuarios
autenticados.
"""

from models.usuario import Usuario
from models.rol import Rol
from database.connection import db
from utils.datetime_utils import utc_now
from utils.validators import validate_username, validate_email, validate_password


class AuthService:
    """Operaciones de registro interno, autenticación y consulta de usuarios."""

    @staticmethod
    def register_user(username: str, email: str, password: str, id_rol: int = None) -> tuple[Usuario, str]:
        """
        Registra un usuario desde flujos internos y retorna (usuario, error).

        La ruta pública de registro está deshabilitada, pero este método se
        conserva para servicios que necesitan crear cuentas con rol controlado.
        """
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

        # La ruta pública /api/auth/register está deshabilitada en el MVP
        # académico, pero otros servicios internos crean usuarios.
        if id_rol is None:
            default_rol = Rol.query.filter_by(nombre="Empleado").first()
            if default_rol is None:
                default_rol = Rol.query.filter_by(nombre="Usuario").first()
            if default_rol:
                id_rol = default_rol.id_rol
            else:
                return None, "No existe rol por defecto disponible"
        else:
            rol_existe = db.session.get(Rol, id_rol)
            if rol_existe is None:
                return None, "El rol especificado no existe"

        try:
            usuario = Usuario(
                nombre_usuario=username,
                correo=email,
                id_rol=id_rol,
                activo=True,
                fecha_creacion=utc_now(),
                fecha_actualizacion=utc_now()
            )
            usuario.set_password(password)

            db.session.add(usuario)
            db.session.commit()

            return usuario, None
        except Exception as e:
            db.session.rollback()
            return None, f"Error al registrar usuario: {str(e)}"

    @staticmethod
    def login_user(email: str, password: str) -> tuple[Usuario, str]:
        """
        Autentica por correo y contraseña sin revelar cuál dato falló.

        Retorna (usuario, mensaje_error); cuando la autenticación es correcta
        actualiza ultimo_login como trazabilidad operativa.
        """
        if not email or not password:
            return None, "Correo electrónico y contraseña son requeridos"

        email = email.strip().lower()
        valid_email, _ = validate_email(email)
        if not valid_email:
            return None, "Correo o contraseña incorrectos"

        usuario = Usuario.query.filter_by(correo=email).first()

        if not usuario:
            return None, "Correo o contraseña incorrectos"

        if not usuario.activo:
            return None, "La cuenta está desactivada"

        if not usuario.check_password(password):
            return None, "Correo o contraseña incorrectos"

        try:
            usuario.ultimo_login = utc_now()
            db.session.commit()
        except Exception as e:
            db.session.rollback()

        return usuario, None

    @staticmethod
    def get_user_by_id(id_usuario: int) -> Usuario:
        """Obtener usuario por ID"""
        return db.session.get(Usuario, id_usuario)

    @staticmethod
    def get_user_by_username(username: str) -> Usuario:
        """Obtener usuario por nombre de usuario"""
        return Usuario.query.filter_by(nombre_usuario=username).first()

    @staticmethod
    def get_user_by_email(email: str) -> Usuario:
        """Obtener usuario por correo"""
        return Usuario.query.filter_by(correo=email).first()
