"""Servicios de catálogo para cargos laborales.

Este módulo pertenece a la capa de servicios. Controla validaciones,
normalización, auditoría de usuario y persistencia del catálogo de cargos.
"""

from sqlalchemy import func
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from database.connection import db
from models.cargo import Cargo, utc_now


class CargoServiceError(Exception):
    """Error controlado del servicio de cargos con código HTTP y de negocio."""

    def __init__(self, message, error_code, status_code):
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.status_code = status_code


class CargoService:
    """Operaciones de consulta y mantenimiento del catálogo de cargos."""

    CREATE_FIELDS = {"nombre", "descripcion"}
    UPDATE_FIELDS = CREATE_FIELDS

    @staticmethod
    def list_cargos(activo=True):
        query = Cargo.query
        if activo is not None:
            query = query.filter(Cargo.activo.is_(activo))
        return query.order_by(Cargo.id_cargo.asc()).all()

    @staticmethod
    def get_cargo_by_id(id_cargo):
        cargo = db.session.get(Cargo, id_cargo)
        if cargo is None:
            raise CargoServiceError(
                "El cargo no existe",
                "CARGO_NOT_FOUND",
                404,
            )
        return cargo

    @staticmethod
    def create_cargo(data, actor_id=None):
        CargoService._validate_fields(data, CargoService.CREATE_FIELDS)
        nombre = CargoService._validate_nombre(data.get("nombre"))
        descripcion = CargoService._validate_descripcion(
            data.get("descripcion")
        )
        CargoService._ensure_unique_nombre(nombre)

        now = utc_now()
        cargo = Cargo(
            nombre=nombre,
            descripcion=descripcion,
            activo=True,
            creado_por=actor_id,
            actualizado_por=actor_id,
            fecha_creacion=now,
            fecha_actualizacion=now,
        )
        db.session.add(cargo)
        CargoService._commit()
        return cargo

    @staticmethod
    def update_cargo(id_cargo, data, actor_id=None):
        cargo = CargoService.get_cargo_by_id(id_cargo)
        CargoService._validate_fields(data, CargoService.UPDATE_FIELDS)
        if not data:
            raise CargoServiceError(
                "Debe proporcionar al menos un campo para actualizar",
                "MISSING_FIELDS",
                400,
            )

        nombre = cargo.nombre
        descripcion = cargo.descripcion

        if "nombre" in data:
            nombre = CargoService._validate_nombre(data["nombre"])
            CargoService._ensure_unique_nombre(nombre, exclude_id=id_cargo)

        if "descripcion" in data:
            descripcion = CargoService._validate_descripcion(
                data["descripcion"]
            )

        cargo.nombre = nombre
        cargo.descripcion = descripcion
        cargo.actualizado_por = actor_id
        cargo.fecha_actualizacion = utc_now()
        CargoService._commit()
        return cargo

    @staticmethod
    def change_status(id_cargo, activo, actor_id=None):
        """Activa o desactiva un cargo conservando historial y auditoría."""

        if not isinstance(activo, bool):
            raise CargoServiceError(
                "El campo activo debe ser booleano",
                "INVALID_ACTIVE_STATUS",
                400,
            )

        cargo = CargoService.get_cargo_by_id(id_cargo)
        cargo.activo = activo
        cargo.actualizado_por = actor_id
        cargo.fecha_actualizacion = utc_now()
        CargoService._commit()
        return cargo

    @staticmethod
    def deactivate_cargo(id_cargo, actor_id=None):
        return CargoService.change_status(id_cargo, False, actor_id)

    @staticmethod
    def _validate_fields(data, allowed_fields):
        unknown_fields = set(data) - allowed_fields
        if unknown_fields:
            raise CargoServiceError(
                f"Campos no permitidos: {', '.join(sorted(unknown_fields))}",
                "INVALID_FIELDS",
                400,
            )

    @staticmethod
    def _validate_nombre(nombre):
        if not isinstance(nombre, str) or not nombre.strip():
            raise CargoServiceError(
                "El nombre del cargo es obligatorio",
                "INVALID_NAME",
                400,
            )

        nombre = nombre.strip()
        if len(nombre) > 100:
            raise CargoServiceError(
                "El nombre del cargo no puede exceder 100 caracteres",
                "INVALID_NAME",
                400,
            )
        return nombre

    @staticmethod
    def _validate_descripcion(descripcion):
        if descripcion is None:
            return None
        if not isinstance(descripcion, str):
            raise CargoServiceError(
                "La descripción debe ser texto",
                "INVALID_DESCRIPTION",
                400,
            )
        return descripcion.strip() or None

    @staticmethod
    def _ensure_unique_nombre(nombre, exclude_id=None):
        query = Cargo.query.filter(func.lower(Cargo.nombre) == nombre.lower())
        if exclude_id is not None:
            query = query.filter(Cargo.id_cargo != exclude_id)
        if query.first() is not None:
            raise CargoServiceError(
                "Ya existe un cargo con ese nombre",
                "CARGO_ALREADY_EXISTS",
                409,
            )

    @staticmethod
    def _commit():
        try:
            db.session.commit()
        except IntegrityError as exc:
            db.session.rollback()
            raise CargoServiceError(
                "Ya existe un cargo con ese nombre",
                "CARGO_ALREADY_EXISTS",
                409,
            ) from exc
        except SQLAlchemyError as exc:
            db.session.rollback()
            raise CargoServiceError(
                "No fue posible guardar el cargo",
                "DATABASE_ERROR",
                500,
            ) from exc
