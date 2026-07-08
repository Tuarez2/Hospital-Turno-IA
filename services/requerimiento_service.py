from collections import defaultdict
from datetime import date, datetime, timedelta

from sqlalchemy.orm import joinedload
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from database.connection import db
from models.area import Area
from models.cargo import Cargo, utc_now
from models.requerimiento_turno import RequerimientoTurno
from models.turno import Turno


class RequerimientoServiceError(Exception):
    def __init__(self, message, error_code, status_code):
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.status_code = status_code


class RequerimientoService:
    CREATE_FIELDS = {
        "fecha",
        "id_turno",
        "id_cargo",
        "id_area",
        "cantidad_requerida",
        "cantidad_minima",
    }
    UPDATE_FIELDS = CREATE_FIELDS
    REQUIRED_FIELDS = {"fecha", "id_turno", "id_cargo"}
    FILTER_FIELDS = {
        "fecha",
        "fecha_inicio",
        "fecha_fin",
        "id_turno",
        "id_cargo",
        "id_area",
        "activo",
    }
    RESUMEN_FILTER_FIELDS = {
        "fecha_inicio",
        "fecha_fin",
        "id_turno",
        "id_area",
    }

    @staticmethod
    def listar_requerimientos(filtros=None):
        filtros = filtros or {}
        RequerimientoService._validate_fields(
            filtros,
            RequerimientoService.FILTER_FIELDS,
        )

        query = RequerimientoTurno.query
        if "fecha" in filtros:
            fecha = RequerimientoService._validate_date(filtros["fecha"])
            query = query.filter(RequerimientoTurno.fecha == fecha)
        else:
            fecha_inicio = None
            fecha_fin = None
            if "fecha_inicio" in filtros:
                fecha_inicio = RequerimientoService._validate_date(
                    filtros["fecha_inicio"]
                )
                query = query.filter(RequerimientoTurno.fecha >= fecha_inicio)
            if "fecha_fin" in filtros:
                fecha_fin = RequerimientoService._validate_date(
                    filtros["fecha_fin"]
                )
                query = query.filter(RequerimientoTurno.fecha <= fecha_fin)
            if fecha_inicio and fecha_fin and fecha_fin < fecha_inicio:
                raise RequerimientoServiceError(
                    "La fecha_fin no puede ser menor que la fecha_inicio",
                    "INVALID_DATE_RANGE",
                    400,
                )
        if "id_turno" in filtros:
            id_turno = RequerimientoService._validate_id(
                filtros["id_turno"],
                "id_turno",
                "INVALID_SHIFT_FILTER",
            )
            query = query.filter(RequerimientoTurno.id_turno == id_turno)
        if "id_cargo" in filtros:
            id_cargo = RequerimientoService._validate_id(
                filtros["id_cargo"],
                "id_cargo",
                "INVALID_POSITION_FILTER",
            )
            query = query.filter(RequerimientoTurno.id_cargo == id_cargo)
        if "id_area" in filtros:
            id_area = RequerimientoService._validate_id(
                filtros["id_area"],
                "id_area",
                "INVALID_AREA_FILTER",
            )
            query = query.filter(RequerimientoTurno.id_area == id_area)

        activo = RequerimientoService._validate_active_filter(
            filtros.get("activo", "true")
        )
        if activo is not None:
            query = query.filter(RequerimientoTurno.activo.is_(activo))

        return query.order_by(RequerimientoTurno.id_requerimiento.asc()).all()

    @staticmethod
    def resumen_requerimientos(filtros=None):
        filtros = filtros or {}
        RequerimientoService._validate_fields(
            filtros,
            RequerimientoService.RESUMEN_FILTER_FIELDS,
        )

        id_area = None
        id_turno = None
        if filtros.get("id_area"):
            id_area = RequerimientoService._validate_id(
                filtros["id_area"],
                "id_area",
                "INVALID_AREA_FILTER",
            )
        if filtros.get("id_turno"):
            id_turno = RequerimientoService._validate_id(
                filtros["id_turno"],
                "id_turno",
                "INVALID_SHIFT_FILTER",
            )

        fecha_inicio, fecha_fin = RequerimientoService._rango_resumen(
            filtros,
            id_area,
            id_turno,
        )
        query = (
            RequerimientoTurno.query.options(
                joinedload(RequerimientoTurno.area),
                joinedload(RequerimientoTurno.turno),
                joinedload(RequerimientoTurno.cargo),
            )
            .filter(
                RequerimientoTurno.activo.is_(True),
                RequerimientoTurno.fecha >= fecha_inicio,
                RequerimientoTurno.fecha <= fecha_fin,
            )
        )
        if id_area is not None:
            query = query.filter(RequerimientoTurno.id_area == id_area)
        if id_turno is not None:
            query = query.filter(RequerimientoTurno.id_turno == id_turno)

        requerimientos = query.order_by(
            RequerimientoTurno.fecha.asc(),
            RequerimientoTurno.id_area.asc(),
            RequerimientoTurno.id_turno.asc(),
            RequerimientoTurno.id_cargo.asc(),
        ).all()
        grupos = defaultdict(list)
        for req in requerimientos:
            grupos[(req.fecha, req.id_area, req.id_turno)].append(req)

        resumen = []
        for (fecha, area_id, turno_id), detalles in sorted(grupos.items()):
            primero = detalles[0]
            turno = primero.turno
            area = primero.area
            resumen.append(
                {
                    "fecha": fecha.isoformat(),
                    "id_area": area_id,
                    "area": area.nombre if area else "Todas",
                    "id_turno": turno_id,
                    "turno": turno.nombre if turno else "",
                    "hora_inicio": RequerimientoService._format_time(
                        turno.hora_inicio if turno else None
                    ),
                    "hora_fin": RequerimientoService._format_time(
                        turno.hora_fin if turno else None
                    ),
                    "total_cargos": len({item.id_cargo for item in detalles}),
                    "total_personal_requerido": sum(
                        int(item.cantidad_requerida or 0) for item in detalles
                    ),
                    "activo": True,
                    "estado": "Activo",
                    "detalles": [
                        {
                            "id_requerimiento": item.id_requerimiento,
                            "id_cargo": item.id_cargo,
                            "cargo": item.cargo.nombre if item.cargo else "",
                            "cantidad_requerida": item.cantidad_requerida,
                            "activo": item.activo,
                        }
                        for item in detalles
                    ],
                }
            )

        return {
            "fecha_inicio": fecha_inicio.isoformat(),
            "fecha_fin": fecha_fin.isoformat(),
            "resumen": resumen,
            "total_grupos": len(resumen),
            "total_registros": len(requerimientos),
            "total_personal_requerido": sum(
                item["total_personal_requerido"] for item in resumen
            ),
        }

    @staticmethod
    def obtener_requerimiento_por_id(id_requerimiento):
        requerimiento = db.session.get(RequerimientoTurno, id_requerimiento)
        if requerimiento is None:
            raise RequerimientoServiceError(
                "El requerimiento no existe",
                "REQUERIMIENTO_NOT_FOUND",
                404,
            )
        return requerimiento

    @staticmethod
    def crear_requerimiento(data, actor_id=None):
        RequerimientoService._validate_fields(
            data,
            RequerimientoService.CREATE_FIELDS,
        )
        missing_fields = RequerimientoService.REQUIRED_FIELDS - set(data)
        if "cantidad_requerida" not in data and "cantidad_minima" not in data:
            missing_fields.add("cantidad_minima")
        if missing_fields:
            raise RequerimientoServiceError(
                "Campos obligatorios faltantes: "
                + ", ".join(sorted(missing_fields)),
                "MISSING_FIELDS",
                400,
            )

        fecha = RequerimientoService._validate_date(data["fecha"])
        id_turno = RequerimientoService._validate_id(
            data["id_turno"],
            "id_turno",
            "INVALID_SHIFT_ID",
        )
        id_cargo = RequerimientoService._validate_id(
            data["id_cargo"],
            "id_cargo",
            "INVALID_POSITION_ID",
        )
        id_area = RequerimientoService._validate_optional_area(
            data.get("id_area")
        )
        cantidad = RequerimientoService._validate_quantity(
            data.get("cantidad_requerida", data.get("cantidad_minima"))
        )
        RequerimientoService._get_active_shift(id_turno)
        RequerimientoService._get_active_position(id_cargo)
        if id_area is not None:
            RequerimientoService._get_active_area(id_area)
        RequerimientoService._ensure_unique_active(
            fecha,
            id_turno,
            id_cargo,
            id_area,
        )

        now = utc_now()
        requerimiento = RequerimientoTurno(
            fecha=fecha,
            id_turno=id_turno,
            id_cargo=id_cargo,
            id_area=id_area,
            cantidad_requerida=cantidad,
            activo=True,
            creado_por=actor_id,
            actualizado_por=actor_id,
            fecha_creacion=now,
            fecha_actualizacion=now,
        )
        db.session.add(requerimiento)
        RequerimientoService._commit()
        return requerimiento

    @staticmethod
    def actualizar_requerimiento(id_requerimiento, data, actor_id=None):
        requerimiento = RequerimientoService.obtener_requerimiento_por_id(
            id_requerimiento
        )
        RequerimientoService._validate_fields(
            data,
            RequerimientoService.UPDATE_FIELDS,
        )
        if not data:
            raise RequerimientoServiceError(
                "Debe proporcionar al menos un campo para actualizar",
                "MISSING_FIELDS",
                400,
            )

        fecha = requerimiento.fecha
        id_turno = requerimiento.id_turno
        id_cargo = requerimiento.id_cargo
        id_area = requerimiento.id_area
        cantidad = requerimiento.cantidad_requerida

        if "fecha" in data:
            fecha = RequerimientoService._validate_date(data["fecha"])
        if "id_turno" in data:
            id_turno = RequerimientoService._validate_id(
                data["id_turno"],
                "id_turno",
                "INVALID_SHIFT_ID",
            )
        if "id_cargo" in data:
            id_cargo = RequerimientoService._validate_id(
                data["id_cargo"],
                "id_cargo",
                "INVALID_POSITION_ID",
            )
        if "id_area" in data:
            id_area = RequerimientoService._validate_optional_area(
                data["id_area"]
            )
        if "cantidad_requerida" in data or "cantidad_minima" in data:
            cantidad = RequerimientoService._validate_quantity(
                data.get("cantidad_requerida", data.get("cantidad_minima"))
            )

        RequerimientoService._get_active_shift(id_turno)
        RequerimientoService._get_active_position(id_cargo)
        if id_area is not None:
            RequerimientoService._get_active_area(id_area)
        if requerimiento.activo:
            RequerimientoService._ensure_unique_active(
                fecha,
                id_turno,
                id_cargo,
                id_area,
                exclude_id=id_requerimiento,
            )

        requerimiento.fecha = fecha
        requerimiento.id_turno = id_turno
        requerimiento.id_cargo = id_cargo
        requerimiento.id_area = id_area
        requerimiento.cantidad_requerida = cantidad
        requerimiento.actualizado_por = actor_id
        requerimiento.fecha_actualizacion = utc_now()
        RequerimientoService._commit()
        return requerimiento

    @staticmethod
    def desactivar_requerimiento(id_requerimiento, actor_id=None):
        requerimiento = RequerimientoService.obtener_requerimiento_por_id(
            id_requerimiento
        )
        requerimiento.activo = False
        requerimiento.actualizado_por = actor_id
        requerimiento.fecha_actualizacion = utc_now()
        RequerimientoService._commit()
        return requerimiento

    @staticmethod
    def activar_requerimiento(id_requerimiento, actor_id=None):
        requerimiento = RequerimientoService.obtener_requerimiento_por_id(
            id_requerimiento
        )
        RequerimientoService._get_active_shift(requerimiento.id_turno)
        RequerimientoService._get_active_position(requerimiento.id_cargo)
        if requerimiento.id_area is not None:
            RequerimientoService._get_active_area(requerimiento.id_area)
        RequerimientoService._ensure_unique_active(
            requerimiento.fecha,
            requerimiento.id_turno,
            requerimiento.id_cargo,
            requerimiento.id_area,
            exclude_id=id_requerimiento,
        )
        requerimiento.activo = True
        requerimiento.actualizado_por = actor_id
        requerimiento.fecha_actualizacion = utc_now()
        RequerimientoService._commit()
        return requerimiento

    @staticmethod
    def _validate_fields(data, allowed_fields):
        if not isinstance(data, dict):
            raise RequerimientoServiceError(
                "Los datos deben ser un objeto",
                "BAD_REQUEST",
                400,
            )
        unknown_fields = set(data) - allowed_fields
        if unknown_fields:
            raise RequerimientoServiceError(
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
            raise RequerimientoServiceError(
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
            raise RequerimientoServiceError(
                "La fecha debe usar el formato YYYY-MM-DD",
                "INVALID_DATE",
                400,
            )
        try:
            return datetime.strptime(value, "%Y-%m-%d").date()
        except ValueError as exc:
            raise RequerimientoServiceError(
                "La fecha debe usar el formato YYYY-MM-DD",
                "INVALID_DATE",
                400,
            ) from exc

    @staticmethod
    def _validate_quantity(value):
        if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
            raise RequerimientoServiceError(
                "La cantidad requerida debe ser un entero mayor a cero",
                "INVALID_REQUIRED_QUANTITY",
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
        raise RequerimientoServiceError(
            "El parámetro activo debe ser true, false o all",
            "INVALID_ACTIVE_FILTER",
            400,
        )

    @staticmethod
    def _rango_resumen(filtros, id_area=None, id_turno=None):
        if filtros.get("fecha_inicio") or filtros.get("fecha_fin"):
            if not filtros.get("fecha_inicio") or not filtros.get("fecha_fin"):
                raise RequerimientoServiceError(
                    "fecha_inicio y fecha_fin deben enviarse juntas",
                    "INVALID_DATE_RANGE",
                    400,
                )
            fecha_inicio = RequerimientoService._validate_date(
                filtros["fecha_inicio"]
            )
            fecha_fin = RequerimientoService._validate_date(filtros["fecha_fin"])
            if fecha_fin < fecha_inicio:
                raise RequerimientoServiceError(
                    "La fecha_fin no puede ser menor que la fecha_inicio",
                    "INVALID_DATE_RANGE",
                    400,
                )
            return fecha_inicio, fecha_fin

        hoy = date.today()
        inicio_semana = hoy - timedelta(days=hoy.weekday())
        fin_semana = inicio_semana + timedelta(days=6)
        query = RequerimientoTurno.query.filter(
            RequerimientoTurno.activo.is_(True),
            RequerimientoTurno.fecha >= inicio_semana,
            RequerimientoTurno.fecha <= fin_semana,
        )
        if id_area is not None:
            query = query.filter(RequerimientoTurno.id_area == id_area)
        if id_turno is not None:
            query = query.filter(RequerimientoTurno.id_turno == id_turno)
        if query.first() is not None:
            return inicio_semana, fin_semana

        fallback = RequerimientoTurno.query.filter(
            RequerimientoTurno.activo.is_(True)
        )
        if id_area is not None:
            fallback = fallback.filter(RequerimientoTurno.id_area == id_area)
        if id_turno is not None:
            fallback = fallback.filter(RequerimientoTurno.id_turno == id_turno)
        primer_requerimiento = fallback.order_by(
            RequerimientoTurno.fecha.asc()
        ).first()
        if primer_requerimiento is None:
            return inicio_semana, fin_semana
        inicio = primer_requerimiento.fecha - timedelta(
            days=primer_requerimiento.fecha.weekday()
        )
        return inicio, inicio + timedelta(days=6)

    @staticmethod
    def _get_active_shift(id_turno):
        turno = db.session.get(Turno, id_turno)
        if turno is None:
            raise RequerimientoServiceError(
                "El turno no existe",
                "TURNO_NOT_FOUND",
                404,
            )
        if not turno.activo:
            raise RequerimientoServiceError(
                "El turno está inactivo",
                "TURNO_INACTIVE",
                400,
            )
        return turno

    @staticmethod
    def _format_time(value):
        return value.strftime("%H:%M") if value else ""

    @staticmethod
    def _get_active_position(id_cargo):
        cargo = db.session.get(Cargo, id_cargo)
        if cargo is None:
            raise RequerimientoServiceError(
                "El cargo no existe",
                "CARGO_NOT_FOUND",
                404,
            )
        if not cargo.activo:
            raise RequerimientoServiceError(
                "El cargo está inactivo",
                "CARGO_INACTIVE",
                400,
            )
        return cargo

    @staticmethod
    def _validate_optional_area(value):
        if value is None:
            return None
        return RequerimientoService._validate_id(
            value,
            "id_area",
            "INVALID_AREA_ID",
        )

    @staticmethod
    def _get_active_area(id_area):
        area = db.session.get(Area, id_area)
        if area is None:
            raise RequerimientoServiceError(
                "El área no existe",
                "AREA_NOT_FOUND",
                404,
            )
        if not area.activo:
            raise RequerimientoServiceError(
                "El área está inactiva",
                "AREA_INACTIVE",
                400,
            )
        return area

    @staticmethod
    def _ensure_unique_active(fecha, id_turno, id_cargo, id_area, exclude_id=None):
        query = RequerimientoTurno.query.filter_by(
            fecha=fecha,
            id_turno=id_turno,
            id_cargo=id_cargo,
            activo=True,
        )
        if id_area is None:
            query = query.filter(RequerimientoTurno.id_area.is_(None))
        else:
            query = query.filter(RequerimientoTurno.id_area == id_area)
        if exclude_id is not None:
            query = query.filter(
                RequerimientoTurno.id_requerimiento != exclude_id
            )
        if query.first() is not None:
            raise RequerimientoServiceError(
                "Ya existe un requerimiento activo para esta área, cargo y turno.",
                "REQUERIMIENTO_ALREADY_EXISTS",
                409,
            )

    @staticmethod
    def _commit():
        try:
            db.session.commit()
        except IntegrityError as exc:
            db.session.rollback()
            raise RequerimientoServiceError(
                "Ya existe un requerimiento activo para esta área, cargo y turno.",
                "REQUERIMIENTO_ALREADY_EXISTS",
                409,
            ) from exc
        except SQLAlchemyError as exc:
            db.session.rollback()
            raise RequerimientoServiceError(
                "No fue posible guardar el requerimiento",
                "DATABASE_ERROR",
                500,
            ) from exc
