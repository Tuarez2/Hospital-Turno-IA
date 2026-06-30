from datetime import datetime
from models.usuario import Usuario
from models.rol import Rol
from database.connection import db
from utils.validators import validate_username, validate_email, validate_password


class AuthService:
    @staticmethod
    def register_user(username: str, email: str, password: str, id_rol: int = None) -> tuple[Usuario, str]:
        """
        Registrar un nuevo usuario
        Retorna (usuario, mensaje_error) - si es exitoso, usuario no será None
        """
        # Validar username
        valid_username, msg = validate_username(username)
        if not valid_username:
            return None, msg

        # Validar email
        valid_email, msg = validate_email(email)
        if not valid_email:
            return None, msg

        # Validar password
        valid_password, msg = validate_password(password)
        if not valid_password:
            return None, msg

        # Verificar que username no esté en uso
        if Usuario.query.filter_by(nombre_usuario=username).first():
            return None, "El nombre de usuario ya está en uso"

        # Verificar que email no esté en uso
        if Usuario.query.filter_by(correo=email).first():
            return None, "El correo electrónico ya está registrado"

        # El registro público crea empleados. "Usuario" se conserva como
        # compatibilidad para bases anteriores al catálogo vigente.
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

        # Crear nuevo usuario
        try:
            usuario = Usuario(
                nombre_usuario=username,
                correo=email,
                id_rol=id_rol,
                activo=True,
                fecha_creacion=datetime.utcnow(),
                fecha_actualizacion=datetime.utcnow()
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
        Autenticar usuario
        Retorna (usuario, mensaje_error) - si es exitoso, usuario no será None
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

        # Actualizar último login
        try:
            usuario.ultimo_login = datetime.utcnow()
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
