import json
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from database.connection import db
from models.area import Area
from models.cargo import Cargo, utc_now
from models.empleado import Empleado
from models.horario import Horario
from models.horario_detalle import HorarioDetalle
from models.turno import Turno


class HorarioServiceError(Exception):
    def __init__(self, message, error_code, status_code):
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.status_code = status_code


class HorarioService:
    ESTADOS_VALIDOS = {"BORRADOR", "GENERADO", "APROBADO", "CANCELADO"}
    CREATE_FIELDS = {
        "nombre",
        "fecha_inicio",
        "fecha_fin",
        "estado",
        "fitness_score",
        "penalizaciones",
    }
    UPDATE_FIELDS = CREATE_FIELDS
    REQUIRED_FIELDS = {"nombre", "fecha_inicio", "fecha_fin", "estado"}
    FILTER_FIELDS = {"estado", "fecha_inicio", "fecha_fin", "activo"}
    DETAIL_FIELDS = {"fecha", "id_turno", "id_empleado", "id_cargo", "id_area"}
    DETAIL_REQUIRED_FIELDS = DETAIL_FIELDS - {"id_area"}
    DETAIL_FILTER_FIELDS = DETAIL_FIELDS

    @staticmethod
    def listar_horarios(filtros=None):
        filtros = filtros or {}
        HorarioService._validate_fields(filtros, HorarioService.FILTER_FIELDS)
        query = Horario.query

        if "estado" in filtros:
            estado = HorarioService._validate_status(filtros["estado"])
            query = query.filter(Horario.estado == estado)
        if "fecha_inicio" in filtros:
            fecha_inicio = HorarioService._validate_date(
                filtros["fecha_inicio"], "fecha_inicio"
            )
            query = query.filter(Horario.fecha_inicio == fecha_inicio)
        if "fecha_fin" in filtros:
            fecha_fin = HorarioService._validate_date(
                filtros["fecha_fin"], "fecha_fin"
            )
            query = query.filter(Horario.fecha_fin == fecha_fin)

        activo = HorarioService._validate_active_filter(
            filtros.get("activo", "true")
        )
        if activo is not None:
            query = query.filter(Horario.activo.is_(activo))

        return query.order_by(
            Horario.fecha_creacion.desc(),
            Horario.id_horario.desc(),
        ).all()

    @staticmethod
    def obtener_horario_por_id(id_horario):
        horario = db.session.get(Horario, id_horario)
        if horario is None:
            raise HorarioServiceError(
                "El horario no existe", "HORARIO_NOT_FOUND", 404
            )
        return horario

    @staticmethod
    def obtener_horario_completo(id_horario):
        horario = HorarioService.obtener_horario_por_id(id_horario)
        detalles = HorarioService.listar_detalles_horario(id_horario)
        data = horario.to_dict()
        data["detalles"] = [
            HorarioService._detalle_completo_to_dict(detalle)
            for detalle in detalles
        ]
        data["asignaciones"] = [
            HorarioService._detalle_to_asignacion(detalle)
            for detalle in detalles
        ]
        data["total_detalles"] = len(detalles)
        return data

    @staticmethod
    def horario_list_item_to_dict(horario):
        data = horario.to_dict()
        total_detalles = HorarioDetalle.query.filter_by(
            id_horario=horario.id_horario
        ).count()
        data["total_detalles"] = total_detalles
        data["cantidad_asignaciones"] = total_detalles
        return data

    @staticmethod
    def crear_horario(data, actor_id=None):
        HorarioService._validate_fields(data, HorarioService.CREATE_FIELDS)
        missing = HorarioService.REQUIRED_FIELDS - set(data)
        if missing:
            raise HorarioServiceError(
                "Campos obligatorios faltantes: " + ", ".join(sorted(missing)),
                "MISSING_FIELDS",
                400,
            )

        nombre = HorarioService._validate_name(data["nombre"])
        fecha_inicio = HorarioService._validate_date(
            data["fecha_inicio"], "fecha_inicio"
        )
        fecha_fin = HorarioService._validate_date(data["fecha_fin"], "fecha_fin")
        HorarioService._validate_date_range(fecha_inicio, fecha_fin)
        estado = HorarioService._validate_status(data["estado"])
        fitness_score = HorarioService._validate_fitness(
            data.get("fitness_score")
        )
        penalizaciones = HorarioService._serialize_penalties(
            data.get("penalizaciones")
        )

        now = utc_now()
        horario = Horario(
            nombre=nombre,
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
            estado=estado,
            fitness_score=fitness_score,
            penalizaciones=penalizaciones,
            activo=True,
            creado_por=actor_id,
            actualizado_por=actor_id,
            fecha_creacion=now,
            fecha_actualizacion=now,
        )
        db.session.add(horario)
        HorarioService._commit("No fue posible guardar el horario")
        return horario

    @staticmethod
    def actualizar_horario(id_horario, data, actor_id=None):
        horario = HorarioService.obtener_horario_por_id(id_horario)
        HorarioService._validate_fields(data, HorarioService.UPDATE_FIELDS)
        if not data:
            raise HorarioServiceError(
                "Debe proporcionar al menos un campo para actualizar",
                "MISSING_FIELDS",
                400,
            )

        nombre = (
            HorarioService._validate_name(data["nombre"])
            if "nombre" in data
            else horario.nombre
        )
        fecha_inicio = (
            HorarioService._validate_date(data["fecha_inicio"], "fecha_inicio")
            if "fecha_inicio" in data
            else horario.fecha_inicio
        )
        fecha_fin = (
            HorarioService._validate_date(data["fecha_fin"], "fecha_fin")
            if "fecha_fin" in data
            else horario.fecha_fin
        )
        HorarioService._validate_date_range(fecha_inicio, fecha_fin)
        HorarioService._ensure_details_in_range(
            id_horario, fecha_inicio, fecha_fin
        )

        horario.nombre = nombre
        horario.fecha_inicio = fecha_inicio
        horario.fecha_fin = fecha_fin
        if "estado" in data:
            horario.estado = HorarioService._validate_status(data["estado"])
        if "fitness_score" in data:
            horario.fitness_score = HorarioService._validate_fitness(
                data["fitness_score"]
            )
        if "penalizaciones" in data:
            horario.penalizaciones = HorarioService._serialize_penalties(
                data["penalizaciones"]
            )
        horario.actualizado_por = actor_id
        horario.fecha_actualizacion = utc_now()
        HorarioService._commit("No fue posible actualizar el horario")
        return horario

    @staticmethod
    def desactivar_horario(id_horario, actor_id=None):
        horario = HorarioService.obtener_horario_por_id(id_horario)
        horario.activo = False
        horario.actualizado_por = actor_id
        horario.fecha_actualizacion = utc_now()
        HorarioService._commit("No fue posible desactivar el horario")
        return horario

    @staticmethod
    def listar_detalles_horario(id_horario, filtros=None):
        HorarioService.obtener_horario_por_id(id_horario)
        filtros = filtros or {}
        HorarioService._validate_fields(
            filtros, HorarioService.DETAIL_FILTER_FIELDS
        )
        query = HorarioDetalle.query.filter_by(id_horario=id_horario)

        if "fecha" in filtros:
            fecha = HorarioService._validate_date(filtros["fecha"], "fecha")
            query = query.filter(HorarioDetalle.fecha == fecha)
        for field, error_code in (
            ("id_turno", "INVALID_SHIFT_FILTER"),
            ("id_empleado", "INVALID_EMPLOYEE_FILTER"),
            ("id_cargo", "INVALID_POSITION_FILTER"),
            ("id_area", "INVALID_AREA_FILTER"),
        ):
            if field in filtros:
                value = HorarioService._validate_id(
                    filtros[field], field, error_code
                )
                query = query.filter(getattr(HorarioDetalle, field) == value)

        return query.order_by(
            HorarioDetalle.fecha.asc(), HorarioDetalle.id_detalle.asc()
        ).all()

    @staticmethod
    def agregar_detalle_horario(id_horario, data, actor_id=None):
        HorarioService._validate_fields(data, HorarioService.DETAIL_FIELDS)
        missing = HorarioService.DETAIL_REQUIRED_FIELDS - set(data)
        if missing:
            raise HorarioServiceError(
                "Campos obligatorios faltantes: " + ", ".join(sorted(missing)),
                "MISSING_FIELDS",
                400,
            )

        horario = HorarioService.obtener_horario_por_id(id_horario)
        if not horario.activo:
            raise HorarioServiceError(
                "El horario está inactivo", "HORARIO_INACTIVE", 400
            )
        fecha = HorarioService._validate_date(data["fecha"], "fecha")
        if fecha < horario.fecha_inicio or fecha > horario.fecha_fin:
            raise HorarioServiceError(
                "La fecha del detalle está fuera del rango del horario",
                "DETAIL_DATE_OUT_OF_RANGE",
                400,
            )

        id_turno = HorarioService._validate_id(
            data["id_turno"], "id_turno", "INVALID_SHIFT_ID"
        )
        id_empleado = HorarioService._validate_id(
            data["id_empleado"], "id_empleado", "INVALID_EMPLOYEE_ID"
        )
        id_cargo = HorarioService._validate_id(
            data["id_cargo"], "id_cargo", "INVALID_POSITION_ID"
        )
        id_area = HorarioService._validate_optional_area(data.get("id_area"))
        HorarioService._get_active_shift(id_turno)
        empleado = HorarioService._get_active_employee(id_empleado)
        HorarioService._get_active_position(id_cargo)
        if id_area is not None:
            HorarioService._get_active_area(id_area)
        elif empleado.id_area is not None:
            id_area = empleado.id_area
        if empleado.id_cargo != id_cargo:
            raise HorarioServiceError(
                "El empleado no pertenece al cargo indicado",
                "EMPLOYEE_POSITION_MISMATCH",
                400,
            )
        if empleado.id_area is not None and id_area != empleado.id_area:
            raise HorarioServiceError(
                "El empleado no pertenece al área indicada",
                "EMPLOYEE_AREA_MISMATCH",
                400,
            )
        HorarioService._ensure_unique_detail(
            id_horario, fecha, id_turno, id_empleado
        )

        now = utc_now()
        detalle = HorarioDetalle(
            id_horario=id_horario,
            fecha=fecha,
            id_turno=id_turno,
            id_empleado=id_empleado,
            id_cargo=id_cargo,
            id_area=id_area,
            creado_por=actor_id,
            actualizado_por=actor_id,
            fecha_creacion=now,
            fecha_actualizacion=now,
        )
        db.session.add(detalle)
        HorarioService._commit(
            "No fue posible guardar el detalle",
            duplicate_message=(
                "El empleado ya está asignado a ese turno y fecha en el horario"
            ),
        )
        return detalle

    @staticmethod
    def eliminar_detalle_horario(id_horario, id_detalle):
        HorarioService.obtener_horario_por_id(id_horario)
        detalle = db.session.get(HorarioDetalle, id_detalle)
        if detalle is None or detalle.id_horario != id_horario:
            raise HorarioServiceError(
                "El detalle de horario no existe", "HORARIO_DETALLE_NOT_FOUND", 404
            )
        db.session.delete(detalle)
        HorarioService._commit("No fue posible eliminar el detalle")
        return detalle

    @staticmethod
    def _detalle_completo_to_dict(detalle):
        data = detalle.to_dict()
        empleado = detalle.empleado
        turno = detalle.turno
        cargo = detalle.cargo
        area = detalle.area
        data.update(
            {
                "empleado": (
                    {
                        "id_empleado": empleado.id_empleado,
                        "nombres": empleado.nombres,
                        "apellidos": empleado.apellidos,
                        "nombre_completo": f"{empleado.nombres} {empleado.apellidos}",
                    }
                    if empleado
                    else None
                ),
                "turno": turno.to_dict() if turno else None,
                "cargo": cargo.to_dict() if cargo else None,
                "area": area.to_dict() if area else None,
            }
        )
        return data

    @staticmethod
    def _detalle_to_asignacion(detalle):
        empleado = detalle.empleado
        turno = detalle.turno
        return {
            "id_detalle": detalle.id_detalle,
            "id_empleado": detalle.id_empleado,
            "empleado": (
                f"{empleado.nombres} {empleado.apellidos}"
                if empleado
                else "Empleado no disponible"
            ),
            "id_turno": detalle.id_turno,
            "turno": turno.nombre if turno else "",
            "id_cargo": detalle.id_cargo,
            "cargo": detalle.cargo.nombre if detalle.cargo else "",
            "id_area": detalle.id_area,
            "area": detalle.area.nombre if detalle.area else "",
            "fecha": detalle.fecha.isoformat() if detalle.fecha else None,
            "conflicto": False,
        }

    @staticmethod
    def _validate_fields(data, allowed_fields):
        if not isinstance(data, dict):
            raise HorarioServiceError(
                "Los datos deben ser un objeto", "BAD_REQUEST", 400
            )
        unknown = set(data) - allowed_fields
        if unknown:
            raise HorarioServiceError(
                "Campos no permitidos: " + ", ".join(sorted(unknown)),
                "INVALID_FIELDS",
                400,
            )

    @staticmethod
    def _validate_name(value):
        if not isinstance(value, str) or not value.strip():
            raise HorarioServiceError(
                "El nombre es obligatorio", "INVALID_NAME", 400
            )
        nombre = value.strip()
        if len(nombre) > 150:
            raise HorarioServiceError(
                "El nombre no puede superar 150 caracteres", "INVALID_NAME", 400
            )
        return nombre

    @staticmethod
    def _validate_date(value, field_name):
        if isinstance(value, date) and not isinstance(value, datetime):
            return value
        if isinstance(value, str):
            try:
                return datetime.strptime(value, "%Y-%m-%d").date()
            except ValueError:
                pass
        raise HorarioServiceError(
            f"El campo {field_name} debe usar el formato YYYY-MM-DD",
            "INVALID_DATE",
            400,
        )

    @staticmethod
    def _validate_date_range(fecha_inicio, fecha_fin):
        if fecha_fin < fecha_inicio:
            raise HorarioServiceError(
                "La fecha_fin no puede ser menor que la fecha_inicio",
                "INVALID_DATE_RANGE",
                400,
            )

    @staticmethod
    def _validate_status(value):
        estado = value.strip().upper() if isinstance(value, str) else None
        if estado not in HorarioService.ESTADOS_VALIDOS:
            raise HorarioServiceError(
                "El estado debe ser BORRADOR, GENERADO, APROBADO o CANCELADO",
                "INVALID_STATUS",
                400,
            )
        return estado

    @staticmethod
    def _validate_fitness(value):
        if value is None:
            return None
        if isinstance(value, bool):
            raise HorarioServiceError(
                "El fitness_score debe ser numérico", "INVALID_FITNESS_SCORE", 400
            )
        try:
            score = Decimal(str(value))
        except (InvalidOperation, ValueError):
            raise HorarioServiceError(
                "El fitness_score debe ser numérico", "INVALID_FITNESS_SCORE", 400
            )
        if not score.is_finite():
            raise HorarioServiceError(
                "El fitness_score debe ser numérico", "INVALID_FITNESS_SCORE", 400
            )
        return score

    @staticmethod
    def _serialize_penalties(value):
        if value is None:
            return None
        if isinstance(value, str):
            return value
        if isinstance(value, (dict, list)):
            return json.dumps(value, ensure_ascii=False, sort_keys=True)
        raise HorarioServiceError(
            "Las penalizaciones deben ser texto, objeto JSON o lista JSON",
            "INVALID_PENALTIES",
            400,
        )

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
        raise HorarioServiceError(
            "El parámetro activo debe ser true, false o all",
            "INVALID_ACTIVE_FILTER",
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
            raise HorarioServiceError(
                f"El campo {field_name} debe ser un entero positivo",
                error_code,
                400,
            )
        return valid_id

    @staticmethod
    def _get_active_shift(id_turno):
        turno = db.session.get(Turno, id_turno)
        if turno is None:
            raise HorarioServiceError("El turno no existe", "TURNO_NOT_FOUND", 404)
        if not turno.activo:
            raise HorarioServiceError("El turno está inactivo", "TURNO_INACTIVE", 400)
        return turno

    @staticmethod
    def _get_active_employee(id_empleado):
        empleado = db.session.get(Empleado, id_empleado)
        if empleado is None:
            raise HorarioServiceError(
                "El empleado no existe", "EMPLEADO_NOT_FOUND", 404
            )
        if not empleado.activo:
            raise HorarioServiceError(
                "El empleado está inactivo", "EMPLEADO_INACTIVE", 400
            )
        return empleado

    @staticmethod
    def _get_active_position(id_cargo):
        cargo = db.session.get(Cargo, id_cargo)
        if cargo is None:
            raise HorarioServiceError("El cargo no existe", "CARGO_NOT_FOUND", 404)
        if not cargo.activo:
            raise HorarioServiceError("El cargo está inactivo", "CARGO_INACTIVE", 400)
        return cargo

    @staticmethod
    def _validate_optional_area(value):
        if value is None:
            return None
        return HorarioService._validate_id(
            value,
            "id_area",
            "INVALID_AREA_ID",
        )

    @staticmethod
    def _get_active_area(id_area):
        area = db.session.get(Area, id_area)
        if area is None:
            raise HorarioServiceError("El área no existe", "AREA_NOT_FOUND", 404)
        if not area.activo:
            raise HorarioServiceError("El área está inactiva", "AREA_INACTIVE", 400)
        return area

    @staticmethod
    def _ensure_unique_detail(id_horario, fecha, id_turno, id_empleado):
        duplicate = HorarioDetalle.query.filter_by(
            id_horario=id_horario,
            fecha=fecha,
            id_turno=id_turno,
            id_empleado=id_empleado,
        ).first()
        if duplicate is not None:
            raise HorarioServiceError(
                "El empleado ya está asignado a ese turno y fecha en el horario",
                "HORARIO_DETALLE_ALREADY_EXISTS",
                409,
            )

    @staticmethod
    def _ensure_details_in_range(id_horario, fecha_inicio, fecha_fin):
        outside = HorarioDetalle.query.filter(
            HorarioDetalle.id_horario == id_horario,
            or_(
                HorarioDetalle.fecha < fecha_inicio,
                HorarioDetalle.fecha > fecha_fin,
            ),
        ).first()
        if outside is not None:
            raise HorarioServiceError(
                "El nuevo rango dejaría detalles existentes fuera del horario",
                "DETAIL_DATE_OUT_OF_RANGE",
                400,
            )

    @staticmethod
    def _commit(message, duplicate_message=None):
        try:
            db.session.commit()
        except IntegrityError as exc:
            db.session.rollback()
            if duplicate_message:
                raise HorarioServiceError(
                    duplicate_message,
                    "HORARIO_DETALLE_ALREADY_EXISTS",
                    409,
                ) from exc
            raise HorarioServiceError(message, "DATABASE_ERROR", 500) from exc
        except SQLAlchemyError as exc:
            db.session.rollback()
            raise HorarioServiceError(message, "DATABASE_ERROR", 500) from exc
