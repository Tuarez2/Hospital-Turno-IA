"""Capa de aplicación para generar y persistir horarios automáticos."""

import json
from datetime import date, datetime

from sqlalchemy.exc import SQLAlchemyError

from algorithms.genetic_scheduler import GeneticScheduler
from database.connection import db
from models.area import Area
from models.disponibilidad import Disponibilidad
from models.empleado import Empleado
from models.horario import Horario
from models.horario_detalle import HorarioDetalle
from models.preferencia_turno import PreferenciaTurno
from models.requerimiento_turno import RequerimientoTurno
from models.turno import Turno
from utils.datetime_utils import utc_now


class AlgoritmoServiceError(Exception):
    def __init__(self, message, error_code, status_code=400):
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.status_code = status_code


class AlgoritmoService:
    PARAMETROS_DEFAULT = {
        "tamano_poblacion": 30,
        "generaciones": 50,
        "probabilidad_cruce": 0.8,
        "probabilidad_mutacion": 0.1,
    }
    CAMPOS = {"nombre", "fecha_inicio", "fecha_fin", "parametros"}

    @staticmethod
    def generar_horario(data, actor_id=None):
        nombre, fecha_inicio, fecha_fin, parametros = (
            AlgoritmoService._validar_solicitud(data)
        )

        areas_activas = Area.query.filter(Area.activo.is_(True)).all()
        ids_areas_activas = {area.id_area for area in areas_activas}

        requerimientos = RequerimientoTurno.query.filter(
            RequerimientoTurno.activo.is_(True),
            RequerimientoTurno.fecha >= fecha_inicio,
            RequerimientoTurno.fecha <= fecha_fin,
        ).order_by(RequerimientoTurno.fecha, RequerimientoTurno.id_requerimiento).all()
        requerimientos = [
            requerimiento
            for requerimiento in requerimientos
            if requerimiento.id_area is None
            or requerimiento.id_area in ids_areas_activas
        ]
        if not requerimientos:
            raise AlgoritmoServiceError(
                "No existen requerimientos activos en el rango solicitado",
                "NO_ACTIVE_REQUIREMENTS",
            )

        empleados = Empleado.query.filter(Empleado.activo.is_(True)).all()
        if not empleados:
            raise AlgoritmoServiceError(
                "No existen empleados activos para generar el horario",
                "NO_ACTIVE_EMPLOYEES",
            )

        turnos = Turno.query.filter(Turno.activo.is_(True)).all()
        ids_empleados = [empleado.id_empleado for empleado in empleados]
        disponibilidades = Disponibilidad.query.filter(
            Disponibilidad.id_empleado.in_(ids_empleados),
            Disponibilidad.fecha >= fecha_inicio,
            Disponibilidad.fecha <= fecha_fin,
        ).all()
        preferencias = PreferenciaTurno.query.filter(
            PreferenciaTurno.activo.is_(True),
            PreferenciaTurno.id_empleado.in_(ids_empleados),
        ).all()

        scheduler = GeneticScheduler(
            requerimientos=requerimientos,
            empleados=empleados,
            disponibilidades=disponibilidades,
            preferencias=preferencias,
            turnos=turnos,
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
            **parametros,
        )
        if not any(scheduler.candidatos_para(r) for r in requerimientos):
            raise AlgoritmoServiceError(
                "No hay empleados elegibles para cubrir ningún requerimiento",
                "NO_ELIGIBLE_EMPLOYEES",
            )

        mejor = scheduler.ejecutar()
        return AlgoritmoService._guardar_resultado(
            nombre,
            fecha_inicio,
            fecha_fin,
            mejor,
            actor_id,
        )

    @staticmethod
    def _guardar_resultado(nombre, fecha_inicio, fecha_fin, cromosoma, actor_id):
        ahora = utc_now()
        penalizaciones_json = json.dumps(
            cromosoma.penalizaciones, ensure_ascii=False, sort_keys=True
        )
        horario = Horario(
            nombre=nombre,
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
            estado="GENERADO",
            fitness_score=cromosoma.fitness_score,
            penalizaciones=penalizaciones_json,
            activo=True,
            creado_por=actor_id,
            actualizado_por=actor_id,
            fecha_creacion=ahora,
            fecha_actualizacion=ahora,
        )
        db.session.add(horario)

        detalles_con_requerimiento = []
        claves = set()
        try:
            db.session.flush()
            for asignacion in cromosoma.asignaciones:
                fecha = AlgoritmoService._parsear_fecha(
                    asignacion["fecha"], "fecha"
                )
                clave = (
                    fecha,
                    asignacion["id_turno"],
                    asignacion["id_empleado"],
                )
                if clave in claves:
                    continue
                claves.add(clave)
                detalle = HorarioDetalle(
                    id_horario=horario.id_horario,
                    fecha=fecha,
                    id_turno=asignacion["id_turno"],
                    id_empleado=asignacion["id_empleado"],
                    id_cargo=asignacion["id_cargo"],
                    id_area=asignacion.get("id_area"),
                    creado_por=actor_id,
                    actualizado_por=actor_id,
                    fecha_creacion=ahora,
                    fecha_actualizacion=ahora,
                )
                db.session.add(detalle)
                detalles_con_requerimiento.append(
                    (detalle, asignacion["id_requerimiento"])
                )
            db.session.commit()
        except (SQLAlchemyError, ValueError, KeyError) as exc:
            db.session.rollback()
            raise AlgoritmoServiceError(
                "No fue posible guardar el horario generado",
                "DATABASE_ERROR",
                500,
            ) from exc

        data = horario.to_dict()
        data["detalles"] = []
        for detalle, id_requerimiento in detalles_con_requerimiento:
            detalle_data = detalle.to_dict()
            detalle_data["id_requerimiento"] = id_requerimiento
            data["detalles"].append(detalle_data)
        return data

    @staticmethod
    def _validar_solicitud(data):
        if not isinstance(data, dict):
            raise AlgoritmoServiceError(
                "El cuerpo debe ser un objeto JSON", "BAD_REQUEST"
            )
        desconocidos = set(data) - AlgoritmoService.CAMPOS
        if desconocidos:
            raise AlgoritmoServiceError(
                "Campos no permitidos: " + ", ".join(sorted(desconocidos)),
                "INVALID_FIELDS",
            )
        for campo in ("nombre", "fecha_inicio", "fecha_fin"):
            if campo not in data:
                raise AlgoritmoServiceError(
                    f"El campo {campo} es obligatorio", "MISSING_FIELDS"
                )

        nombre = data["nombre"]
        if not isinstance(nombre, str) or not nombre.strip():
            raise AlgoritmoServiceError("El nombre es obligatorio", "INVALID_NAME")
        nombre = nombre.strip()
        if len(nombre) > 150:
            raise AlgoritmoServiceError(
                "El nombre no puede superar 150 caracteres", "INVALID_NAME"
            )
        fecha_inicio = AlgoritmoService._parsear_fecha(
            data["fecha_inicio"], "fecha_inicio"
        )
        fecha_fin = AlgoritmoService._parsear_fecha(data["fecha_fin"], "fecha_fin")
        if fecha_fin < fecha_inicio:
            raise AlgoritmoServiceError(
                "La fecha_fin no puede ser menor que la fecha_inicio",
                "INVALID_DATE_RANGE",
            )
        parametros = AlgoritmoService._validar_parametros(data.get("parametros"))
        return nombre, fecha_inicio, fecha_fin, parametros

    @staticmethod
    def _validar_parametros(parametros):
        if parametros is None:
            return dict(AlgoritmoService.PARAMETROS_DEFAULT)
        if not isinstance(parametros, dict):
            raise AlgoritmoServiceError(
                "Los parametros deben ser un objeto JSON", "INVALID_PARAMETERS"
            )
        desconocidos = set(parametros) - set(AlgoritmoService.PARAMETROS_DEFAULT)
        if desconocidos:
            raise AlgoritmoServiceError(
                "Parámetros no permitidos: " + ", ".join(sorted(desconocidos)),
                "INVALID_PARAMETERS",
            )
        resultado = dict(AlgoritmoService.PARAMETROS_DEFAULT)
        resultado.update(parametros)
        for campo in ("tamano_poblacion", "generaciones"):
            valor = resultado[campo]
            if isinstance(valor, bool) or not isinstance(valor, int) or valor < 1:
                raise AlgoritmoServiceError(
                    f"{campo} debe ser un entero positivo", "INVALID_PARAMETERS"
                )
        for campo in ("probabilidad_cruce", "probabilidad_mutacion"):
            valor = resultado[campo]
            if isinstance(valor, bool) or not isinstance(valor, (int, float)):
                raise AlgoritmoServiceError(
                    f"{campo} debe ser numérica", "INVALID_PARAMETERS"
                )
            if not 0 <= float(valor) <= 1:
                raise AlgoritmoServiceError(
                    f"{campo} debe estar entre 0 y 1", "INVALID_PARAMETERS"
                )
            resultado[campo] = float(valor)
        return resultado

    @staticmethod
    def _parsear_fecha(valor, campo):
        if isinstance(valor, date) and not isinstance(valor, datetime):
            return valor
        if isinstance(valor, str):
            try:
                return datetime.strptime(valor, "%Y-%m-%d").date()
            except ValueError:
                pass
        raise AlgoritmoServiceError(
            f"El campo {campo} debe usar el formato YYYY-MM-DD", "INVALID_DATE"
        )
