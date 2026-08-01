"""Servicios de catálogo para áreas operativas.

Este módulo pertenece a la capa de servicios. Valida reglas de negocio de
áreas, aplica unicidad de nombres y evita desactivar áreas aún usadas por
empleados o requerimientos activos.
"""

from sqlalchemy import func
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from database.connection import db
from models.area import Area
from models.empleado import Empleado
from models.requerimiento_turno import RequerimientoTurno
from utils.datetime_utils import utc_now


class AreaServiceError(Exception):
    """Error controlado del servicio de áreas con código HTTP y de negocio."""

    def __init__(self, message, error_code, status_code):
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.status_code = status_code


class AreaService:
    """Operaciones de consulta y mantenimiento del catálogo de áreas."""

    CREATE_FIELDS = {"nombre", "descripcion"}
    UPDATE_FIELDS = CREATE_FIELDS

    @staticmethod
    def list_areas(incluir_inactivos=False):
        query = Area.query
        if not incluir_inactivos:
            query = query.filter(Area.activo.is_(True))
        return query.order_by(Area.id_area.asc()).all()

    @staticmethod
    def get_area_by_id(id_area):
        area = db.session.get(Area, id_area)
        if area is None:
            raise AreaServiceError(
                "El área no existe",
                "AREA_NOT_FOUND",
                404,
            )
        return area

    @staticmethod
    def create_area(data):
        AreaService._validate_fields(data, AreaService.CREATE_FIELDS)
        nombre = AreaService._validate_nombre(data.get("nombre"))
        descripcion = AreaService._validate_descripcion(
            data.get("descripcion")
        )
        AreaService._ensure_unique_nombre(nombre)

        now = utc_now()
        area = Area(
            nombre=nombre,
            descripcion=descripcion,
            activo=True,
            fecha_creacion=now,
            fecha_actualizacion=now,
        )
        db.session.add(area)
        AreaService._commit()
        return area

    @staticmethod
    def update_area(id_area, data):
        area = AreaService.get_area_by_id(id_area)
        AreaService._validate_fields(data, AreaService.UPDATE_FIELDS)
        if not data:
            raise AreaServiceError(
                "Debe proporcionar al menos un campo para actualizar",
                "MISSING_FIELDS",
                400,
            )

        nombre = area.nombre
        descripcion = area.descripcion

        if "nombre" in data:
            nombre = AreaService._validate_nombre(data["nombre"])
            AreaService._ensure_unique_nombre(nombre, exclude_id=id_area)

        if "descripcion" in data:
            descripcion = AreaService._validate_descripcion(
                data["descripcion"]
            )

        area.nombre = nombre
        area.descripcion = descripcion
        area.fecha_actualizacion = utc_now()
        AreaService._commit()
        return area

    @staticmethod
    def activate_area(id_area):
        area = AreaService.get_area_by_id(id_area)
        area.activo = True
        area.fecha_actualizacion = utc_now()
        AreaService._commit()
        return area

    @staticmethod
    def deactivate_area(id_area):
        """Desactiva un área solo si no participa en datos operativos activos."""

        area = AreaService.get_area_by_id(id_area)
        dependencies = AreaService._active_dependencies(id_area)
        if dependencies:
            raise AreaServiceError(
                "No se puede desactivar el área porque tiene dependencias activas: "
                + ", ".join(dependencies),
                "AREA_HAS_ACTIVE_DEPENDENCIES",
                409,
            )

        area.activo = False
        area.fecha_actualizacion = utc_now()
        AreaService._commit()
        return area

    @staticmethod
    def _validate_fields(data, allowed_fields):
        unknown_fields = set(data) - allowed_fields
        if unknown_fields:
            raise AreaServiceError(
                f"Campos no permitidos: {', '.join(sorted(unknown_fields))}",
                "INVALID_FIELDS",
                400,
            )

    @staticmethod
    def _validate_nombre(nombre):
        if not isinstance(nombre, str) or not nombre.strip():
            raise AreaServiceError(
                "El nombre del área es obligatorio",
                "INVALID_NAME",
                400,
            )

        nombre = nombre.strip()
        if len(nombre) > 100:
            raise AreaServiceError(
                "El nombre del área no puede exceder 100 caracteres",
                "INVALID_NAME",
                400,
            )
        return nombre

    @staticmethod
    def _validate_descripcion(descripcion):
        if descripcion is None:
            return None
        if not isinstance(descripcion, str):
            raise AreaServiceError(
                "La descripción debe ser texto",
                "INVALID_DESCRIPTION",
                400,
            )
        return descripcion.strip() or None

    @staticmethod
    def _ensure_unique_nombre(nombre, exclude_id=None):
        normalized = nombre.strip().lower()
        query = Area.query.filter(func.lower(func.trim(Area.nombre)) == normalized)
        if exclude_id is not None:
            query = query.filter(Area.id_area != exclude_id)
        if query.first() is not None:
            raise AreaServiceError(
                "Ya existe un área con ese nombre",
                "AREA_ALREADY_EXISTS",
                409,
            )

    @staticmethod
    def _active_dependencies(id_area):
        dependencies = []
        if Empleado.query.filter_by(id_area=id_area, activo=True).first():
            dependencies.append("empleados activos")
        if RequerimientoTurno.query.filter_by(
            id_area=id_area, activo=True
        ).first():
            dependencies.append("requerimientos activos")
        return dependencies

    @staticmethod
    def _commit():
        try:
            db.session.commit()
        except IntegrityError as exc:
            db.session.rollback()
            raise AreaServiceError(
                "Ya existe un área con ese nombre",
                "AREA_ALREADY_EXISTS",
                409,
            ) from exc
        except SQLAlchemyError as exc:
            db.session.rollback()
            raise AreaServiceError(
                "No fue posible guardar el área",
                "DATABASE_ERROR",
                500,
            ) from exc
