"""Servicios de catálogo para turnos.

Este módulo pertenece a la capa de servicios. Valida ventanas horarias,
calcula duración y detecta turnos que cruzan medianoche para que horarios e IA
puedan evaluar solapamientos correctamente.
"""

import re
from datetime import datetime
from decimal import Decimal

from sqlalchemy import func
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from database.connection import db
from models.turno import Turno
from utils.datetime_utils import utc_now


class TurnoServiceError(Exception):
    """Error controlado del servicio de turnos con código HTTP y de negocio."""

    def __init__(self, message, error_code, status_code):
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.status_code = status_code


class TurnoService:
    """Operaciones de consulta, creación y actualización de turnos."""

    CREATE_FIELDS = {"nombre", "hora_inicio", "hora_fin"}
    UPDATE_FIELDS = CREATE_FIELDS
    REQUIRED_FIELDS = CREATE_FIELDS

    @staticmethod
    def list_turnos(activo=True):
        query = Turno.query
        if activo is not None:
            query = query.filter(Turno.activo.is_(activo))
        return query.order_by(Turno.id_turno.asc()).all()

    @staticmethod
    def get_turno_by_id(id_turno):
        turno = db.session.get(Turno, id_turno)
        if turno is None:
            raise TurnoServiceError(
                "El turno no existe",
                "TURNO_NOT_FOUND",
                404,
            )
        return turno

    @staticmethod
    def create_turno(data, actor_id=None):
        TurnoService._validate_fields(data, TurnoService.CREATE_FIELDS)
        missing_fields = TurnoService.REQUIRED_FIELDS - set(data)
        if missing_fields:
            raise TurnoServiceError(
                "Campos obligatorios faltantes: "
                + ", ".join(sorted(missing_fields)),
                "MISSING_FIELDS",
                400,
            )

        nombre = TurnoService._validate_nombre(data["nombre"])
        TurnoService._ensure_unique_nombre(nombre)
        hora_inicio = TurnoService._validate_time(
            data["hora_inicio"], "hora_inicio"
        )
        hora_fin = TurnoService._validate_time(data["hora_fin"], "hora_fin")
        cruza_medianoche, duracion_horas = TurnoService._time_details(
            hora_inicio, hora_fin
        )

        now = utc_now()
        turno = Turno(
            nombre=nombre,
            hora_inicio=hora_inicio,
            hora_fin=hora_fin,
            duracion_horas=duracion_horas,
            cruza_medianoche=cruza_medianoche,
            activo=True,
            creado_por=actor_id,
            actualizado_por=actor_id,
            fecha_creacion=now,
            fecha_actualizacion=now,
        )
        db.session.add(turno)
        TurnoService._commit()
        return turno

    @staticmethod
    def update_turno(id_turno, data, actor_id=None):
        turno = TurnoService.get_turno_by_id(id_turno)
        TurnoService._validate_fields(data, TurnoService.UPDATE_FIELDS)
        if not data:
            raise TurnoServiceError(
                "Debe proporcionar al menos un campo para actualizar",
                "MISSING_FIELDS",
                400,
            )

        nombre = turno.nombre
        hora_inicio = turno.hora_inicio
        hora_fin = turno.hora_fin

        if "nombre" in data:
            nombre = TurnoService._validate_nombre(data["nombre"])
            TurnoService._ensure_unique_nombre(
                nombre, exclude_id=id_turno
            )
        if "hora_inicio" in data:
            hora_inicio = TurnoService._validate_time(
                data["hora_inicio"], "hora_inicio"
            )
        if "hora_fin" in data:
            hora_fin = TurnoService._validate_time(
                data["hora_fin"], "hora_fin"
            )

        cruza_medianoche, duracion_horas = TurnoService._time_details(
            hora_inicio, hora_fin
        )
        turno.nombre = nombre
        turno.hora_inicio = hora_inicio
        turno.hora_fin = hora_fin
        turno.duracion_horas = duracion_horas
        turno.cruza_medianoche = cruza_medianoche
        turno.actualizado_por = actor_id
        turno.fecha_actualizacion = utc_now()
        TurnoService._commit()
        return turno

    @staticmethod
    def deactivate_turno(id_turno, actor_id=None):
        return TurnoService.change_status(id_turno, False, actor_id)

    @staticmethod
    def change_status(id_turno, activo, actor_id=None):
        if not isinstance(activo, bool):
            raise TurnoServiceError(
                "El campo activo debe ser booleano",
                "INVALID_ACTIVE_STATUS",
                400,
            )
        turno = TurnoService.get_turno_by_id(id_turno)
        turno.activo = activo
        turno.actualizado_por = actor_id
        turno.fecha_actualizacion = utc_now()
        TurnoService._commit()
        return turno

    @staticmethod
    def _validate_fields(data, allowed_fields):
        unknown_fields = set(data) - allowed_fields
        if unknown_fields:
            raise TurnoServiceError(
                f"Campos no permitidos: {', '.join(sorted(unknown_fields))}",
                "INVALID_FIELDS",
                400,
            )

    @staticmethod
    def _validate_nombre(nombre):
        if not isinstance(nombre, str) or not nombre.strip():
            raise TurnoServiceError(
                "El nombre del turno es obligatorio",
                "INVALID_NAME",
                400,
            )
        nombre = nombre.strip()
        if len(nombre) > 50:
            raise TurnoServiceError(
                "El nombre del turno no puede exceder 50 caracteres",
                "INVALID_NAME",
                400,
            )
        return nombre

    @staticmethod
    def _validate_time(value, field_name):
        time_pattern = r"(?:[01]\d|2[0-3]):[0-5]\d(?::[0-5]\d)?"
        if not isinstance(value, str) or not re.fullmatch(time_pattern, value):
            raise TurnoServiceError(
                f"El campo {field_name} debe tener formato HH:MM o HH:MM:SS",
                "INVALID_TIME",
                400,
            )

        time_format = "%H:%M:%S" if value.count(":") == 2 else "%H:%M"
        try:
            return datetime.strptime(value, time_format).time()
        except ValueError as exc:
            raise TurnoServiceError(
                f"El campo {field_name} debe tener formato HH:MM o HH:MM:SS",
                "INVALID_TIME",
                400,
            ) from exc

    @staticmethod
    def _time_details(hora_inicio, hora_fin):
        """Calcula cruce de medianoche y duración decimal del turno."""

        if hora_inicio == hora_fin:
            raise TurnoServiceError(
                "La hora de inicio y la hora de fin deben ser diferentes",
                "INVALID_TIME_RANGE",
                400,
            )

        start_seconds = (
            hora_inicio.hour * 3600
            + hora_inicio.minute * 60
            + hora_inicio.second
        )
        end_seconds = (
            hora_fin.hour * 3600 + hora_fin.minute * 60 + hora_fin.second
        )
        cruza_medianoche = end_seconds < start_seconds
        if cruza_medianoche:
            end_seconds += 24 * 3600
        duration = Decimal(end_seconds - start_seconds) / Decimal(3600)
        return cruza_medianoche, duration.quantize(Decimal("0.01"))

    @staticmethod
    def _ensure_unique_nombre(nombre, exclude_id=None):
        query = Turno.query.filter(func.lower(Turno.nombre) == nombre.lower())
        if exclude_id is not None:
            query = query.filter(Turno.id_turno != exclude_id)
        if query.first() is not None:
            raise TurnoServiceError(
                "Ya existe un turno con ese nombre",
                "TURNO_ALREADY_EXISTS",
                409,
            )

    @staticmethod
    def _commit():
        try:
            db.session.commit()
        except IntegrityError as exc:
            db.session.rollback()
            raise TurnoServiceError(
                "Ya existe un turno con ese nombre",
                "TURNO_ALREADY_EXISTS",
                409,
            ) from exc
        except SQLAlchemyError as exc:
            db.session.rollback()
            raise TurnoServiceError(
                "No fue posible guardar el turno",
                "DATABASE_ERROR",
                500,
            ) from exc
