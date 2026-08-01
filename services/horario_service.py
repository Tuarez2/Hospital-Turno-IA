"""Servicios de horarios y asignaciones.

Este módulo pertenece a la capa de servicios. Coordina el ciclo de vida de
horarios, sus detalles, validaciones de elegibilidad y resolución manual de
conflictos detectados por la IA o el tablero.
"""

import json
from datetime import date, datetime
from datetime import timedelta
from decimal import Decimal, InvalidOperation

from sqlalchemy import func, or_
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from database.connection import db
from models.area import Area
from models.cargo import Cargo, utc_now
from models.disponibilidad import Disponibilidad
from models.empleado import Empleado
from models.horario import Horario
from models.horario_detalle import HorarioDetalle
from models.requerimiento_turno import RequerimientoTurno
from models.solicitud_permiso import SolicitudPermiso
from models.turno import Turno
from services.ia.reglas_generacion import rules_from_stored_payload
from services.ia.restricciones import normalizar_fecha


class RequerimientoRuntime:
    """Adaptador temporal para tratar plantillas globales como requerimientos fechados."""

    def __init__(self, base, fecha):
        """Materializa una plantilla global para una fecha concreta."""

        self.id_requerimiento = base.id_requerimiento
        self.fecha = fecha
        self.id_turno = base.id_turno
        self.id_cargo = base.id_cargo
        self.id_area = base.id_area
        self.cantidad_requerida = base.cantidad_requerida
        self.activo = base.activo
        self.tipo_requerimiento = base.tipo_requerimiento
        self.dia_semana = base.dia_semana
        self.turno = base.turno
        self.cargo = base.cargo
        self.area = base.area

    @classmethod
    def from_values(
        cls,
        *,
        fecha,
        id_turno,
        id_cargo,
        id_area,
        cantidad_requerida=1,
        id_requerimiento=None,
        activo=True,
        tipo_requerimiento="FECHA",
        dia_semana=None,
        turno=None,
        cargo=None,
        area=None,
    ):
        """Crea un requerimiento temporal desde valores ya validados."""

        runtime = cls.__new__(cls)
        runtime.id_requerimiento = id_requerimiento
        runtime.fecha = fecha
        runtime.id_turno = id_turno
        runtime.id_cargo = id_cargo
        runtime.id_area = id_area
        runtime.cantidad_requerida = cantidad_requerida
        runtime.activo = activo
        runtime.tipo_requerimiento = tipo_requerimiento
        runtime.dia_semana = dia_semana
        runtime.turno = turno
        runtime.cargo = cargo
        runtime.area = area
        return runtime

    def to_dict(self):
        """Serializa el requerimiento materializado sin persistirlo."""

        return {
            "id_requerimiento": self.id_requerimiento,
            "fecha": self.fecha.isoformat() if self.fecha else None,
            "id_turno": self.id_turno,
            "id_cargo": self.id_cargo,
            "id_area": self.id_area,
            "area_nombre": self.area.nombre if self.area else None,
            "cantidad_requerida": self.cantidad_requerida,
            "tipo_requerimiento": self.tipo_requerimiento,
            "dia_semana": self.dia_semana,
            "activo": self.activo,
        }


class HorarioServiceError(Exception):
    """Error controlado del servicio de horarios con datos opcionales."""

    def __init__(self, message, error_code, status_code, data=None):
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.status_code = status_code
        self.data = data


