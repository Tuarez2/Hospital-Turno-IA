"""Servicios de preferencias de turno.

Este módulo pertenece a la capa de servicios. Administra preferencias blandas
que la IA usa para ordenar candidatos sin impedir cobertura obligatoria.
"""

from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from database.connection import db
from models.empleado import Empleado
from models.preferencia_turno import PreferenciaTurno
from models.turno import Turno
from utils.datetime_utils import utc_now


class PreferenciaServiceError(Exception):
    """Error controlado del servicio de preferencias de turno."""

    def __init__(self, message, error_code, status_code):
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.status_code = status_code


class PreferenciaService:
    """Casos de uso para preferencias PREFERIDO y EVITAR por empleado."""

    TIPOS_VALIDOS = {"PREFERIDO", "EVITAR"}
    CREATE_FIELDS = {
        "id_empleado",
        "id_turno",
        "tipo_preferencia",
        "peso",
    }
    UPDATE_FIELDS = CREATE_FIELDS
    REQUIRED_FIELDS = CREATE_FIELDS
    FILTER_FIELDS = {
        "id_empleado",
        "id_turno",
        "tipo_preferencia",
        "activo",
    }

    @staticmethod
    def listar_preferencias_turno(filtros=None):
        filtros = filtros or {}
        PreferenciaService._validate_fields(
            filtros,
            PreferenciaService.FILTER_FIELDS,
        )

        query = PreferenciaTurno.query
        if "id_empleado" in filtros:
            id_empleado = PreferenciaService._validate_id(
                filtros["id_empleado"],
                "id_empleado",
                "INVALID_EMPLOYEE_FILTER",
            )
            query = query.filter(
                PreferenciaTurno.id_empleado == id_empleado
            )
        if "id_turno" in filtros:
            id_turno = PreferenciaService._validate_id(
                filtros["id_turno"],
                "id_turno",
                "INVALID_SHIFT_FILTER",
            )
            query = query.filter(PreferenciaTurno.id_turno == id_turno)
        if "tipo_preferencia" in filtros:
            tipo = PreferenciaService._validate_type(
                filtros["tipo_preferencia"]
            )
            query = query.filter(PreferenciaTurno.tipo_preferencia == tipo)

        activo = PreferenciaService._validate_active_filter(
            filtros.get("activo", "true")
        )
        if activo is not None:
            query = query.filter(PreferenciaTurno.activo.is_(activo))

        return query.order_by(PreferenciaTurno.id_preferencia.asc()).all()

    @staticmethod
    def obtener_preferencia_turno_por_id(id_preferencia):
        preferencia = db.session.get(PreferenciaTurno, id_preferencia)
        if preferencia is None:
            raise PreferenciaServiceError(
                "La preferencia de turno no existe",
                "PREFERENCIA_NOT_FOUND",
                404,
            )
        return preferencia

    @staticmethod
    def crear_preferencia_turno(data, actor_id=None):
        PreferenciaService._validate_fields(
            data,
            PreferenciaService.CREATE_FIELDS,
        )
        missing_fields = PreferenciaService.REQUIRED_FIELDS - set(data)
        if missing_fields:
            raise PreferenciaServiceError(
                "Campos obligatorios faltantes: "
                + ", ".join(sorted(missing_fields)),
                "MISSING_FIELDS",
                400,
            )

        id_empleado = PreferenciaService._validate_id(
            data["id_empleado"],
            "id_empleado",
            "INVALID_EMPLOYEE_ID",
        )
        id_turno = PreferenciaService._validate_id(
            data["id_turno"],
            "id_turno",
            "INVALID_SHIFT_ID",
        )
        tipo = PreferenciaService._validate_type(data["tipo_preferencia"])
        peso = PreferenciaService._validate_weight(data["peso"])
        PreferenciaService._get_active_employee(id_empleado)
        PreferenciaService._get_active_shift(id_turno)
        PreferenciaService._ensure_unique_active(id_empleado, id_turno)

        now = utc_now()
        preferencia = PreferenciaTurno(
            id_empleado=id_empleado,
            id_turno=id_turno,
            tipo_preferencia=tipo,
            peso=peso,
            activo=True,
            creado_por=actor_id,
            actualizado_por=actor_id,
            fecha_creacion=now,
            fecha_actualizacion=now,
        )
        db.session.add(preferencia)
        PreferenciaService._commit()
        return preferencia

    @staticmethod
    def actualizar_preferencia_turno(id_preferencia, data, actor_id=None):
        preferencia = PreferenciaService.obtener_preferencia_turno_por_id(
            id_preferencia
        )
        PreferenciaService._validate_fields(
            data,
            PreferenciaService.UPDATE_FIELDS,
        )
        if not data:
            raise PreferenciaServiceError(
                "Debe proporcionar al menos un campo para actualizar",
                "MISSING_FIELDS",
                400,
            )

        id_empleado = preferencia.id_empleado
        id_turno = preferencia.id_turno
        tipo = preferencia.tipo_preferencia
        peso = preferencia.peso

        if "id_empleado" in data:
            id_empleado = PreferenciaService._validate_id(
                data["id_empleado"],
                "id_empleado",
                "INVALID_EMPLOYEE_ID",
            )
        if "id_turno" in data:
            id_turno = PreferenciaService._validate_id(
                data["id_turno"],
                "id_turno",
                "INVALID_SHIFT_ID",
            )
        if "tipo_preferencia" in data:
            tipo = PreferenciaService._validate_type(
                data["tipo_preferencia"]
            )
        if "peso" in data:
            peso = PreferenciaService._validate_weight(data["peso"])

        PreferenciaService._get_active_employee(id_empleado)
        PreferenciaService._get_active_shift(id_turno)
        if preferencia.activo:
            PreferenciaService._ensure_unique_active(
                id_empleado,
                id_turno,
                exclude_id=id_preferencia,
            )

        preferencia.id_empleado = id_empleado
        preferencia.id_turno = id_turno
        preferencia.tipo_preferencia = tipo
        preferencia.peso = peso
        preferencia.actualizado_por = actor_id
        preferencia.fecha_actualizacion = utc_now()
        PreferenciaService._commit()
        return preferencia

    @staticmethod
    def desactivar_preferencia_turno(id_preferencia, actor_id=None):
        preferencia = PreferenciaService.obtener_preferencia_turno_por_id(
            id_preferencia
        )
        preferencia.activo = False
        preferencia.actualizado_por = actor_id
        preferencia.fecha_actualizacion = utc_now()
        PreferenciaService._commit()
        return preferencia

    @staticmethod
    def activar_preferencia_turno(id_preferencia, actor_id=None):
        preferencia = PreferenciaService.obtener_preferencia_turno_por_id(
            id_preferencia
        )
        PreferenciaService._get_active_employee(preferencia.id_empleado)
        PreferenciaService._get_active_shift(preferencia.id_turno)
        PreferenciaService._ensure_unique_active(
            preferencia.id_empleado,
            preferencia.id_turno,
            exclude_id=id_preferencia,
        )
        preferencia.activo = True
        preferencia.actualizado_por = actor_id
        preferencia.fecha_actualizacion = utc_now()
        PreferenciaService._commit()
        return preferencia

    @staticmethod
    def _validate_fields(data, allowed_fields):
        if not isinstance(data, dict):
            raise PreferenciaServiceError(
                "Los datos deben ser un objeto",
                "BAD_REQUEST",
                400,
            )
        unknown_fields = set(data) - allowed_fields
        if unknown_fields:
            raise PreferenciaServiceError(
                "Campos no permitidos: "
                + ", ".join(sorted(unknown_fields)),
                "INVALID_FIELDS",
                400,
            )

    @staticmethod
    def _validate_id(value, field_name, error_code):
        if isinstance(value, bool):
            valid_id = None
        elif isinstance(value, int):
            valid_id = value
        elif isinstance(value, str) and value.isdigit():
            valid_id = int(value)
        else:
            valid_id = None
        if valid_id is None or valid_id <= 0:
            raise PreferenciaServiceError(
                f"El campo {field_name} debe ser un entero positivo",
                error_code,
                400,
            )
        return valid_id

    @staticmethod
    def _validate_type(value):
        if not isinstance(value, str):
            tipo = None
        else:
            tipo = value.strip().upper()
        if tipo not in PreferenciaService.TIPOS_VALIDOS:
            raise PreferenciaServiceError(
                "El tipo de preferencia debe ser PREFERIDO o EVITAR",
                "INVALID_PREFERENCE_TYPE",
                400,
            )
        return tipo

    @staticmethod
    def _validate_weight(value):
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            raise PreferenciaServiceError(
                "El peso debe ser un entero mayor a cero",
                "INVALID_WEIGHT",
                400,
            )
        return value

    @staticmethod
    def _validate_active_filter(value):
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            normalized = value.strip().lower()
            if normalized == "true":
                return True
            if normalized == "false":
                return False
            if normalized == "all":
                return None
        raise PreferenciaServiceError(
            "El parámetro activo debe ser true, false o all",
            "INVALID_ACTIVE_FILTER",
            400,
        )

    @staticmethod
    def _get_active_employee(id_empleado):
        empleado = db.session.get(Empleado, id_empleado)
        if empleado is None:
            raise PreferenciaServiceError(
                "El empleado no existe",
                "EMPLEADO_NOT_FOUND",
                404,
            )
        if not empleado.activo:
            raise PreferenciaServiceError(
                "El empleado está inactivo",
                "EMPLEADO_INACTIVE",
                400,
            )
        return empleado

    @staticmethod
    def _get_active_shift(id_turno):
        turno = db.session.get(Turno, id_turno)
        if turno is None:
            raise PreferenciaServiceError(
                "El turno no existe",
                "TURNO_NOT_FOUND",
                404,
            )
        if not turno.activo:
            raise PreferenciaServiceError(
                "El turno está inactivo",
                "TURNO_INACTIVE",
                400,
            )
        return turno

    @staticmethod
    def _ensure_unique_active(id_empleado, id_turno, exclude_id=None):
        query = PreferenciaTurno.query.filter_by(
            id_empleado=id_empleado,
            id_turno=id_turno,
            activo=True,
        )
        if exclude_id is not None:
            query = query.filter(
                PreferenciaTurno.id_preferencia != exclude_id
            )
        if query.first() is not None:
            raise PreferenciaServiceError(
                "Ya existe una preferencia activa para el empleado y turno",
                "PREFERENCIA_ALREADY_EXISTS",
                409,
            )

    @staticmethod
    def _commit():
        try:
            db.session.commit()
        except IntegrityError as exc:
            db.session.rollback()
            raise PreferenciaServiceError(
                "Ya existe una preferencia activa para el empleado y turno",
                "PREFERENCIA_ALREADY_EXISTS",
                409,
            ) from exc
        except SQLAlchemyError as exc:
            db.session.rollback()
            raise PreferenciaServiceError(
                "No fue posible guardar la preferencia de turno",
                "DATABASE_ERROR",
                500,
            ) from exc
