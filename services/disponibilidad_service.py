"""Servicios de disponibilidad administrativa.

Este módulo pertenece a la capa de servicios. Gestiona reglas por empleado,
fecha y turno que pueden habilitar o bloquear asignaciones manuales y de IA.
"""

from datetime import date, datetime

from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from database.connection import db
from models.disponibilidad import Disponibilidad
from models.empleado import Empleado
from models.turno import Turno
from utils.datetime_utils import utc_now


class DisponibilidadServiceError(Exception):
    """Error controlado del servicio de disponibilidad."""

    def __init__(self, message, error_code, status_code):
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.status_code = status_code


class DisponibilidadService:
    """Casos de uso para consultar y mantener disponibilidad de empleados."""

    CREATE_FIELDS = {
        "id_empleado",
        "id_turno",
        "fecha",
        "disponible",
        "motivo",
    }
    UPDATE_FIELDS = CREATE_FIELDS
    REQUIRED_FIELDS = {"id_empleado", "id_turno", "fecha"}
    FILTER_FIELDS = {"id_empleado", "id_turno", "fecha", "disponible"}

    @staticmethod
    def listar_disponibilidades(filtros=None):
        filtros = filtros or {}
        DisponibilidadService._validate_fields(
            filtros,
            DisponibilidadService.FILTER_FIELDS,
        )

        query = Disponibilidad.query
        if "id_empleado" in filtros:
            id_empleado = DisponibilidadService._validate_id(
                filtros["id_empleado"],
                "id_empleado",
                "INVALID_EMPLOYEE_FILTER",
            )
            query = query.filter(
                Disponibilidad.id_empleado == id_empleado
            )
        if "id_turno" in filtros:
            id_turno = DisponibilidadService._validate_id(
                filtros["id_turno"],
                "id_turno",
                "INVALID_SHIFT_FILTER",
            )
            query = query.filter(Disponibilidad.id_turno == id_turno)
        if "fecha" in filtros:
            fecha = DisponibilidadService._validate_date(filtros["fecha"])
            query = query.filter(Disponibilidad.fecha == fecha)
        if "disponible" in filtros:
            disponible = DisponibilidadService._validate_boolean_filter(
                filtros["disponible"]
            )
            query = query.filter(Disponibilidad.disponible.is_(disponible))

        return query.order_by(Disponibilidad.id_disponibilidad.asc()).all()

    @staticmethod
    def obtener_disponibilidad_por_id(id_disponibilidad):
        disponibilidad = db.session.get(Disponibilidad, id_disponibilidad)
        if disponibilidad is None:
            raise DisponibilidadServiceError(
                "La disponibilidad no existe",
                "DISPONIBILIDAD_NOT_FOUND",
                404,
            )
        return disponibilidad

    @staticmethod
    def crear_disponibilidad(data, actor_id=None):
        """Crea una regla única de disponibilidad para empleado, fecha y turno."""

        DisponibilidadService._validate_fields(
            data,
            DisponibilidadService.CREATE_FIELDS,
        )
        missing_fields = DisponibilidadService.REQUIRED_FIELDS - set(data)
        if missing_fields:
            raise DisponibilidadServiceError(
                "Campos obligatorios faltantes: "
                + ", ".join(sorted(missing_fields)),
                "MISSING_FIELDS",
                400,
            )

        id_empleado = DisponibilidadService._validate_id(
            data["id_empleado"],
            "id_empleado",
            "INVALID_EMPLOYEE_ID",
        )
        id_turno = DisponibilidadService._validate_id(
            data["id_turno"],
            "id_turno",
            "INVALID_SHIFT_ID",
        )
        fecha = DisponibilidadService._validate_date(data["fecha"])
        empleado = DisponibilidadService._get_active_employee(id_empleado)
        turno = DisponibilidadService._get_active_shift(id_turno)
        disponible = DisponibilidadService._validate_available(
            data.get("disponible", True)
        )
        motivo = DisponibilidadService._validate_reason(data.get("motivo"))
        DisponibilidadService._ensure_unique(
            empleado.id_empleado,
            fecha,
            turno.id_turno,
        )

        now = utc_now()
        disponibilidad = Disponibilidad(
            id_empleado=empleado.id_empleado,
            id_turno=turno.id_turno,
            fecha=fecha,
            disponible=disponible,
            motivo=motivo,
            creado_por=actor_id,
            actualizado_por=actor_id,
            fecha_creacion=now,
            fecha_actualizacion=now,
        )
        db.session.add(disponibilidad)
        DisponibilidadService._commit()
        return disponibilidad

    @staticmethod
    def actualizar_disponibilidad(
        id_disponibilidad,
        data,
        actor_id=None,
    ):
        disponibilidad = (
            DisponibilidadService.obtener_disponibilidad_por_id(
                id_disponibilidad
            )
        )
        DisponibilidadService._validate_fields(
            data,
            DisponibilidadService.UPDATE_FIELDS,
        )
        if not data:
            raise DisponibilidadServiceError(
                "Debe proporcionar al menos un campo para actualizar",
                "MISSING_FIELDS",
                400,
            )

        id_empleado = disponibilidad.id_empleado
        id_turno = disponibilidad.id_turno
        fecha = disponibilidad.fecha
        disponible = disponibilidad.disponible
        motivo = disponibilidad.motivo

        if "id_empleado" in data:
            id_empleado = DisponibilidadService._validate_id(
                data["id_empleado"],
                "id_empleado",
                "INVALID_EMPLOYEE_ID",
            )
        if "id_turno" in data:
            id_turno = DisponibilidadService._validate_id(
                data["id_turno"],
                "id_turno",
                "INVALID_SHIFT_ID",
            )
        if "fecha" in data:
            fecha = DisponibilidadService._validate_date(data["fecha"])
        if "disponible" in data:
            disponible = DisponibilidadService._validate_available(
                data["disponible"]
            )
        if "motivo" in data:
            motivo = DisponibilidadService._validate_reason(data["motivo"])

        DisponibilidadService._get_active_employee(id_empleado)
        DisponibilidadService._get_active_shift(id_turno)
        DisponibilidadService._ensure_unique(
            id_empleado,
            fecha,
            id_turno,
            exclude_id=id_disponibilidad,
        )

        disponibilidad.id_empleado = id_empleado
        disponibilidad.id_turno = id_turno
        disponibilidad.fecha = fecha
        disponibilidad.disponible = disponible
        disponibilidad.motivo = motivo
        disponibilidad.actualizado_por = actor_id
        disponibilidad.fecha_actualizacion = utc_now()
        DisponibilidadService._commit()
        return disponibilidad

    @staticmethod
    def eliminar_disponibilidad(id_disponibilidad):
        disponibilidad = (
            DisponibilidadService.obtener_disponibilidad_por_id(
                id_disponibilidad
            )
        )
        try:
            db.session.delete(disponibilidad)
            db.session.commit()
        except SQLAlchemyError as exc:
            db.session.rollback()
            raise DisponibilidadServiceError(
                "No fue posible eliminar la disponibilidad",
                "DATABASE_ERROR",
                500,
            ) from exc
        return disponibilidad

    @staticmethod
    def _validate_fields(data, allowed_fields):
        if not isinstance(data, dict):
            raise DisponibilidadServiceError(
                "Los datos deben ser un objeto",
                "BAD_REQUEST",
                400,
            )
        unknown_fields = set(data) - allowed_fields
        if unknown_fields:
            raise DisponibilidadServiceError(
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
            raise DisponibilidadServiceError(
                f"El campo {field_name} debe ser un entero positivo",
                error_code,
                400,
            )
        return valid_id

    @staticmethod
    def _validate_date(value):
        if isinstance(value, date) and not isinstance(value, datetime):
            return value
        if not isinstance(value, str):
            raise DisponibilidadServiceError(
                "La fecha debe usar el formato YYYY-MM-DD",
                "INVALID_DATE",
                400,
            )
        try:
            return datetime.strptime(value, "%Y-%m-%d").date()
        except ValueError as exc:
            raise DisponibilidadServiceError(
                "La fecha debe usar el formato YYYY-MM-DD",
                "INVALID_DATE",
                400,
            ) from exc

    @staticmethod
    def _validate_available(value):
        if not isinstance(value, bool):
            raise DisponibilidadServiceError(
                "El campo disponible debe ser booleano",
                "INVALID_AVAILABILITY",
                400,
            )
        return value

    @staticmethod
    def _validate_boolean_filter(value):
        if isinstance(value, bool):
            return value
        if isinstance(value, str):
            normalized = value.strip().lower()
            if normalized == "true":
                return True
            if normalized == "false":
                return False
        raise DisponibilidadServiceError(
            "El parámetro disponible debe ser true o false",
            "INVALID_AVAILABILITY_FILTER",
            400,
        )

    @staticmethod
    def _validate_reason(value):
        if value is None:
            return None
        if not isinstance(value, str):
            raise DisponibilidadServiceError(
                "El motivo debe ser texto",
                "INVALID_REASON",
                400,
            )
        return value.strip() or None

    @staticmethod
    def _get_active_employee(id_empleado):
        empleado = db.session.get(Empleado, id_empleado)
        if empleado is None:
            raise DisponibilidadServiceError(
                "El empleado no existe",
                "EMPLEADO_NOT_FOUND",
                404,
            )
        if not empleado.activo:
            raise DisponibilidadServiceError(
                "El empleado está inactivo",
                "EMPLEADO_INACTIVE",
                400,
            )
        return empleado

    @staticmethod
    def _get_active_shift(id_turno):
        turno = db.session.get(Turno, id_turno)
        if turno is None:
            raise DisponibilidadServiceError(
                "El turno no existe",
                "TURNO_NOT_FOUND",
                404,
            )
        if not turno.activo:
            raise DisponibilidadServiceError(
                "El turno está inactivo",
                "TURNO_INACTIVE",
                400,
            )
        return turno

    @staticmethod
    def _ensure_unique(
        id_empleado,
        fecha,
        id_turno,
        exclude_id=None,
    ):
        query = Disponibilidad.query.filter_by(
            id_empleado=id_empleado,
            fecha=fecha,
            id_turno=id_turno,
        )
        if exclude_id is not None:
            query = query.filter(
                Disponibilidad.id_disponibilidad != exclude_id
            )
        if query.first() is not None:
            raise DisponibilidadServiceError(
                "Ya existe una disponibilidad para el empleado, fecha y turno",
                "DISPONIBILIDAD_ALREADY_EXISTS",
                409,
            )

    @staticmethod
    def _commit():
        try:
            db.session.commit()
        except IntegrityError as exc:
            db.session.rollback()
            raise DisponibilidadServiceError(
                "Ya existe una disponibilidad para el empleado, fecha y turno",
                "DISPONIBILIDAD_ALREADY_EXISTS",
                409,
            ) from exc
        except SQLAlchemyError as exc:
            db.session.rollback()
            raise DisponibilidadServiceError(
                "No fue posible guardar la disponibilidad",
                "DATABASE_ERROR",
                500,
            ) from exc
