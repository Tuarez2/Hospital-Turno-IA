"""Servicios administrativos de usuarios.

Este módulo pertenece a la capa de servicios. Controla creación, actualización,
activación, desactivación y reseteo de contraseña de cuentas del sistema.
"""

from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from database.connection import db
from models.rol import Rol
from models.usuario import Usuario
from utils.datetime_utils import utc_now
from utils.validators import validate_email, validate_password, validate_username


class UsuarioServiceError(Exception):
    """Error controlado del servicio de usuarios."""

    def __init__(self, message, error_code, status_code):
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.status_code = status_code


class UsuarioService:
    """Casos de uso de administración de cuentas y roles."""

    CREATE_FIELDS = {
        "nombre_usuario",
        "correo",
        "id_rol",
        "password",
        "password_temporal",
        "activo",
    }
    UPDATE_FIELDS = {"nombre_usuario", "correo", "id_rol", "activo"}
    RESET_FIELDS = {"nueva_password"}

    @staticmethod
    def listar_usuarios():
        return Usuario.query.order_by(Usuario.id_usuario.asc()).all()

    @staticmethod
    def obtener_usuario(id_usuario):
        usuario = db.session.get(Usuario, id_usuario)
        if usuario is None:
            raise UsuarioServiceError(
                "El usuario no existe",
                "USUARIO_NOT_FOUND",
                404,
            )
        return usuario

    @staticmethod
    def crear_usuario(data):
        """Crea usuarios no empleados desde administración."""

        UsuarioService._validate_fields(data, UsuarioService.CREATE_FIELDS)
        correo = UsuarioService._validate_correo(data.get("correo"))
        nombre_usuario = UsuarioService._validate_nombre_usuario(
            data.get("nombre_usuario") or correo.split("@")[0]
        )
        password = data.get("password") or data.get("password_temporal")
        UsuarioService._validate_password(password)
        rol = UsuarioService._get_active_role(data.get("id_rol"))
        if rol.nombre == "Empleado":
            raise UsuarioServiceError(
                "Los usuarios con rol Empleado deben crearse desde el registro completo de empleados",
                "EMPLOYEE_USER_REQUIRES_EMPLOYEE_PROFILE",
                400,
            )
        activo = data.get("activo", True)
        if not isinstance(activo, bool):
            raise UsuarioServiceError(
                "El campo activo debe ser booleano",
                "INVALID_ACTIVE_STATUS",
                400,
            )
        UsuarioService._ensure_unique(correo, nombre_usuario)

        now = utc_now()
        usuario = Usuario(
            id_rol=rol.id_rol,
            nombre_usuario=nombre_usuario,
            correo=correo,
            activo=activo,
            fecha_creacion=now,
            fecha_actualizacion=now,
        )
        usuario.set_password(password)
        db.session.add(usuario)
        UsuarioService._commit("No fue posible crear el usuario")
        return usuario

    @staticmethod
    def actualizar_usuario(id_usuario, data, actor_id=None):
        UsuarioService._validate_fields(data, UsuarioService.UPDATE_FIELDS)
        if not data:
            raise UsuarioServiceError(
                "Debe proporcionar al menos un campo para actualizar",
                "MISSING_FIELDS",
                400,
            )
        usuario = UsuarioService.obtener_usuario(id_usuario)

        if "correo" in data:
            correo = UsuarioService._validate_correo(data.get("correo"))
            UsuarioService._ensure_unique_email(correo, exclude_id=id_usuario)
            usuario.correo = correo
        if "nombre_usuario" in data:
            nombre_usuario = UsuarioService._validate_nombre_usuario(
                data.get("nombre_usuario")
            )
            UsuarioService._ensure_unique_username(
                nombre_usuario,
                exclude_id=id_usuario,
            )
            usuario.nombre_usuario = nombre_usuario
        if "id_rol" in data:
            rol = UsuarioService._get_active_role(data.get("id_rol"))
            if rol.nombre == "Empleado" and usuario.empleado is None:
                raise UsuarioServiceError(
                    "No se puede asignar rol Empleado a un usuario sin ficha laboral",
                    "EMPLOYEE_ROLE_REQUIRES_EMPLOYEE_PROFILE",
                    400,
                )
            usuario.id_rol = rol.id_rol
        if "activo" in data:
            if not isinstance(data["activo"], bool):
                raise UsuarioServiceError(
                    "El campo activo debe ser booleano",
                    "INVALID_ACTIVE_STATUS",
                    400,
                )
            if not data["activo"]:
                UsuarioService._ensure_can_deactivate(usuario, actor_id)
            usuario.activo = data["activo"]

        usuario.fecha_actualizacion = utc_now()
        UsuarioService._commit("No fue posible actualizar el usuario")
        return usuario

    @staticmethod
    def activar_usuario(id_usuario):
        usuario = UsuarioService.obtener_usuario(id_usuario)
        usuario.activo = True
        usuario.fecha_actualizacion = utc_now()
        UsuarioService._commit("No fue posible activar el usuario")
        return usuario

    @staticmethod
    def desactivar_usuario(id_usuario, actor_id):
        usuario = UsuarioService.obtener_usuario(id_usuario)
        UsuarioService._ensure_can_deactivate(usuario, actor_id)
        usuario.activo = False
        usuario.fecha_actualizacion = utc_now()
        UsuarioService._commit("No fue posible desactivar el usuario")
        return usuario

    @staticmethod
    def reset_password(id_usuario, data):
        UsuarioService._validate_fields(data, UsuarioService.RESET_FIELDS)
        password = data.get("nueva_password")
        UsuarioService._validate_password(password)
        usuario = UsuarioService.obtener_usuario(id_usuario)
        usuario.set_password(password)
        usuario.fecha_actualizacion = utc_now()
        UsuarioService._commit("No fue posible actualizar la contraseña")
        return usuario

    @staticmethod
    def serialize(usuario):
        empleado = usuario.empleado
        return {
            "id_usuario": usuario.id_usuario,
            "id_rol": usuario.id_rol,
            "rol": usuario.rol.to_dict() if usuario.rol else None,
            "nombre_usuario": usuario.nombre_usuario,
            "correo": usuario.correo,
            "activo": usuario.activo,
            "ultimo_login": (
                usuario.ultimo_login.isoformat() if usuario.ultimo_login else None
            ),
            "empleado": (
                {
                    "id_empleado": empleado.id_empleado,
                    "nombre_completo": f"{empleado.nombres} {empleado.apellidos}",
                    "activo": empleado.activo,
                }
                if empleado
                else None
            ),
            "fecha_creacion": (
                usuario.fecha_creacion.isoformat()
                if usuario.fecha_creacion
                else None
            ),
            "fecha_actualizacion": (
                usuario.fecha_actualizacion.isoformat()
                if usuario.fecha_actualizacion
                else None
            ),
        }

    @staticmethod
    def _validate_fields(data, allowed_fields):
        unknown_fields = set(data) - allowed_fields
        if unknown_fields:
            raise UsuarioServiceError(
                "Campos no permitidos: " + ", ".join(sorted(unknown_fields)),
                "INVALID_FIELDS",
                400,
            )

    @staticmethod
    def _validate_correo(value):
        correo = (value or "").strip().lower()
        valid, msg = validate_email(correo)
        if not valid:
            raise UsuarioServiceError(msg, "INVALID_EMAIL", 400)
        return correo

    @staticmethod
    def _validate_nombre_usuario(value):
        nombre_usuario = (value or "").strip()
        valid, msg = validate_username(nombre_usuario)
        if not valid:
            raise UsuarioServiceError(msg, "INVALID_USERNAME", 400)
        return nombre_usuario

    @staticmethod
    def _validate_password(value):
        valid, msg = validate_password(value or "")
        if not valid:
            raise UsuarioServiceError(msg, "INVALID_PASSWORD", 400)

    @staticmethod
    def _get_active_role(id_rol):
        if isinstance(id_rol, bool) or not isinstance(id_rol, int) or id_rol <= 0:
            raise UsuarioServiceError(
                "El campo id_rol debe ser un entero positivo",
                "INVALID_ROLE",
                400,
            )
        rol = db.session.get(Rol, id_rol)
        if rol is None or not rol.activo:
            raise UsuarioServiceError(
                "El rol no existe o está inactivo",
                "ROLE_NOT_FOUND",
                404,
            )
        return rol

    @staticmethod
    def _ensure_unique(correo, nombre_usuario):
        UsuarioService._ensure_unique_email(correo)
        UsuarioService._ensure_unique_username(nombre_usuario)

    @staticmethod
    def _ensure_unique_email(correo, exclude_id=None):
        query = Usuario.query.filter(Usuario.correo == correo)
        if exclude_id is not None:
            query = query.filter(Usuario.id_usuario != exclude_id)
        if query.first():
            raise UsuarioServiceError(
                "El correo electrónico ya está registrado",
                "EMAIL_ALREADY_EXISTS",
                409,
            )

    @staticmethod
    def _ensure_unique_username(nombre_usuario, exclude_id=None):
        query = Usuario.query.filter(Usuario.nombre_usuario == nombre_usuario)
        if exclude_id is not None:
            query = query.filter(Usuario.id_usuario != exclude_id)
        if query.first():
            raise UsuarioServiceError(
                "El nombre de usuario ya está en uso",
                "USERNAME_ALREADY_EXISTS",
                409,
            )

    @staticmethod
    def _ensure_can_deactivate(usuario, actor_id):
        """Impide autodesactivación y dejar el sistema sin administradores."""

        if actor_id and usuario.id_usuario == actor_id:
            raise UsuarioServiceError(
                "No puedes desactivar tu propia cuenta",
                "SELF_DEACTIVATION_NOT_ALLOWED",
                400,
            )
        if usuario.rol and usuario.rol.nombre == "Administrador":
            active_admins = (
                Usuario.query.join(Rol)
                .filter(
                    Rol.nombre == "Administrador",
                    Usuario.activo.is_(True),
                    Usuario.id_usuario != usuario.id_usuario,
                )
                .count()
            )
            if active_admins == 0:
                raise UsuarioServiceError(
                    "No se puede desactivar el último administrador activo",
                    "LAST_ADMIN_DEACTIVATION_NOT_ALLOWED",
                    400,
                )

    @staticmethod
    def _commit(message):
        try:
            db.session.commit()
        except IntegrityError as exc:
            db.session.rollback()
            raise UsuarioServiceError(
                "No fue posible guardar el usuario por datos duplicados",
                "USUARIO_CONFLICT",
                409,
            ) from exc
        except SQLAlchemyError as exc:
            db.session.rollback()
            raise UsuarioServiceError(message, "DATABASE_ERROR", 500) from exc
