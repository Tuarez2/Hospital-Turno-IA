"""Servicios de empleados y fichas laborales.

Este módulo pertenece a la capa de servicios. Valida la información laboral,
relaciona empleados con usuarios de acceso y mantiene coherencia entre cargo,
área, horas contratadas y estado activo.
"""

from datetime import date
from decimal import Decimal, InvalidOperation

from sqlalchemy import func
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from database.connection import db
from models.area import Area
from models.cargo import Cargo, utc_now
from models.empleado import Empleado
from models.rol import Rol
from models.usuario import Usuario
from services.usuario_service import UsuarioService, UsuarioServiceError
from utils.validators import validate_email, validate_password, validate_username


class EmpleadoServiceError(Exception):
    """Error controlado del servicio de empleados."""

    def __init__(self, message, error_code, status_code):
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.status_code = status_code


class EmpleadoService:
    """Casos de uso para crear, actualizar y administrar empleados."""

    CREATE_FIELDS = {
        "id_usuario",
        "id_cargo",
        "id_area",
        "cedula",
        "nombres",
        "apellidos",
        "telefono",
        "horas_contratadas",
        "horas_maximas_semana",
        "fecha_ingreso",
    }
    REQUIRED_FIELDS = {
        "id_usuario",
        "id_cargo",
        "cedula",
        "nombres",
        "apellidos",
    }
    UPDATE_FIELDS = CREATE_FIELDS

    @staticmethod
    def list_empleados(activo=True):
        query = Empleado.query
        if activo is not None:
            query = query.filter(Empleado.activo.is_(activo))
        return query.order_by(Empleado.id_empleado.asc()).all()

    @staticmethod
    def get_empleado_by_id(id_empleado):
        empleado = db.session.get(Empleado, id_empleado)
        if empleado is None:
            raise EmpleadoServiceError(
                "El empleado no existe",
                "EMPLEADO_NOT_FOUND",
                404,
            )
        return empleado

    @staticmethod
    def create_empleado(data, actor_id):
        """Crea una ficha laboral asociada a un usuario ya existente."""

        EmpleadoService._validate_fields(data, EmpleadoService.CREATE_FIELDS)
        missing_fields = EmpleadoService.REQUIRED_FIELDS - set(data)
        if missing_fields:
            raise EmpleadoServiceError(
                "Campos obligatorios faltantes: "
                + ", ".join(sorted(missing_fields)),
                "MISSING_FIELDS",
                400,
            )

        id_usuario = EmpleadoService._validate_positive_id(
            data["id_usuario"], "id_usuario"
        )
        id_cargo = EmpleadoService._validate_positive_id(
            data["id_cargo"], "id_cargo"
        )
        id_area = EmpleadoService._validate_optional_area(data.get("id_area"))
        EmpleadoService._get_active_usuario(id_usuario)
        EmpleadoService._ensure_usuario_available(id_usuario)
        EmpleadoService._get_active_cargo(id_cargo)
        if id_area is not None:
            EmpleadoService._get_active_area(id_area)

        cedula = EmpleadoService._validate_cedula(data["cedula"])
        EmpleadoService._ensure_unique_cedula(cedula)
        nombres = EmpleadoService._validate_name(data["nombres"], "nombres")
        apellidos = EmpleadoService._validate_name(
            data["apellidos"], "apellidos"
        )
        telefono = EmpleadoService._validate_telefono(data.get("telefono"))
        horas_contratadas = EmpleadoService._validate_hours(
            data.get("horas_contratadas", Decimal("40.00")),
            "horas_contratadas",
        )
        horas_maximas_semana = EmpleadoService._validate_hours(
            data.get("horas_maximas_semana", Decimal("48.00")),
            "horas_maximas_semana",
        )
        EmpleadoService._validate_hours_relation(
            horas_contratadas, horas_maximas_semana
        )
        fecha_ingreso = EmpleadoService._validate_fecha_ingreso(
            data.get("fecha_ingreso")
        )

        now = utc_now()
        empleado = Empleado(
            id_usuario=id_usuario,
            id_cargo=id_cargo,
            id_area=id_area,
            cedula=cedula,
            nombres=nombres,
            apellidos=apellidos,
            telefono=telefono,
            horas_contratadas=horas_contratadas,
            horas_maximas_semana=horas_maximas_semana,
            fecha_ingreso=fecha_ingreso,
            activo=True,
            creado_por=actor_id,
            actualizado_por=actor_id,
            fecha_creacion=now,
            fecha_actualizacion=now,
        )
        db.session.add(empleado)
        EmpleadoService._commit()
        return empleado

    @staticmethod
    def update_empleado(id_empleado, data, actor_id):
        empleado = EmpleadoService.get_empleado_by_id(id_empleado)
        EmpleadoService._validate_fields(data, EmpleadoService.UPDATE_FIELDS)
        if not data:
            raise EmpleadoServiceError(
                "Debe proporcionar al menos un campo para actualizar",
                "MISSING_FIELDS",
                400,
            )

        id_usuario = empleado.id_usuario
        id_cargo = empleado.id_cargo
        id_area = empleado.id_area
        cedula = empleado.cedula
        nombres = empleado.nombres
        apellidos = empleado.apellidos
        telefono = empleado.telefono
        horas_contratadas = empleado.horas_contratadas
        horas_maximas_semana = empleado.horas_maximas_semana
        fecha_ingreso = empleado.fecha_ingreso

        if "id_usuario" in data:
            id_usuario = EmpleadoService._validate_positive_id(
                data["id_usuario"], "id_usuario"
            )
            EmpleadoService._get_active_usuario(id_usuario)
            EmpleadoService._ensure_usuario_available(
                id_usuario, exclude_id=id_empleado
            )

        if "id_cargo" in data:
            id_cargo = EmpleadoService._validate_positive_id(
                data["id_cargo"], "id_cargo"
            )
            EmpleadoService._get_active_cargo(id_cargo)

        if "id_area" in data:
            id_area = EmpleadoService._validate_optional_area(data["id_area"])
            if id_area is not None:
                EmpleadoService._get_active_area(id_area)

        if "cedula" in data:
            cedula = EmpleadoService._validate_cedula(data["cedula"])
            EmpleadoService._ensure_unique_cedula(
                cedula, exclude_id=id_empleado
            )

        if "nombres" in data:
            nombres = EmpleadoService._validate_name(
                data["nombres"], "nombres"
            )
        if "apellidos" in data:
            apellidos = EmpleadoService._validate_name(
                data["apellidos"], "apellidos"
            )
        if "telefono" in data:
            telefono = EmpleadoService._validate_telefono(data["telefono"])

        if "horas_contratadas" in data:
            horas_contratadas = EmpleadoService._validate_hours(
                data["horas_contratadas"], "horas_contratadas"
            )
        if "horas_maximas_semana" in data:
            horas_maximas_semana = EmpleadoService._validate_hours(
                data["horas_maximas_semana"], "horas_maximas_semana"
            )
        EmpleadoService._validate_hours_relation(
            horas_contratadas, horas_maximas_semana
        )

        if "fecha_ingreso" in data:
            fecha_ingreso = EmpleadoService._validate_fecha_ingreso(
                data["fecha_ingreso"]
            )

        empleado.id_usuario = id_usuario
        empleado.id_cargo = id_cargo
        empleado.id_area = id_area
        empleado.cedula = cedula
        empleado.nombres = nombres
        empleado.apellidos = apellidos
        empleado.telefono = telefono
        empleado.horas_contratadas = horas_contratadas
        empleado.horas_maximas_semana = horas_maximas_semana
        empleado.fecha_ingreso = fecha_ingreso
        empleado.actualizado_por = actor_id
        empleado.fecha_actualizacion = utc_now()
        EmpleadoService._commit()
        return empleado

    @staticmethod
    def change_status(id_empleado, activo, actor_id):
        """Actualiza estado laboral y desactiva acceso si el empleado deja de operar."""

        if not isinstance(activo, bool):
            raise EmpleadoServiceError(
                "El campo activo debe ser booleano",
                "INVALID_ACTIVE_STATUS",
                400,
            )

        empleado = EmpleadoService.get_empleado_by_id(id_empleado)
        empleado.activo = activo
        if not activo and empleado.usuario and (
            not empleado.usuario.rol or empleado.usuario.rol.nombre != "Administrador"
        ):
            empleado.usuario.activo = False
            empleado.usuario.fecha_actualizacion = utc_now()
        empleado.actualizado_por = actor_id
        empleado.fecha_actualizacion = utc_now()
        EmpleadoService._commit()
        return empleado

    @staticmethod
    def deactivate_empleado(id_empleado, actor_id):
        return EmpleadoService.change_status(id_empleado, False, actor_id)

    @staticmethod
    def change_user_access(id_empleado, activo, actor_id):
        """Administra el acceso del usuario vinculado desde la ficha de empleado."""

        if not isinstance(activo, bool):
            raise EmpleadoServiceError(
                "El campo activo debe ser booleano",
                "INVALID_ACTIVE_STATUS",
                400,
            )
        empleado = EmpleadoService.get_empleado_by_id(id_empleado)
        if empleado.usuario is None:
            raise EmpleadoServiceError(
                "El empleado no tiene usuario asociado",
                "USUARIO_NOT_ASSIGNED",
                404,
            )
        try:
            if activo:
                UsuarioService.activar_usuario(empleado.usuario.id_usuario)
            else:
                UsuarioService.desactivar_usuario(
                    empleado.usuario.id_usuario,
                    actor_id,
                )
        except UsuarioServiceError as exc:
            raise EmpleadoServiceError(
                exc.message,
                exc.error_code,
                exc.status_code,
            ) from exc
        empleado.actualizado_por = actor_id
        empleado.fecha_actualizacion = utc_now()
        EmpleadoService._commit()
        return empleado

    @staticmethod
    def reset_user_password(id_empleado, data, actor_id):
        """Restablece la contraseña del usuario asociado a un empleado."""

        empleado = EmpleadoService.get_empleado_by_id(id_empleado)
        if empleado.usuario is None:
            raise EmpleadoServiceError(
                "El empleado no tiene usuario asociado",
                "USUARIO_NOT_ASSIGNED",
                404,
            )
        try:
            UsuarioService.reset_password(empleado.usuario.id_usuario, data)
        except UsuarioServiceError as exc:
            raise EmpleadoServiceError(
                exc.message,
                exc.error_code,
                exc.status_code,
            ) from exc
        empleado.actualizado_por = actor_id
        empleado.fecha_actualizacion = utc_now()
        EmpleadoService._commit()
        return empleado

    @staticmethod
    def registrar_empleado_completo(data, actor_id):
        """Crea usuario y ficha laboral en una sola transacción administrativa."""

        allowed_fields = EmpleadoService.CREATE_FIELDS | {
            "activo",
            "correo",
            "correo_acceso",
            "email",
            "celular",
            "nombre",
            "nombre_completo",
            "nombre_usuario",
            "password_temporal",
            "confirm_password",
        }
        EmpleadoService._validate_fields(data, allowed_fields)

        nombres = data.get("nombres")
        apellidos = data.get("apellidos")
        if not nombres or not apellidos:
            nombres, apellidos = EmpleadoService._split_full_name(
                data.get("nombre_completo") or data.get("nombre")
            )

        correo = (
            data.get("correo_acceso")
            or data.get("correo")
            or data.get("email")
            or ""
        ).strip()
        username = (data.get("nombre_usuario") or correo.split("@")[0]).strip()
        password = (data.get("password_temporal") or "").strip()
        confirm_password = data.get("confirm_password")

        valid_username, msg = validate_username(username)
        if not valid_username:
            raise EmpleadoServiceError(msg, "INVALID_USERNAME", 400)
        valid_email, msg = validate_email(correo)
        if not valid_email:
            raise EmpleadoServiceError(msg, "INVALID_EMAIL", 400)
        valid_password, msg = validate_password(password)
        if not valid_password:
            raise EmpleadoServiceError(msg, "INVALID_PASSWORD", 400)
        if confirm_password is not None and confirm_password != password:
            raise EmpleadoServiceError(
                "Las contraseñas temporales no coinciden",
                "PASSWORD_MISMATCH",
                400,
            )
        if Usuario.query.filter_by(nombre_usuario=username).first():
            raise EmpleadoServiceError(
                "Ya existe un usuario con este correo.",
                "USERNAME_ALREADY_EXISTS",
                409,
            )
        if Usuario.query.filter_by(correo=correo).first():
            raise EmpleadoServiceError(
                "Ya existe un usuario con este correo.",
                "EMAIL_ALREADY_EXISTS",
                409,
            )

        rol = Rol.query.filter_by(nombre="Empleado").first()
        if rol is None:
            raise EmpleadoServiceError(
                "No existe el rol Empleado",
                "ROLE_NOT_FOUND",
                500,
            )

        id_cargo = EmpleadoService._validate_positive_id(
            data.get("id_cargo"),
            "id_cargo",
        )
        id_area = EmpleadoService._validate_optional_area(data.get("id_area"))
        EmpleadoService._get_active_cargo(id_cargo)
        if id_area is not None:
            EmpleadoService._get_active_area(id_area)

        cedula = EmpleadoService._validate_cedula(data.get("cedula"))
        EmpleadoService._ensure_unique_cedula(cedula)
        nombres = EmpleadoService._validate_name(nombres, "nombres")
        apellidos = EmpleadoService._validate_name(apellidos, "apellidos")
        telefono = EmpleadoService._validate_telefono(
            data.get("telefono") or data.get("celular")
        )
        horas_contratadas = EmpleadoService._validate_hours(
            data.get("horas_contratadas", Decimal("40.00")),
            "horas_contratadas",
        )
        horas_maximas_semana = EmpleadoService._validate_hours(
            data.get("horas_maximas_semana", Decimal("48.00")),
            "horas_maximas_semana",
        )
        EmpleadoService._validate_hours_relation(
            horas_contratadas,
            horas_maximas_semana,
        )
        fecha_ingreso = EmpleadoService._validate_fecha_ingreso(
            data.get("fecha_ingreso")
        )
        activo = data.get("activo", True)
        if not isinstance(activo, bool):
            raise EmpleadoServiceError(
                "El campo activo debe ser booleano",
                "INVALID_ACTIVE_STATUS",
                400,
            )

        try:
            now = utc_now()
            usuario = Usuario(
                id_rol=rol.id_rol,
                nombre_usuario=username,
                correo=correo,
                activo=activo,
                fecha_creacion=now,
                fecha_actualizacion=now,
            )
            usuario.set_password(password)
            db.session.add(usuario)
            db.session.flush()

            empleado = Empleado(
                id_usuario=usuario.id_usuario,
                id_cargo=id_cargo,
                id_area=id_area,
                cedula=cedula,
                nombres=nombres,
                apellidos=apellidos,
                telefono=telefono,
                horas_contratadas=horas_contratadas,
                horas_maximas_semana=horas_maximas_semana,
                fecha_ingreso=fecha_ingreso,
                activo=activo,
                creado_por=actor_id,
                actualizado_por=actor_id,
                fecha_creacion=now,
                fecha_actualizacion=now,
            )
            db.session.add(empleado)
            db.session.commit()
            return empleado
        except IntegrityError as exc:
            db.session.rollback()
            raise EmpleadoServiceError(
                "No fue posible crear el usuario y empleado por datos duplicados",
                "EMPLOYEE_CONFLICT",
                409,
            ) from exc
        except SQLAlchemyError as exc:
            db.session.rollback()
            raise EmpleadoServiceError(
                "No fue posible crear el usuario y empleado",
                "DATABASE_ERROR",
                500,
            ) from exc

    @staticmethod
    def _validate_fields(data, allowed_fields):
        unknown_fields = set(data) - allowed_fields
        if unknown_fields:
            raise EmpleadoServiceError(
                f"Campos no permitidos: {', '.join(sorted(unknown_fields))}",
                "INVALID_FIELDS",
                400,
            )

    @staticmethod
    def _validate_positive_id(value, field_name):
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            raise EmpleadoServiceError(
                f"El campo {field_name} debe ser un entero positivo",
                "INVALID_ID",
                400,
            )
        return value

    @staticmethod
    def _get_active_usuario(id_usuario):
        usuario = db.session.get(Usuario, id_usuario)
        if usuario is None:
            raise EmpleadoServiceError(
                "El usuario no existe",
                "USUARIO_NOT_FOUND",
                404,
            )
        if not usuario.activo:
            raise EmpleadoServiceError(
                "El usuario está inactivo",
                "USUARIO_INACTIVE",
                400,
            )
        return usuario

    @staticmethod
    def _ensure_usuario_available(id_usuario, exclude_id=None):
        query = Empleado.query.filter(Empleado.id_usuario == id_usuario)
        if exclude_id is not None:
            query = query.filter(Empleado.id_empleado != exclude_id)
        if query.first() is not None:
            raise EmpleadoServiceError(
                "El usuario ya está asociado a otro empleado",
                "USUARIO_ALREADY_ASSIGNED",
                409,
            )

    @staticmethod
    def _get_active_cargo(id_cargo):
        cargo = db.session.get(Cargo, id_cargo)
        if cargo is None:
            raise EmpleadoServiceError(
                "El cargo no existe",
                "CARGO_NOT_FOUND",
                404,
            )
        if not cargo.activo:
            raise EmpleadoServiceError(
                "El cargo está inactivo",
                "CARGO_INACTIVE",
                400,
            )
        return cargo

    @staticmethod
    def _validate_optional_area(value):
        if value is None:
            return None
        return EmpleadoService._validate_positive_id(value, "id_area")

    @staticmethod
    def _get_active_area(id_area):
        area = db.session.get(Area, id_area)
        if area is None:
            raise EmpleadoServiceError(
                "El área no existe",
                "AREA_NOT_FOUND",
                404,
            )
        if not area.activo:
            raise EmpleadoServiceError(
                "El área está inactiva",
                "AREA_INACTIVE",
                400,
            )
        return area

    @staticmethod
    def _split_full_name(value):
        """Divide un nombre completo recibido desde formularios simplificados."""

        if not isinstance(value, str) or not value.strip():
            return None, None
        parts = value.strip().split()
        if len(parts) == 1:
            return parts[0], "Sin apellido"
        return " ".join(parts[:-1]), parts[-1]

    @staticmethod
    def _validate_cedula(cedula):
        if not isinstance(cedula, str) or not cedula.strip():
            raise EmpleadoServiceError(
                "La cédula es obligatoria",
                "INVALID_CEDULA",
                400,
            )
        cedula = cedula.strip()
        if len(cedula) > 20:
            raise EmpleadoServiceError(
                "La cédula debe tener 10 dígitos.",
                "INVALID_CEDULA",
                400,
            )
        if not cedula.isdigit() or len(cedula) != 10:
            raise EmpleadoServiceError(
                "La cédula debe tener 10 dígitos.",
                "INVALID_CEDULA",
                400,
            )
        return cedula

    @staticmethod
    def _ensure_unique_cedula(cedula, exclude_id=None):
        query = Empleado.query.filter(
            func.lower(Empleado.cedula) == cedula.lower()
        )
        if exclude_id is not None:
            query = query.filter(Empleado.id_empleado != exclude_id)
        if query.first() is not None:
            raise EmpleadoServiceError(
                "Ya existe un empleado con esta cédula.",
                "CEDULA_ALREADY_EXISTS",
                409,
            )

    @staticmethod
    def _validate_name(value, field_name):
        label = "Los nombres" if field_name == "nombres" else "Los apellidos"
        if not isinstance(value, str) or not value.strip():
            raise EmpleadoServiceError(
                f"{label} son obligatorios",
                f"INVALID_{field_name.upper()}",
                400,
            )
        value = value.strip()
        if len(value) > 100:
            raise EmpleadoServiceError(
                f"{label} no pueden exceder 100 caracteres",
                f"INVALID_{field_name.upper()}",
                400,
            )
        return value

    @staticmethod
    def _validate_telefono(telefono):
        if telefono is None:
            return None
        if not isinstance(telefono, str):
            raise EmpleadoServiceError(
                "El teléfono debe ser texto",
                "INVALID_TELEFONO",
                400,
            )
        telefono = telefono.strip()
        if telefono and (not telefono.isdigit() or len(telefono) != 10):
            raise EmpleadoServiceError(
                "El celular debe tener 10 dígitos.",
                "INVALID_TELEFONO",
                400,
            )
        return telefono or None

    @staticmethod
    def _validate_hours(value, field_name):
        if isinstance(value, bool) or not isinstance(
            value, (int, float, Decimal)
        ):
            raise EmpleadoServiceError(
                f"El campo {field_name} debe ser un número positivo",
                "INVALID_HOURS",
                400,
            )
        try:
            hours = Decimal(str(value))
        except (InvalidOperation, ValueError):
            hours = Decimal("0")
        if (
            not hours.is_finite()
            or hours <= 0
            or hours > Decimal("999.99")
            or hours.as_tuple().exponent < -2
        ):
            raise EmpleadoServiceError(
                f"El campo {field_name} debe ser un número positivo "
                "con máximo dos decimales",
                "INVALID_HOURS",
                400,
            )
        return hours

    @staticmethod
    def _validate_hours_relation(horas_contratadas, horas_maximas_semana):
        """Evita contratos imposibles para la posterior planificación de turnos."""

        if horas_contratadas > horas_maximas_semana:
            raise EmpleadoServiceError(
                "Las horas contratadas no pueden superar las horas máximas semanales",
                "INVALID_HOURS_RANGE",
                400,
            )

    @staticmethod
    def _validate_fecha_ingreso(value):
        if value is None:
            return None
        if not isinstance(value, str):
            raise EmpleadoServiceError(
                "La fecha de ingreso debe tener formato YYYY-MM-DD",
                "INVALID_ENTRY_DATE",
                400,
            )
        try:
            return date.fromisoformat(value)
        except ValueError as exc:
            raise EmpleadoServiceError(
                "La fecha de ingreso debe tener formato YYYY-MM-DD",
                "INVALID_ENTRY_DATE",
                400,
            ) from exc

    @staticmethod
    def _commit():
        try:
            db.session.commit()
        except IntegrityError as exc:
            db.session.rollback()
            raise EmpleadoServiceError(
                "Ya existe un empleado con esta cédula.",
                "EMPLOYEE_CONFLICT",
                409,
            ) from exc
        except SQLAlchemyError as exc:
            db.session.rollback()
            raise EmpleadoServiceError(
                "No fue posible guardar el empleado",
                "DATABASE_ERROR",
                500,
            ) from exc
