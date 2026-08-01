"""Servicios de solicitudes de permiso.

Este módulo pertenece a la capa de servicios. Gestiona permisos de empleados y
su cambio de estado, información que luego bloquea asignaciones en horarios e
IA cuando está aprobada.
"""

from datetime import date

from sqlalchemy.exc import SQLAlchemyError

from database.connection import db
from models.empleado import Empleado
from models.solicitud_permiso import SolicitudPermiso
from utils.datetime_utils import utc_now


class PermisoServiceError(Exception):
    """Error controlado del servicio de permisos."""

    def __init__(self, message, error_code, status_code):
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.status_code = status_code


class PermisoService:
    """Casos de uso para crear, listar y resolver permisos laborales."""

    ESTADOS = {"PENDIENTE", "APROBADO", "RECHAZADO"}

    @staticmethod
    def listar_permisos():
        return SolicitudPermiso.query.order_by(
            SolicitudPermiso.fecha_inicio.asc(),
            SolicitudPermiso.id_permiso.asc(),
        ).all()

    @staticmethod
    def listar_permisos_empleado(id_empleado):
        return SolicitudPermiso.query.filter_by(id_empleado=id_empleado).order_by(
            SolicitudPermiso.fecha_inicio.desc(),
            SolicitudPermiso.id_permiso.desc(),
        ).all()

    @staticmethod
    def obtener_permiso(id_permiso):
        permiso = db.session.get(SolicitudPermiso, id_permiso)
        if permiso is None:
            raise PermisoServiceError(
                "El permiso no existe",
                "PERMISO_NOT_FOUND",
                404,
            )
        return permiso

    @staticmethod
    def crear_permiso(data):
        id_empleado = PermisoService._positive_id(
            data.get("id_empleado"), "id_empleado"
        )
        empleado = db.session.get(Empleado, id_empleado)
        if empleado is None or not empleado.activo:
            raise PermisoServiceError(
                "El empleado no existe o está inactivo",
                "EMPLEADO_NOT_FOUND",
                404,
            )

        tipo = PermisoService._text(data.get("tipo_permiso") or data.get("tipo"), "tipo_permiso")
        fecha_inicio = PermisoService._date(data.get("fecha_inicio"), "fecha_inicio")
        fecha_fin = PermisoService._date(data.get("fecha_fin"), "fecha_fin")
        if fecha_fin < fecha_inicio:
            raise PermisoServiceError(
                "La fecha final no puede ser anterior a la inicial",
                "INVALID_DATE_RANGE",
                400,
            )

        estado = (data.get("estado") or "PENDIENTE").strip().upper()
        if estado not in PermisoService.ESTADOS:
            raise PermisoServiceError(
                "El estado inicial debe ser Pendiente, Aprobado o Rechazado",
                "INVALID_STATUS",
                400,
            )

        now = utc_now()
        permiso = SolicitudPermiso(
            id_empleado=id_empleado,
            tipo=tipo,
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
            motivo=(data.get("motivo") or "").strip() or None,
            estado=estado,
            fecha_solicitud=now,
            fecha_creacion=now,
            fecha_actualizacion=now,
        )
        db.session.add(permiso)
        PermisoService._commit()
        return permiso

    @staticmethod
    def aprobar_permiso(id_permiso, actor_id, observaciones=None):
        return PermisoService._cambiar_estado(
            id_permiso,
            "APROBADO",
            actor_id,
            observaciones,
        )

    @staticmethod
    def rechazar_permiso(id_permiso, actor_id, observaciones=None):
        return PermisoService._cambiar_estado(
            id_permiso,
            "RECHAZADO",
            actor_id,
            observaciones,
        )

    @staticmethod
    def _cambiar_estado(id_permiso, estado, actor_id, observaciones=None):
        """Centraliza aprobación y rechazo con usuario responsable y fecha."""

        permiso = PermisoService.obtener_permiso(id_permiso)
        permiso.estado = estado
        permiso.aprobado_por = actor_id
        permiso.observaciones = (observaciones or "").strip() or permiso.observaciones
        permiso.fecha_respuesta = utc_now()
        permiso.fecha_actualizacion = utc_now()
        PermisoService._commit()
        return permiso

    @staticmethod
    def _positive_id(value, field_name):
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            raise PermisoServiceError(
                f"El campo {field_name} debe ser un entero positivo",
                "INVALID_ID",
                400,
            )
        return value

    @staticmethod
    def _text(value, field_name):
        if not isinstance(value, str) or not value.strip():
            raise PermisoServiceError(
                f"El campo {field_name} es obligatorio",
                "MISSING_FIELDS",
                400,
            )
        return value.strip()

    @staticmethod
    def _date(value, field_name):
        if not isinstance(value, str):
            raise PermisoServiceError(
                f"El campo {field_name} debe tener formato YYYY-MM-DD",
                "INVALID_DATE",
                400,
            )
        try:
            return date.fromisoformat(value)
        except ValueError as exc:
            raise PermisoServiceError(
                f"El campo {field_name} debe tener formato YYYY-MM-DD",
                "INVALID_DATE",
                400,
            ) from exc

    @staticmethod
    def _commit():
        try:
            db.session.commit()
        except SQLAlchemyError as exc:
            db.session.rollback()
            raise PermisoServiceError(
                "No fue posible guardar el permiso",
                "DATABASE_ERROR",
                500,
            ) from exc