class HorarioService:
    """Casos de uso para horarios, detalles y resolución de cobertura."""

    ESTADOS_VALIDOS = {"BORRADOR", "GENERADO", "APROBADO", "CANCELADO"}
    ESTADOS_BLOQUEANTES = {"BORRADOR", "GENERADO", "APROBADO", "PUBLICADO"}
    ESTADOS_NO_REACTIVABLES = {"APROBADO", "CANCELADO", "PUBLICADO"}
    CREATE_FIELDS = {
        "nombre",
        "fecha_inicio",
        "fecha_fin",
        "estado",
        "id_area",
        "fitness_score",
        "penalizaciones",
    }
    UPDATE_FIELDS = CREATE_FIELDS
    REQUIRED_FIELDS = {"nombre", "fecha_inicio", "fecha_fin", "estado"}
    FILTER_FIELDS = {"estado", "fecha_inicio", "fecha_fin", "activo", "id_area"}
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
        if "id_area" in filtros:
            id_area = HorarioService._validate_id(
                filtros["id_area"], "id_area", "INVALID_AREA_FILTER"
            )
            query = query.filter(Horario.id_area == id_area)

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
    def consultar_horario_existente(filtros):
        """Busca horarios bloqueantes superpuestos por área y rango."""

        HorarioService._validate_fields(
            filtros,
            {"id_area", "fecha_inicio", "fecha_fin"},
        )
        missing = {"id_area", "fecha_inicio", "fecha_fin"} - set(filtros)
        if missing:
            raise HorarioServiceError(
                "Parámetros obligatorios faltantes: " + ", ".join(sorted(missing)),
                "MISSING_FIELDS",
                400,
            )
        id_area = HorarioService._validate_id(
            filtros["id_area"], "id_area", "INVALID_AREA_FILTER"
        )
        fecha_inicio = HorarioService._validate_date(
            filtros["fecha_inicio"], "fecha_inicio"
        )
        fecha_fin = HorarioService._validate_date(
            filtros["fecha_fin"], "fecha_fin"
        )
        HorarioService._validate_date_range(fecha_inicio, fecha_fin)
        horario = HorarioService.horario_bloqueante(
            id_area,
            fecha_inicio,
            fecha_fin,
        )
        return {
            "existe": horario is not None,
            "horario": (
                HorarioService.horario_existente_to_dict(horario)
                if horario
                else None
            ),
        }

    @staticmethod
    def horario_bloqueante(id_area, fecha_inicio, fecha_fin):
        """Retorna un horario activo y bloqueante que se solapa con el rango."""

        return HorarioService.buscar_horario_superpuesto(
            id_area,
            fecha_inicio,
            fecha_fin,
        )

    @staticmethod
    def buscar_horario_superpuesto(
        id_area,
        fecha_inicio,
        fecha_fin,
        id_horario_excluir=None,
    ):
        """Busca un horario bloqueante activo que se solape con el rango solicitado."""

        if id_area is None:
            return None
        query = Horario.query.filter(
            Horario.id_area == id_area,
            Horario.activo.is_(True),
            Horario.estado.in_(tuple(HorarioService.ESTADOS_BLOQUEANTES)),
            Horario.fecha_inicio <= fecha_fin,
            Horario.fecha_fin >= fecha_inicio,
        )
        if id_horario_excluir is not None:
            query = query.filter(Horario.id_horario != id_horario_excluir)
        return query.order_by(Horario.fecha_inicio.asc(), Horario.id_horario.asc()).first()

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
        data["dias"] = HorarioService._detalles_to_dias(detalles)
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
    def horario_existente_to_dict(horario):
        data = horario.to_dict()
        total_detalles = HorarioDetalle.query.filter_by(
            id_horario=horario.id_horario
        ).count()
        data.update(
            {
                "area": horario.area.nombre if horario.area else None,
                "total_asignaciones": total_detalles,
                "cantidad_asignaciones": total_detalles,
                "cobertura_porcentaje": HorarioService._cobertura_desde_horario(
                    horario
                ),
            }
        )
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
        id_area = HorarioService._validate_optional_area(data.get("id_area"))
        if id_area is not None:
            HorarioService._get_active_area(id_area)
            HorarioService._ensure_no_schedule_overlap(
                id_area,
                fecha_inicio,
                fecha_fin,
                estado,
            )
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
            id_area=id_area,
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
        if "id_area" in data:
            id_area = HorarioService._validate_optional_area(data["id_area"])
            if id_area is not None:
                HorarioService._get_active_area(id_area)
            horario.id_area = id_area
        if horario.id_area is not None:
            HorarioService._ensure_no_schedule_overlap(
                horario.id_area,
                fecha_inicio,
                fecha_fin,
                horario.estado,
                exclude_id=horario.id_horario,
            )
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
    def cancelar_horario(id_horario, actor_id=None):
        return HorarioService.transicionar_horario(
            id_horario,
            "cancelar",
            actor_id,
        )

    @staticmethod
    def guardar_borrador(id_horario, actor_id=None):
        return HorarioService.transicionar_horario(
            id_horario,
            "guardar_borrador",
            actor_id,
        )

    @staticmethod
    def descartar_horario(id_horario, actor_id=None):
        return HorarioService.transicionar_horario(
            id_horario,
            "descartar",
            actor_id,
        )

    @staticmethod
    def transicionar_horario(id_horario, accion, actor_id=None):
        horario = HorarioService.obtener_horario_por_id(id_horario)
        if accion == "guardar_borrador":
            return HorarioService._transicion_guardar_borrador(horario, actor_id)
        if accion == "descartar":
            return HorarioService._transicion_descartar(horario, actor_id)
        if accion == "cancelar":
            return HorarioService._transicion_cancelar(horario, actor_id)
        raise HorarioServiceError(
            "La transición solicitada no es válida",
            "INVALID_SCHEDULE_TRANSITION",
            400,
        )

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
        """Agrega una asignación manual validando rango, empleado, cargo y área."""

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
        empleado = HorarioService._get_active_employee(id_empleado)
        HorarioService._ensure_unique_detail(
            id_horario, fecha, id_turno, id_empleado
        )
        id_area = HorarioService._validar_elegibilidad_asignacion(
            horario,
            fecha,
            id_turno,
            empleado,
            id_cargo,
            id_area,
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
    def listar_candidatos_conflicto(id_horario, filtros=None):
        """Clasifica empleados elegibles y bloqueados para cubrir un requerimiento."""

        horario = HorarioService.obtener_horario_por_id(id_horario)
        requerimiento = HorarioService._requerimiento_desde_filtros(
            filtros or {}, horario
        )
        empleados = Empleado.query.order_by(Empleado.id_empleado.asc()).all()
        elegibles = []
        bloqueados = []
        for empleado in empleados:
            razones = HorarioService._razones_bloqueo(
                horario,
                requerimiento,
                empleado,
            )
            item = {
                "id_empleado": empleado.id_empleado,
                "nombre": f"{empleado.nombres} {empleado.apellidos}".strip(),
                "id_cargo": empleado.id_cargo,
                "cargo": empleado.cargo.nombre if empleado.cargo else None,
                "id_area": empleado.id_area,
                "area": empleado.area.nombre if empleado.area else None,
                "razones": razones,
            }
            if razones:
                bloqueados.append(item)
            else:
                elegibles.append(item)
        return {
            "requerimiento": HorarioService._requerimiento_completo_to_dict(
                requerimiento
            ),
            "empleados_elegibles": elegibles,
            "empleados_bloqueados": bloqueados,
            "cobertura": HorarioService._cobertura_requerimiento(
                horario.id_horario,
                requerimiento,
            ),
        }

    @staticmethod
    def resolver_conflicto(id_horario, data, actor_id=None):
        """Crea una asignación correctiva si el empleado supera todas las reglas."""

        HorarioService._validate_fields(
            data,
            {
                "id_requerimiento",
                "id_empleado",
                "fecha",
                "id_turno",
                "id_cargo",
                "id_area",
            },
        )
        missing = {"id_empleado"} - set(data)
        if missing:
            raise HorarioServiceError(
                "Campos obligatorios faltantes: " + ", ".join(sorted(missing)),
                "MISSING_FIELDS",
                400,
            )
        horario = HorarioService.obtener_horario_por_id(id_horario)
        requerimiento = HorarioService._requerimiento_desde_filtros(data, horario)
        if (
            requerimiento.fecha < horario.fecha_inicio
            or requerimiento.fecha > horario.fecha_fin
            or (horario.id_area is not None and requerimiento.id_area != horario.id_area)
        ):
            raise HorarioServiceError(
                "El requerimiento no pertenece al horario",
                "REQUIREMENT_OUT_OF_SCHEDULE",
                400,
            )
        empleado = HorarioService._get_active_employee(
            HorarioService._validate_id(
                data["id_empleado"], "id_empleado", "INVALID_EMPLOYEE_ID"
            )
        )
        id_area = HorarioService._validar_elegibilidad_asignacion(
            horario,
            requerimiento.fecha,
            requerimiento.id_turno,
            empleado,
            requerimiento.id_cargo,
            requerimiento.id_area,
            mismatch_as_error=False,
        )
        detalle = HorarioService.agregar_detalle_horario(
            id_horario,
            {
                "fecha": requerimiento.fecha.isoformat(),
                "id_turno": requerimiento.id_turno,
                "id_empleado": empleado.id_empleado,
                "id_cargo": requerimiento.id_cargo,
                "id_area": id_area,
            },
            actor_id,
        )
        return {
            "detalle": HorarioService._detalle_completo_to_dict(detalle),
            "horario": HorarioService.obtener_horario_completo(id_horario),
            "cobertura": HorarioService._cobertura_requerimiento(
                id_horario,
                requerimiento,
            ),
        }

    @staticmethod
    def _requerimiento_completo_to_dict(requerimiento):
        data = requerimiento.to_dict()
        data.update(
            {
                "turno": requerimiento.turno.nombre if requerimiento.turno else None,
                "cargo": requerimiento.cargo.nombre if requerimiento.cargo else None,
                "area": requerimiento.area.nombre if requerimiento.area else None,
            }
        )
        return data

    @staticmethod
    def _cobertura_requerimiento(id_horario, requerimiento):
        cubiertos = HorarioDetalle.query.filter_by(
            id_horario=id_horario,
            fecha=requerimiento.fecha,
            id_turno=requerimiento.id_turno,
            id_cargo=requerimiento.id_cargo,
            id_area=requerimiento.id_area,
        ).count()
        requeridos = int(requerimiento.cantidad_requerida or 0)
        return {
            "cupos_requeridos": requeridos,
            "cupos_cubiertos": cubiertos,
            "faltantes": max(0, requeridos - cubiertos),
        }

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
            "hora_inicio": (
                turno.hora_inicio.strftime("%H:%M") if turno and turno.hora_inicio else ""
            ),
            "hora_fin": (
                turno.hora_fin.strftime("%H:%M") if turno and turno.hora_fin else ""
            ),
            "id_cargo": detalle.id_cargo,
            "cargo": detalle.cargo.nombre if detalle.cargo else "",
            "id_area": detalle.id_area,
            "area": detalle.area.nombre if detalle.area else "",
            "fecha": detalle.fecha.isoformat() if detalle.fecha else None,
            "conflicto": False,
        }

    @staticmethod
    def _detalles_to_dias(detalles):
        """Agrupa asignaciones en una estructura por día, turno y cargo."""

        dias = []
        dias_index = {}
        for detalle in detalles:
            fecha = detalle.fecha.isoformat() if detalle.fecha else "Sin fecha"
            dia = dias_index.get(fecha)
            if dia is None:
                dia = {
                    "fecha": fecha,
                    "nombre_dia": HorarioService._nombre_dia(detalle.fecha),
                    "turnos": [],
                    "_turnos_index": {},
                }
                dias_index[fecha] = dia
                dias.append(dia)

            turno = detalle.turno
            turno_key = str(detalle.id_turno or "")
            turno_item = dia["_turnos_index"].get(turno_key)
            if turno_item is None:
                turno_item = {
                    "id_turno": detalle.id_turno,
                    "turno": turno.nombre if turno else "Sin turno",
                    "hora_inicio": (
                        turno.hora_inicio.strftime("%H:%M")
                        if turno and turno.hora_inicio
                        else ""
                    ),
                    "hora_fin": (
                        turno.hora_fin.strftime("%H:%M")
                        if turno and turno.hora_fin
                        else ""
                    ),
                    "total_asignados": 0,
                    "total_cargos": 0,
                    "conflictos": 0,
                    "cargos": [],
                    "_cargos_index": {},
                }
                dia["_turnos_index"][turno_key] = turno_item
                dia["turnos"].append(turno_item)

            cargo_nombre = detalle.cargo.nombre if detalle.cargo else "Sin cargo"
            cargo_item = turno_item["_cargos_index"].get(cargo_nombre)
            if cargo_item is None:
                cargo_item = {"cargo": cargo_nombre, "empleados": []}
                turno_item["_cargos_index"][cargo_nombre] = cargo_item
                turno_item["cargos"].append(cargo_item)

            empleado = detalle.empleado
            cargo_item["empleados"].append(
                f"{empleado.nombres} {empleado.apellidos}".strip()
                if empleado
                else "Empleado no disponible"
            )
            turno_item["total_asignados"] += 1

        for dia in dias:
            dia["turnos"].sort(
                key=lambda item: (
                    HorarioService._orden_turno(item["turno"]),
                    item["hora_inicio"] or "",
                    item["turno"] or "",
                )
            )
            for turno in dia["turnos"]:
                turno["cargos"].sort(key=lambda item: item["cargo"] or "")
                turno["total_cargos"] = len(turno["cargos"])
                turno.pop("_cargos_index", None)
            dia.pop("_turnos_index", None)

        return dias

    @staticmethod
    def _nombre_dia(fecha):
        if not fecha:
            return ""
        nombres = [
            "Lunes",
            "Martes",
            "Miércoles",
            "Jueves",
            "Viernes",
            "Sábado",
            "Domingo",
        ]
        return nombres[fecha.weekday()]

    @staticmethod
    def _orden_turno(nombre):
        texto = (nombre or "").lower()
        if "mañana" in texto or "manana" in texto:
            return 1
        if "tarde" in texto:
            return 2
        if "noche" in texto:
            return 3
        return 9

    @staticmethod
    def _requerimiento_desde_filtros(filtros, horario):
        """Reconstruye un requerimiento específico o materializa una plantilla global."""

        required = {"fecha", "id_turno", "id_area", "id_cargo"}
        id_req = filtros.get("id_requerimiento")
        if id_req:
            requerimiento = db.session.get(
                RequerimientoTurno,
                HorarioService._validate_id(
                    id_req, "id_requerimiento", "INVALID_REQUIREMENT_ID"
                ),
            )
            if requerimiento is not None:
                return requerimiento
            if not required.issubset(set(filtros)):
                raise HorarioServiceError(
                    "El requerimiento no existe", "REQUIREMENT_NOT_FOUND", 404
                )

        missing = required - set(filtros)
        if missing:
            raise HorarioServiceError(
                "Parámetros obligatorios faltantes: " + ", ".join(sorted(missing)),
                "MISSING_FIELDS",
                400,
            )
        fecha = HorarioService._validate_date(filtros["fecha"], "fecha")
        id_turno = HorarioService._validate_id(
            filtros["id_turno"], "id_turno", "INVALID_SHIFT_FILTER"
        )
        id_area = HorarioService._validate_id(
            filtros["id_area"], "id_area", "INVALID_AREA_FILTER"
        )
        id_cargo = HorarioService._validate_id(
            filtros["id_cargo"], "id_cargo", "INVALID_POSITION_FILTER"
        )
        requerimiento = RequerimientoTurno.query.filter_by(
            fecha=fecha,
            id_turno=id_turno,
            id_area=id_area,
            id_cargo=id_cargo,
            activo=True,
            tipo_requerimiento="FECHA",
        ).first()
        if requerimiento is None:
            plantilla = RequerimientoTurno.query.filter_by(
                fecha=None,
                id_turno=id_turno,
                id_area=id_area,
                id_cargo=id_cargo,
                activo=True,
                tipo_requerimiento="GLOBAL",
            ).first()
            if plantilla and (
                plantilla.dia_semana is None
                or plantilla.dia_semana == fecha.isoweekday()
            ):
                requerimiento = RequerimientoRuntime(plantilla, fecha)
        if requerimiento is None:
            raise HorarioServiceError(
                "No existe un requerimiento activo para esos parámetros",
                "REQUIREMENT_NOT_FOUND",
                404,
            )
        return requerimiento

    @staticmethod
    def _razones_bloqueo(horario, requerimiento, empleado):
        """Enumera las reglas que impiden asignar un empleado a un requerimiento."""

        razones = []
        if not empleado.activo:
            razones.append("empleado inactivo")
        turno = db.session.get(Turno, requerimiento.id_turno)
        if turno is None or not turno.activo:
            razones.append("turno inactivo")
        if empleado.id_cargo != requerimiento.id_cargo:
            razones.append("cargo incompatible")
        if empleado.id_area != requerimiento.id_area:
            razones.append("área incompatible")
        if HorarioService._tiene_permiso_aprobado(empleado, requerimiento.fecha):
            razones.append("permiso aprobado")
        if HorarioService._tiene_disponibilidad_negativa(empleado, requerimiento):
            razones.append("disponibilidad administrativa negativa")
        if HorarioService._tiene_turno_mismo_dia(horario, empleado, requerimiento.fecha):
            razones.append("doble turno mismo día")
        if HorarioService._tiene_solapamiento(horario, empleado, requerimiento):
            razones.append("solapamiento")
        if HorarioService._incumple_descanso_minimo(horario, empleado, requerimiento):
            razones.append("descanso mínimo")
        if HorarioService._excede_horas_maximas(horario, empleado, requerimiento):
            razones.append("horas máximas")
        return razones

    @staticmethod
    def _validar_elegibilidad_asignacion(
        horario,
        fecha,
        id_turno,
        empleado,
        id_cargo,
        id_area,
        mismatch_as_error=True,
    ):
        """Aplica las mismas reglas de elegibilidad usadas en candidatos y resolución."""

        turno = HorarioService._get_active_shift(id_turno)
        cargo = HorarioService._get_active_position(id_cargo)
        area = None
        if id_area is not None:
            area = HorarioService._get_active_area(id_area)
        elif empleado.id_area is not None:
            id_area = empleado.id_area
            area = empleado.area

        if mismatch_as_error and empleado.id_cargo != id_cargo:
            raise HorarioServiceError(
                "El empleado no pertenece al cargo indicado",
                "EMPLOYEE_POSITION_MISMATCH",
                400,
            )
        if mismatch_as_error and empleado.id_area is not None and id_area != empleado.id_area:
            raise HorarioServiceError(
                "El empleado no pertenece al área indicada",
                "EMPLOYEE_AREA_MISMATCH",
                400,
            )

        requerimiento = RequerimientoRuntime.from_values(
            fecha=fecha,
            id_turno=id_turno,
            id_cargo=id_cargo,
            id_area=id_area,
            cantidad_requerida=1,
            turno=turno,
            cargo=cargo,
            area=area,
        )
        razones = HorarioService._razones_bloqueo(horario, requerimiento, empleado)
        if razones:
            raise HorarioServiceError(
                "El empleado no es elegible: " + ", ".join(razones),
                "EMPLOYEE_NOT_ELIGIBLE",
                400,
            )
        return id_area

    @staticmethod
    def _tiene_permiso_aprobado(empleado, fecha):
        return SolicitudPermiso.query.filter(
            SolicitudPermiso.id_empleado == empleado.id_empleado,
            SolicitudPermiso.estado == "APROBADO",
            SolicitudPermiso.fecha_inicio <= fecha,
            SolicitudPermiso.fecha_fin >= fecha,
        ).first() is not None

    @staticmethod
    def _tiene_disponibilidad_negativa(empleado, requerimiento):
        disponibilidad = Disponibilidad.query.filter_by(
            id_empleado=empleado.id_empleado,
            fecha=requerimiento.fecha,
            id_turno=requerimiento.id_turno,
        ).first()
        return disponibilidad is not None and not disponibilidad.disponible

    @staticmethod
    def _tiene_turno_mismo_dia(horario, empleado, fecha):
        return HorarioDetalle.query.filter_by(
            id_horario=horario.id_horario,
            id_empleado=empleado.id_empleado,
            fecha=fecha,
        ).first() is not None

    @staticmethod
    def _excede_horas_maximas(horario, empleado, requerimiento):
        turno = db.session.get(Turno, requerimiento.id_turno)
        if turno is None:
            return False
        horas_actuales = (
            db.session.query(func.coalesce(func.sum(Turno.duracion_horas), 0))
            .select_from(HorarioDetalle)
            .join(Turno, HorarioDetalle.id_turno == Turno.id_turno)
            .filter(
                HorarioDetalle.id_horario == horario.id_horario,
                HorarioDetalle.id_empleado == empleado.id_empleado,
            )
            .scalar()
            or 0
        )
        maximas = float(empleado.horas_maximas_semana or 0)
        return bool(maximas and float(horas_actuales) + float(turno.duracion_horas or 0) > maximas)

    @staticmethod
    def _tiene_solapamiento(horario, empleado, requerimiento):
        turno_nuevo = db.session.get(Turno, requerimiento.id_turno)
        if turno_nuevo is None:
            return False
        nuevo_inicio, nuevo_fin = HorarioService._intervalo_turno(
            requerimiento.fecha,
            turno_nuevo,
        )
        detalles = HorarioDetalle.query.filter_by(
            id_horario=horario.id_horario,
            id_empleado=empleado.id_empleado,
        ).all()
        for detalle in detalles:
            if detalle.turno is None:
                continue
            inicio, fin = HorarioService._intervalo_turno(
                detalle.fecha,
                detalle.turno,
            )
            if nuevo_inicio < fin and inicio < nuevo_fin:
                return True
        return False

    @staticmethod
    def _incumple_descanso_minimo(horario, empleado, requerimiento):
        turno_nuevo = db.session.get(Turno, requerimiento.id_turno)
        if turno_nuevo is None:
            return False
        descanso_minimo = HorarioService._descanso_minimo_horario(horario)
        nuevo_inicio, nuevo_fin = HorarioService._intervalo_turno(
            requerimiento.fecha,
            turno_nuevo,
        )
        detalles = HorarioDetalle.query.filter_by(
            id_horario=horario.id_horario,
            id_empleado=empleado.id_empleado,
        ).all()
        for detalle in detalles:
            if detalle.turno is None:
                continue
            inicio, fin = HorarioService._intervalo_turno(
                detalle.fecha,
                detalle.turno,
            )
            descanso_antes = (nuevo_inicio - fin).total_seconds() / 3600
            descanso_despues = (inicio - nuevo_fin).total_seconds() / 3600
            if 0 <= descanso_antes < descanso_minimo:
                return True
            if 0 <= descanso_despues < descanso_minimo:
                return True
        return False

    @staticmethod
    def _descanso_minimo_horario(horario):
        reglas = HorarioService._reglas_horario(horario)
        return int(reglas.get("descanso_minimo_horas", 12) or 12)

    @staticmethod
    def _reglas_horario(horario):
        if horario is None or not getattr(horario, "penalizaciones", None):
            return rules_from_stored_payload(None)
        try:
            payload = json.loads(horario.penalizaciones)
        except (TypeError, ValueError):
            return rules_from_stored_payload(None)
        return rules_from_stored_payload(payload)

    @staticmethod
    def _intervalo_turno(fecha, turno):
        inicio = datetime.combine(normalizar_fecha(fecha), turno.hora_inicio)
        fin = datetime.combine(normalizar_fecha(fecha), turno.hora_fin)
        if turno.cruza_medianoche or fin <= inicio:
            fin += timedelta(days=1)
        return inicio, fin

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
    def _ensure_no_schedule_overlap(
        id_area,
        fecha_inicio,
        fecha_fin,
        estado,
        exclude_id=None,
    ):
        if not HorarioService._is_blocking_state(estado, activo=True):
            return
        existente = HorarioService.buscar_horario_superpuesto(
            id_area,
            fecha_inicio,
            fecha_fin,
            id_horario_excluir=exclude_id,
        )
        if existente is not None:
            HorarioService._raise_schedule_overlap(
                existente,
                id_area,
                fecha_inicio,
                fecha_fin,
            )

    @staticmethod
    def _raise_schedule_overlap(existente, id_area, fecha_inicio, fecha_fin):
        raise HorarioServiceError(
            "Ya existe un horario activo superpuesto para esta área y rango.",
            "SCHEDULE_ALREADY_EXISTS",
            409,
            data={
                "id_horario": existente.id_horario,
                "id_horario_existente": existente.id_horario,
                "id_area": id_area,
                "fecha_inicio_existente": existente.fecha_inicio.isoformat(),
                "fecha_fin_existente": existente.fecha_fin.isoformat(),
                "fecha_inicio_solicitada": fecha_inicio.isoformat(),
                "fecha_fin_solicitada": fecha_fin.isoformat(),
                "reason": "RANGE_OVERLAP",
                "horario": HorarioService.horario_existente_to_dict(existente),
            },
        )

    @staticmethod
    def _is_blocking_state(estado, activo=True):
        return bool(activo and estado in HorarioService.ESTADOS_BLOQUEANTES)

    @staticmethod
    def _update_schedule_audit(horario, actor_id):
        horario.actualizado_por = actor_id
        horario.fecha_actualizacion = utc_now()

    @staticmethod
    def _transicion_guardar_borrador(horario, actor_id=None):
        estado = horario.estado
        if estado not in HorarioService.ESTADOS_VALIDOS and estado != "PUBLICADO":
            raise HorarioServiceError(
                "El estado actual del horario no es válido para esta operación",
                "INVALID_SCHEDULE_STATE",
                400,
            )
        if estado in HorarioService.ESTADOS_NO_REACTIVABLES:
            raise HorarioServiceError(
                "No se puede guardar este horario como borrador desde su estado actual",
                "SCHEDULE_SAVE_DRAFT_NOT_ALLOWED",
                400,
            )
        if estado == "BORRADOR" and horario.activo:
            return horario
        if horario.id_area is not None:
            HorarioService._ensure_no_schedule_overlap(
                horario.id_area,
                horario.fecha_inicio,
                horario.fecha_fin,
                "BORRADOR",
                exclude_id=horario.id_horario,
            )
        horario.estado = "BORRADOR"
        horario.activo = True
        HorarioService._update_schedule_audit(horario, actor_id)
        HorarioService._commit("No fue posible guardar el borrador")
        return horario

    @staticmethod
    def _transicion_descartar(horario, actor_id=None):
        estado = horario.estado
        if estado not in HorarioService.ESTADOS_VALIDOS and estado != "PUBLICADO":
            raise HorarioServiceError(
                "El estado actual del horario no es válido para esta operación",
                "INVALID_SCHEDULE_STATE",
                400,
            )
        if estado in {"APROBADO", "PUBLICADO"}:
            raise HorarioServiceError(
                "Este horario debe anularse mediante el flujo de cancelación explícita",
                "SCHEDULE_DISCARD_NOT_ALLOWED",
                400,
            )
        if estado == "CANCELADO" and not horario.activo:
            return horario
        horario.estado = "CANCELADO"
        horario.activo = False
        HorarioService._update_schedule_audit(horario, actor_id)
        HorarioService._commit("No fue posible descartar el horario")
        return horario

    @staticmethod
    def _transicion_cancelar(horario, actor_id=None):
        if not HorarioService._is_blocking_state(horario.estado, horario.activo):
            raise HorarioServiceError(
                "Solo se pueden anular horarios activos",
                "SCHEDULE_CANCEL_NOT_ALLOWED",
                400,
            )
        horario.estado = "CANCELADO"
        horario.activo = False
        HorarioService._update_schedule_audit(horario, actor_id)
        HorarioService._commit("No fue posible cancelar el horario")
        return horario

    @staticmethod
    def _cobertura_desde_horario(horario):
        if not horario or not horario.penalizaciones:
            return None
        try:
            payload = json.loads(horario.penalizaciones)
        except (TypeError, ValueError):
            return None
        metricas = payload.get("metricas") if isinstance(payload, dict) else {}
        return (metricas or {}).get("cobertura_porcentaje")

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
