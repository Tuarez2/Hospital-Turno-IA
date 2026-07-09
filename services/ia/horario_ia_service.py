"""Servicio de IA para proponer horarios hospitalarios 24/7.

La implementacion es deliberadamente simple: usa una aproximacion evolutiva
sin dependencias externas y devuelve una propuesta explicable para el MVP.
"""

import json
import random
from collections import defaultdict
from copy import deepcopy
from datetime import date, datetime, timedelta
from time import perf_counter

from sqlalchemy.exc import SQLAlchemyError

from database.connection import db
from models.area import Area
from models.cargo import Cargo
from models.disponibilidad import Disponibilidad
from models.empleado import Empleado
from models.generacion_ia import GeneracionIA
from models.horario import Horario
from models.horario_detalle import HorarioDetalle
from models.preferencia_turno import PreferenciaTurno
from models.requerimiento_turno import RequerimientoTurno
from models.solicitud_permiso import SolicitudPermiso
from models.turno import Turno
from services.ia.constraints import normalizar_fecha, obtener_valor
from services.ia.fitness import PESOS, evaluar_horario
from utils.datetime_utils import utc_now


class HorarioIaServiceError(Exception):
    def __init__(self, message, error_code, status_code=400, data=None):
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.status_code = status_code
        self.data = data


class HorarioIaService:
    CAMPOS = {
        "fecha_inicio",
        "fecha_fin",
        "id_area",
        "guardar_resultado",
        "nombre",
        "tamano_poblacion",
        "generaciones",
        "probabilidad_mutacion",
        "elite_size",
        "semilla_random",
        "max_runtime_seconds",
        "early_stop_generations",
    }
    CAMPOS_GUARDAR_PROPUESTA = {
        "fecha_inicio",
        "fecha_fin",
        "id_area",
        "nombre",
        "asignaciones",
        "metricas",
        "conflictos",
    }
    DEFAULTS = {
        "guardar_resultado": False,
        "nombre": None,
        "tamano_poblacion": 20,
        "generaciones": 30,
        "probabilidad_mutacion": 0.1,
        "elite_size": 2,
        "semilla_random": None,
        "max_runtime_seconds": 25,
        "early_stop_generations": 8,
    }

    def __init__(
        self,
        fecha_inicio,
        fecha_fin,
        id_area,
        guardar_resultado=False,
        nombre=None,
        tamano_poblacion=20,
        generaciones=30,
        probabilidad_mutacion=0.1,
        elite_size=2,
        semilla_random=None,
        max_runtime_seconds=25,
        early_stop_generations=8,
        datos=None,
        actor_id=None,
    ):
        self.fecha_inicio = self._parsear_fecha(fecha_inicio, "fecha_inicio")
        self.fecha_fin = self._parsear_fecha(fecha_fin, "fecha_fin")
        if self.fecha_fin < self.fecha_inicio:
            raise HorarioIaServiceError(
                "La fecha_fin no puede ser menor que la fecha_inicio",
                "INVALID_DATE_RANGE",
            )
        self.id_area = self._entero_positivo(id_area, "id_area")
        self.area = self._obtener_area_activa(self.id_area)
        self.guardar_resultado = self._booleano(
            guardar_resultado, "guardar_resultado"
        )
        self.nombre = self._nombre(nombre)
        self.tamano_poblacion = self._entero_positivo(
            tamano_poblacion, "tamano_poblacion"
        )
        self.generaciones = self._entero_positivo(generaciones, "generaciones")
        self.probabilidad_mutacion = self._probabilidad(
            probabilidad_mutacion, "probabilidad_mutacion"
        )
        self.elite_size = max(1, self._entero_positivo(elite_size, "elite_size"))
        self.elite_size = min(self.elite_size, self.tamano_poblacion)
        self.max_runtime_seconds = self._numero_positivo(
            max_runtime_seconds,
            "max_runtime_seconds",
        )
        self.early_stop_generations = self._entero_positivo(
            early_stop_generations,
            "early_stop_generations",
        )
        self.random = random.Random(semilla_random)
        self.datos = datos
        self.actor_id = actor_id
        self.indices = {}
        self.tiempos = {}
        self.generaciones_ejecutadas = 0
        self.early_stop = False
        self.tiempo_limite_alcanzado = False
        self.advertencias = []

    @classmethod
    def desde_request(cls, data, actor_id=None):
        if not isinstance(data, dict):
            raise HorarioIaServiceError(
                "El cuerpo debe ser un objeto JSON", "BAD_REQUEST"
            )
        desconocidos = set(data) - cls.CAMPOS
        if desconocidos:
            raise HorarioIaServiceError(
                "Campos no permitidos: " + ", ".join(sorted(desconocidos)),
                "INVALID_FIELDS",
            )
        for campo in ("fecha_inicio", "fecha_fin", "id_area"):
            if campo not in data:
                if campo == "id_area":
                    raise HorarioIaServiceError(
                        "Selecciona un área para generar el horario.",
                        "MISSING_FIELDS",
                    )
                raise HorarioIaServiceError(
                    f"El campo {campo} es obligatorio", "MISSING_FIELDS"
                )
        parametros = dict(cls.DEFAULTS)
        parametros.update({k: data[k] for k in data if k in parametros})
        return cls(
            fecha_inicio=data["fecha_inicio"],
            fecha_fin=data["fecha_fin"],
            id_area=data["id_area"],
            actor_id=actor_id,
            **parametros,
        )

    @classmethod
    def ejecutar_desde_request(cls, data, actor_id=None):
        inicio = perf_counter()
        service = None
        try:
            service = cls.desde_request(data, actor_id=actor_id)
            resultado = service.ejecutar()
            duracion_ms = cls._elapsed_ms(inicio)
            estado_respuesta = resultado.get("estado")
            estado = (
                "EXITOSA"
                if estado_respuesta == "COMPLETA"
                else "CONFLICTOS"
                if estado_respuesta in {"PARCIAL", "PARCIAL_TIEMPO_LIMITE"}
                else (
                    "CONFLICTOS"
                    if (resultado.get("metricas") or {}).get("conflictos_total", 0) > 0
                    else "EXITOSA"
                )
            )
            mensaje = resultado.get("mensaje") or (
                "Generación completada con conflictos pendientes."
                if estado != "COMPLETA"
                else "Generación completada correctamente."
            )
            service._registrar_generacion(
                estado=estado,
                tiempo_ejecucion_ms=duracion_ms,
                resultado=resultado,
                mensaje=mensaje,
            )
            return resultado
        except HorarioIaServiceError as exc:
            duracion_ms = cls._elapsed_ms(inicio)
            estado = (
                "DUPLICADA"
                if exc.error_code == "SCHEDULE_ALREADY_EXISTS_FOR_AREA_WEEK"
                else "FALLIDA"
            )
            if service is not None:
                service._registrar_generacion(
                    estado=estado,
                    tiempo_ejecucion_ms=duracion_ms,
                    resultado=exc.data,
                    mensaje=exc.message,
                    error_code=exc.error_code,
                )
            else:
                cls._registrar_generacion_desde_request(
                    data,
                    actor_id,
                    estado,
                    duracion_ms,
                    exc.message,
                    exc.error_code,
                )
            raise
        except Exception:
            duracion_ms = cls._elapsed_ms(inicio)
            mensaje = "Error interno al generar horario con IA."
            if service is not None:
                service._registrar_generacion(
                    estado="FALLIDA",
                    tiempo_ejecucion_ms=duracion_ms,
                    mensaje=mensaje,
                    error_code="INTERNAL_ERROR",
                )
            else:
                cls._registrar_generacion_desde_request(
                    data,
                    actor_id,
                    "FALLIDA",
                    duracion_ms,
                    mensaje,
                    "INTERNAL_ERROR",
                )
            raise

    @staticmethod
    def listar_generaciones(filtros=None):
        filtros = filtros or {}
        query = GeneracionIA.query
        if filtros.get("id_area"):
            try:
                id_area = int(filtros["id_area"])
            except (TypeError, ValueError):
                raise HorarioIaServiceError(
                    "id_area debe ser un entero", "INVALID_PARAMETERS"
                )
            query = query.filter(GeneracionIA.id_area == id_area)
        if filtros.get("estado"):
            query = query.filter(GeneracionIA.estado == filtros["estado"].upper())
        try:
            limite = int(filtros.get("limite") or filtros.get("limit") or 20)
        except (TypeError, ValueError):
            raise HorarioIaServiceError(
                "limite debe ser un entero", "INVALID_PARAMETERS"
            )
        limite = max(1, min(limite, 100))
        generaciones = (
            query.order_by(
                GeneracionIA.fecha_generacion.desc(),
                GeneracionIA.id_generacion.desc(),
            )
            .limit(limite)
            .all()
        )
        return {
            "generaciones": [
                generacion.to_dict(incluir_resultado=False)
                for generacion in generaciones
            ],
            "total": len(generaciones),
        }

    @staticmethod
    def obtener_generacion(id_generacion):
        generacion = db.session.get(GeneracionIA, id_generacion)
        if generacion is None:
            raise HorarioIaServiceError(
                "La generación IA no existe", "GENERATION_NOT_FOUND", 404
            )
        return generacion.to_dict(incluir_resultado=True)

    @classmethod
    def guardar_propuesta_desde_request(cls, data, actor_id=None):
        inicio = perf_counter()
        service = None
        try:
            service = cls._servicio_para_guardar_propuesta(data, actor_id)
            resultado = service.guardar_propuesta(data)
            duracion_ms = cls._elapsed_ms(inicio)
            resultado.setdefault("tiempos", {})
            resultado["tiempos"]["guardado_ms"] = duracion_ms
            estado = (
                "CONFLICTOS"
                if (resultado.get("metricas") or {}).get("conflictos_total", 0) > 0
                else "EXITOSA"
            )
            service._registrar_generacion(
                estado=estado,
                tiempo_ejecucion_ms=duracion_ms,
                resultado=resultado,
                mensaje="Propuesta IA guardada como borrador.",
            )
            return resultado
        except HorarioIaServiceError as exc:
            duracion_ms = cls._elapsed_ms(inicio)
            if service is not None:
                service._registrar_generacion(
                    estado=(
                        "DUPLICADA"
                        if exc.error_code == "SCHEDULE_ALREADY_EXISTS_FOR_AREA_WEEK"
                        else "FALLIDA"
                    ),
                    tiempo_ejecucion_ms=duracion_ms,
                    resultado=exc.data,
                    mensaje=exc.message,
                    error_code=exc.error_code,
                )
            raise

    @classmethod
    def _servicio_para_guardar_propuesta(cls, data, actor_id):
        if not isinstance(data, dict):
            raise HorarioIaServiceError(
                "El cuerpo debe ser un objeto JSON", "BAD_REQUEST"
            )
        desconocidos = set(data) - cls.CAMPOS_GUARDAR_PROPUESTA
        if desconocidos:
            raise HorarioIaServiceError(
                "Campos no permitidos: " + ", ".join(sorted(desconocidos)),
                "INVALID_FIELDS",
            )
        for campo in ("fecha_inicio", "fecha_fin", "id_area", "asignaciones"):
            if campo not in data:
                raise HorarioIaServiceError(
                    f"El campo {campo} es obligatorio", "MISSING_FIELDS"
                )
        return cls(
            fecha_inicio=data["fecha_inicio"],
            fecha_fin=data["fecha_fin"],
            id_area=data["id_area"],
            guardar_resultado=False,
            nombre=data.get("nombre"),
            actor_id=actor_id,
        )

    @staticmethod
    def estado_modulo(fecha_inicio=None, fecha_fin=None, id_area=None):
        area = None
        if id_area not in (None, ""):
            area = HorarioIaService._obtener_area_activa(
                HorarioIaService._entero_positivo(
                    int(id_area) if str(id_area).isdigit() else id_area,
                    "id_area",
                )
            )
        empleados_query = Empleado.query.filter(Empleado.activo.is_(True))
        if area:
            empleados_query = empleados_query.filter(Empleado.id_area == area.id_area)
        empleados = empleados_query.all()
        turnos = Turno.query.filter(Turno.activo.is_(True)).all()
        empleados_activos = len(empleados)
        turnos_activos = len(turnos)
        periodo = None
        requerimientos_query = RequerimientoTurno.query.filter(
            RequerimientoTurno.activo.is_(True),
            RequerimientoTurno.tipo_requerimiento == "GLOBAL",
        )
        if area:
            requerimientos_query = requerimientos_query.filter(
                RequerimientoTurno.id_area == area.id_area
            )

        if fecha_inicio or fecha_fin:
            if not fecha_inicio or not fecha_fin:
                raise HorarioIaServiceError(
                    "fecha_inicio y fecha_fin deben enviarse juntas",
                    "INVALID_DATE_RANGE",
                )
            inicio = HorarioIaService._parsear_fecha(fecha_inicio, "fecha_inicio")
            fin = HorarioIaService._parsear_fecha(fecha_fin, "fecha_fin")
            if fin < inicio:
                raise HorarioIaServiceError(
                    "La fecha_fin no puede ser menor que la fecha_inicio",
                    "INVALID_DATE_RANGE",
                )
            periodo = {
                "fecha_inicio": inicio.isoformat(),
                "fecha_fin": fin.isoformat(),
            }
            ids_turnos_activos = [turno.id_turno for turno in turnos]
            requerimientos_query = requerimientos_query.filter(
                RequerimientoTurno.id_turno.in_(ids_turnos_activos),
            )
            horario_existente = None
            if area:
                horario_existente = HorarioIaService._horario_bloqueante(
                    area.id_area, inicio, fin
                )
            else:
                horario_existente = None
        else:
            horario_existente = None

        requerimientos = requerimientos_query.all()
        if not requerimientos and periodo:
            legacy_query = RequerimientoTurno.query.filter(
                RequerimientoTurno.activo.is_(True),
                RequerimientoTurno.tipo_requerimiento == "FECHA",
                RequerimientoTurno.fecha >= inicio,
                RequerimientoTurno.fecha <= fin,
            )
            if area:
                legacy_query = legacy_query.filter(
                    RequerimientoTurno.id_area == area.id_area
                )
            legacy_query = legacy_query.filter(
                RequerimientoTurno.id_turno.in_(ids_turnos_activos)
            )
            requerimientos = legacy_query.all()
        requerimientos_activos = len(requerimientos)
        cargos_requeridos = {req.id_cargo for req in requerimientos}
        empleados_compatibles = [
            empleado
            for empleado in empleados
            if not cargos_requeridos
            or empleado.id_cargo in cargos_requeridos
        ]
        recomendaciones = []
        if empleados_activos == 0:
            recomendaciones.append("Registrar empleados activos.")
        if turnos_activos == 0:
            recomendaciones.append("Registrar turnos activos.")
        if requerimientos_activos == 0:
            if periodo:
                recomendaciones.append(
                    "No existen requerimientos globales activos para el área seleccionada."
                )
            else:
                recomendaciones.append("Cargar requerimientos globales activos por área, turno y cargo.")
        if not recomendaciones:
            recomendaciones.append("El modulo esta listo para generar una propuesta.")

        return {
            "ia_activa": True,
            "empleados_suficientes": empleados_activos > 0,
            "turnos_cargados": turnos_activos > 0,
            "requerimientos_cargados": requerimientos_activos > 0,
            "totales": {
                "empleados_activos": empleados_activos,
                "turnos_activos": turnos_activos,
                "requerimientos_activos": requerimientos_activos,
                "empleados_compatibles": len(empleados_compatibles),
            },
            "area": area.to_dict() if area else None,
            "id_area": area.id_area if area else None,
            "area_nombre": area.nombre if area else None,
            "requerimientos": [req.to_dict() for req in requerimientos],
            "turnos": [turno.to_dict() for turno in turnos],
            "empleados_compatibles": [
                empleado.to_dict() for empleado in empleados_compatibles
            ],
            "horario_existente": (
                horario_existente.to_dict() if horario_existente else None
            ),
            "horario_existente_activo": horario_existente is not None,
            "id_horario_existente": (
                horario_existente.id_horario if horario_existente else None
            ),
            "periodo": periodo,
            "recomendaciones": recomendaciones,
        }

    @staticmethod
    def _elapsed_ms(start):
        return max(0, int(round((perf_counter() - start) * 1000)))

    @staticmethod
    def _json_text(payload):
        if payload is None:
            return None
        return json.dumps(payload, ensure_ascii=False, sort_keys=True, default=str)

    @staticmethod
    def _parsear_fecha_opcional(valor):
        try:
            return HorarioIaService._parsear_fecha(valor, "fecha")
        except HorarioIaServiceError:
            return None

    @staticmethod
    def _entero_opcional(valor):
        try:
            return int(valor)
        except (TypeError, ValueError):
            return None

    @classmethod
    def _registrar_generacion_desde_request(
        cls,
        data,
        actor_id,
        estado,
        tiempo_ejecucion_ms,
        mensaje,
        error_code,
    ):
        data = data if isinstance(data, dict) else {}
        fecha_inicio = cls._parsear_fecha_opcional(data.get("fecha_inicio"))
        fecha_fin = cls._parsear_fecha_opcional(data.get("fecha_fin"))
        id_area = cls._entero_opcional(data.get("id_area"))
        parametros = {
            "fecha_inicio": data.get("fecha_inicio"),
            "fecha_fin": data.get("fecha_fin"),
            "id_area": id_area,
            "guardar_resultado": data.get("guardar_resultado"),
            "tamano_poblacion": data.get("tamano_poblacion"),
            "generaciones": data.get("generaciones"),
            "probabilidad_mutacion": data.get("probabilidad_mutacion"),
            "elite_size": data.get("elite_size"),
            "max_runtime_seconds": data.get("max_runtime_seconds"),
            "early_stop_generations": data.get("early_stop_generations"),
            "semilla_random": data.get("semilla_random"),
            "usuario_solicitante": actor_id,
        }
        resultado = {
            "guardado": False,
            "error_code": error_code,
            "mensaje": mensaje,
        }
        cls._guardar_generacion_ia(
            id_usuario=actor_id,
            id_area=id_area,
            id_horario=None,
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
            estado=estado,
            parametros=parametros,
            resultado=resultado,
            fitness_final=None,
            cobertura_porcentaje=None,
            total_empleados=None,
            total_turnos=None,
            total_requerimientos=None,
            total_asignaciones=0,
            total_conflictos=1,
            tiempo_ejecucion_ms=tiempo_ejecucion_ms,
            mensaje=mensaje,
        )

    def _parametros_trazabilidad(self):
        return {
            "fecha_inicio": self.fecha_inicio.isoformat(),
            "fecha_fin": self.fecha_fin.isoformat(),
            "id_area": self.id_area,
            "guardar_resultado": self.guardar_resultado,
            "tamano_poblacion": self.tamano_poblacion,
            "generaciones": self.generaciones,
            "probabilidad_mutacion": self.probabilidad_mutacion,
            "elite_size": self.elite_size,
            "max_runtime_seconds": self.max_runtime_seconds,
            "early_stop_generations": self.early_stop_generations,
            "semilla_random": None,
            "usuario_solicitante": self.actor_id,
            "pesos_fitness": PESOS,
            "restricciones_consideradas": [
                "empleado_activo",
                "turno_activo",
                "empleado_compatible_con_requerimiento",
                "no_solapamiento_turnos",
                "no_doble_turno_mismo_dia",
                "respetar_disponibilidad",
                "respetar_permisos_aprobados",
                "cubrir_requerimientos_por_cargo",
                "no_exceder_horas_maximas",
                "validar_descanso_minimo",
                "preferencias",
                "equidad_carga",
            ],
        }

    def _resumen_resultado(self, resultado=None, mensaje=None, error_code=None):
        resultado = resultado or {}
        metricas = resultado.get("metricas") or {}
        conflictos = resultado.get("conflictos") or []
        asignaciones = resultado.get("asignaciones") or []
        conflictos_por_tipo = {}
        for conflicto in conflictos:
            tipo = conflicto.get("tipo") or conflicto.get("codigo") or "SIN_TIPO"
            conflictos_por_tipo[tipo] = conflictos_por_tipo.get(tipo, 0) + 1
        requerimientos_no_cubiertos = [
            conflicto.get("detalle")
            for conflicto in conflictos
            if conflicto.get("codigo") == "REQUIREMENT_UNCOVERED"
            or conflicto.get("tipo") == "turno_sin_cubrir"
        ]
        resumen = {
            "guardado": bool(resultado.get("guardado")),
            "id_horario": resultado.get("id_horario")
            or (resultado.get("horario") or {}).get("id_horario"),
            "asignaciones_generadas": len(asignaciones),
            "conflictos_detectados": len(conflictos),
            "conflictos_por_tipo": conflictos_por_tipo,
            "requerimientos_no_cubiertos": requerimientos_no_cubiertos[:20],
            "cobertura_porcentaje": metricas.get("cobertura_porcentaje"),
            "fitness_final": metricas.get("fitness"),
            "advertencias": [
                value
                for value in (
                    resultado.get("advertencia"),
                    resultado.get("advertencia_capacidad"),
                    mensaje if error_code else None,
                )
                if value
            ],
            "estado_generacion": resultado.get("estado"),
            "tiempos": resultado.get("tiempos"),
        }
        if error_code:
            resumen["error_code"] = error_code
        return resumen

    def _registrar_generacion(
        self,
        estado,
        tiempo_ejecucion_ms,
        resultado=None,
        mensaje=None,
        error_code=None,
    ):
        resultado = resultado or {}
        metricas = resultado.get("metricas") or {}
        resumen = self._resumen_resultado(resultado, mensaje, error_code)
        id_horario = resumen.get("id_horario")
        self._guardar_generacion_ia(
            id_usuario=self.actor_id,
            id_area=self.id_area,
            id_horario=id_horario,
            fecha_inicio=self.fecha_inicio,
            fecha_fin=self.fecha_fin,
            estado=estado,
            parametros=self._parametros_trazabilidad(),
            resultado=resumen,
            fitness_final=metricas.get("fitness"),
            cobertura_porcentaje=metricas.get("cobertura_porcentaje"),
            total_empleados=len((self.datos or {}).get("empleados", []) or []),
            total_turnos=len((self.datos or {}).get("turnos", []) or []),
            total_requerimientos=len(
                (self.datos or {}).get("requerimientos", []) or []
            ),
            total_asignaciones=resumen.get("asignaciones_generadas", 0),
            total_conflictos=resumen.get("conflictos_detectados", 0),
            tiempo_ejecucion_ms=tiempo_ejecucion_ms,
            mensaje=mensaje,
        )

    @classmethod
    def _guardar_generacion_ia(
        cls,
        *,
        id_usuario,
        id_area,
        id_horario,
        fecha_inicio,
        fecha_fin,
        estado,
        parametros,
        resultado,
        fitness_final,
        cobertura_porcentaje,
        total_empleados,
        total_turnos,
        total_requerimientos,
        total_asignaciones,
        total_conflictos,
        tiempo_ejecucion_ms,
        mensaje,
    ):
        ahora = utc_now()
        try:
            generacion = GeneracionIA(
                id_usuario=id_usuario,
                id_area=id_area,
                id_horario=id_horario,
                algoritmo="HorarioIaService.GeneticScheduler",
                fecha_inicio=fecha_inicio,
                fecha_fin=fecha_fin,
                parametros=cls._json_text(parametros),
                resultado=cls._json_text(resultado),
                fitness=fitness_final,
                fitness_final=fitness_final,
                cobertura_porcentaje=cobertura_porcentaje,
                total_empleados=total_empleados,
                total_turnos=total_turnos,
                total_requerimientos=total_requerimientos,
                total_asignaciones=total_asignaciones,
                total_conflictos=total_conflictos,
                tiempo_ejecucion_seg=(
                    round(tiempo_ejecucion_ms / 1000, 2)
                    if tiempo_ejecucion_ms is not None
                    else None
                ),
                tiempo_ejecucion_ms=tiempo_ejecucion_ms,
                fecha_generacion=ahora,
                estado=estado,
                mensaje=mensaje,
                observaciones=mensaje,
                fecha_creacion=ahora,
                fecha_actualizacion=ahora,
            )
            db.session.add(generacion)
            db.session.commit()
        except SQLAlchemyError:
            db.session.rollback()

    def cargar_datos(self):
        """Carga datos activos y relacionados; no modifica registros."""

        inicio_total = perf_counter()
        inicio = perf_counter()
        empleados = Empleado.query.filter(
            Empleado.activo.is_(True),
            Empleado.id_area == self.id_area,
        ).all()
        self._registrar_tiempo("carga_empleados_ms", inicio)
        if not empleados:
            raise HorarioIaServiceError(
                "No existen empleados activos para generar el horario",
                "NO_ACTIVE_EMPLOYEES",
            )

        inicio = perf_counter()
        turnos = Turno.query.filter(Turno.activo.is_(True)).all()
        self._registrar_tiempo("carga_turnos_ms", inicio)
        if not turnos:
            raise HorarioIaServiceError(
                "No existen turnos activos para generar el horario",
                "NO_ACTIVE_SHIFTS",
            )

        ids_turnos_activos = {turno.id_turno for turno in turnos}
        inicio = perf_counter()
        requerimientos_globales = RequerimientoTurno.query.filter(
            RequerimientoTurno.activo.is_(True),
            RequerimientoTurno.tipo_requerimiento == "GLOBAL",
            RequerimientoTurno.id_area == self.id_area,
        ).order_by(RequerimientoTurno.fecha, RequerimientoTurno.id_requerimiento).all()
        requerimientos_globales = [
            req
            for req in requerimientos_globales
            if req.id_turno in ids_turnos_activos
        ]
        requerimientos_fecha = RequerimientoTurno.query.filter(
            RequerimientoTurno.activo.is_(True),
            RequerimientoTurno.tipo_requerimiento == "FECHA",
            RequerimientoTurno.fecha >= self.fecha_inicio,
            RequerimientoTurno.fecha <= self.fecha_fin,
            RequerimientoTurno.id_area == self.id_area,
        ).order_by(RequerimientoTurno.fecha, RequerimientoTurno.id_requerimiento).all()
        requerimientos_fecha = [
            req
            for req in requerimientos_fecha
            if req.id_turno in ids_turnos_activos
        ]
        requerimientos = self._expandir_requerimientos_globales(
            requerimientos_globales
        )
        claves_globales = {
            (
                obtener_valor(req, "fecha"),
                obtener_valor(req, "id_area"),
                obtener_valor(req, "id_turno"),
                obtener_valor(req, "id_cargo"),
            )
            for req in requerimientos
        }
        requerimientos_fecha = [
            req
            for req in requerimientos_fecha
            if (
                req.fecha,
                req.id_area,
                req.id_turno,
                req.id_cargo,
            )
            not in claves_globales
        ]
        requerimientos.extend(requerimientos_fecha)
        requerimientos.sort(
            key=lambda req: (
                normalizar_fecha(obtener_valor(req, "fecha")),
                obtener_valor(req, "id_turno"),
                obtener_valor(req, "id_cargo"),
                obtener_valor(req, "id_requerimiento"),
            )
        )
        self._registrar_tiempo("carga_requerimientos_ms", inicio)
        if not requerimientos:
            self.datos = {
                "fecha_inicio": self.fecha_inicio,
                "fecha_fin": self.fecha_fin,
                "empleados": empleados,
                "turnos": turnos,
                "disponibilidades": [],
                "preferencias": [],
                "permisos_aprobados": [],
                "requerimientos": [],
                "descanso_minimo_horas": 12,
            }
            raise HorarioIaServiceError(
                "No existen requerimientos globales activos para el área seleccionada.",
                "NO_ACTIVE_REQUIREMENTS_FOR_AREA",
            )

        ids_empleados = [empleado.id_empleado for empleado in empleados]
        inicio = perf_counter()
        disponibilidades = Disponibilidad.query.filter(
            Disponibilidad.id_empleado.in_(ids_empleados),
            Disponibilidad.fecha >= self.fecha_inicio,
            Disponibilidad.fecha <= self.fecha_fin,
        ).all()
        self._registrar_tiempo("carga_disponibilidades_ms", inicio)
        inicio = perf_counter()
        preferencias = PreferenciaTurno.query.filter(
            PreferenciaTurno.activo.is_(True),
            PreferenciaTurno.id_empleado.in_(ids_empleados),
        ).all()
        self._registrar_tiempo("carga_preferencias_ms", inicio)
        inicio = perf_counter()
        permisos_aprobados = SolicitudPermiso.query.filter(
            SolicitudPermiso.estado == "APROBADO",
            SolicitudPermiso.id_empleado.in_(ids_empleados),
            SolicitudPermiso.fecha_inicio <= self.fecha_fin,
            SolicitudPermiso.fecha_fin >= self.fecha_inicio,
        ).all()
        self._registrar_tiempo("carga_permisos_ms", inicio)

        self.datos = {
            "fecha_inicio": self.fecha_inicio,
            "fecha_fin": self.fecha_fin,
            "empleados": empleados,
            "turnos": turnos,
            "disponibilidades": disponibilidades,
            "preferencias": preferencias,
            "permisos_aprobados": permisos_aprobados,
            "requerimientos": requerimientos,
            "requerimientos_globales": requerimientos_globales,
            "requerimientos_fecha": requerimientos_fecha,
            "descanso_minimo_horas": 12,
        }
        inicio = perf_counter()
        self._construir_indices()
        self._registrar_tiempo("precalculo_indices_ms", inicio)
        self.tiempos["carga_datos_total_ms"] = self._elapsed_ms(inicio_total)
        return self.datos

    def _expandir_requerimientos_globales(self, requerimientos):
        expandidos = []
        dias = [
            self.fecha_inicio + timedelta(days=offset)
            for offset in range((self.fecha_fin - self.fecha_inicio).days + 1)
        ]
        for requerimiento in requerimientos:
            dia_semana = obtener_valor(requerimiento, "dia_semana")
            for fecha in dias:
                if dia_semana and fecha.isoweekday() != int(dia_semana):
                    continue
                expandidos.append(
                    {
                        "id_requerimiento": self._id_requerimiento_expandido(
                            requerimiento,
                            fecha,
                        ),
                        "id_requerimiento_origen": obtener_valor(
                            requerimiento,
                            "id_requerimiento",
                        ),
                        "fecha": fecha,
                        "id_turno": obtener_valor(requerimiento, "id_turno"),
                        "id_cargo": obtener_valor(requerimiento, "id_cargo"),
                        "id_area": obtener_valor(requerimiento, "id_area"),
                        "cantidad_requerida": obtener_valor(
                            requerimiento,
                            "cantidad_requerida",
                        ),
                        "tipo_requerimiento": "GLOBAL",
                        "dia_semana": dia_semana,
                        "turno": getattr(requerimiento, "turno", None),
                        "cargo": getattr(requerimiento, "cargo", None),
                        "area": getattr(requerimiento, "area", None),
                    }
                )
        return expandidos

    @staticmethod
    def _id_requerimiento_expandido(requerimiento, fecha):
        base_id = int(obtener_valor(requerimiento, "id_requerimiento") or 0)
        return int(f"{fecha.strftime('%Y%m%d')}{base_id:06d}")

    def _registrar_tiempo(self, nombre, inicio):
        self.tiempos[nombre] = self._elapsed_ms(inicio)

    def _construir_indices(self):
        turnos_por_id = {
            obtener_valor(turno, "id_turno"): turno
            for turno in self.datos.get("turnos", []) or []
        }
        empleados_por_id = {
            obtener_valor(empleado, "id_empleado"): empleado
            for empleado in self.datos.get("empleados", []) or []
        }
        empleados_por_area_cargo = defaultdict(list)
        for empleado in self.datos.get("empleados", []) or []:
            empleados_por_area_cargo[
                (
                    obtener_valor(empleado, "id_area"),
                    obtener_valor(empleado, "id_cargo"),
                )
            ].append(empleado)

        disponibilidad_bloqueada = set()
        for disponibilidad in self.datos.get("disponibilidades", []) or []:
            if obtener_valor(disponibilidad, "disponible", True):
                continue
            disponibilidad_bloqueada.add(
                (
                    obtener_valor(disponibilidad, "id_empleado"),
                    normalizar_fecha(obtener_valor(disponibilidad, "fecha")),
                    obtener_valor(disponibilidad, "id_turno"),
                )
            )

        permisos_por_empleado = defaultdict(list)
        for permiso in self.datos.get("permisos_aprobados", []) or []:
            permisos_por_empleado[obtener_valor(permiso, "id_empleado")].append(
                (
                    normalizar_fecha(obtener_valor(permiso, "fecha_inicio")),
                    normalizar_fecha(obtener_valor(permiso, "fecha_fin")),
                )
            )

        preferencias_por_empleado_turno = {}
        for preferencia in self.datos.get("preferencias", []) or []:
            preferencias_por_empleado_turno[
                (
                    obtener_valor(preferencia, "id_empleado"),
                    obtener_valor(preferencia, "id_turno"),
                )
            ] = preferencia

        requerimientos = list(self.datos.get("requerimientos", []) or [])
        candidatos_por_requerimiento = {}
        for requerimiento in requerimientos:
            candidatos = self._candidatos_base_para(
                requerimiento,
                empleados_por_area_cargo,
                disponibilidad_bloqueada,
                permisos_por_empleado,
                turnos_por_id,
            )
            candidatos_por_requerimiento[
                obtener_valor(requerimiento, "id_requerimiento")
            ] = candidatos

        requerimientos_ordenados = sorted(
            requerimientos,
            key=lambda req: (
                len(candidatos_por_requerimiento.get(
                    obtener_valor(req, "id_requerimiento"),
                    [],
                )),
                normalizar_fecha(obtener_valor(req, "fecha")),
                obtener_valor(req, "id_turno"),
                -int(obtener_valor(req, "cantidad_requerida", 0) or 0),
            ),
        )
        self.indices = {
            "turnos_por_id": turnos_por_id,
            "empleados_por_id": empleados_por_id,
            "empleados_por_area_cargo": dict(empleados_por_area_cargo),
            "disponibilidad_bloqueada": disponibilidad_bloqueada,
            "permisos_por_empleado": dict(permisos_por_empleado),
            "preferencias_por_empleado_turno": preferencias_por_empleado_turno,
            "candidatos_por_requerimiento": candidatos_por_requerimiento,
            "requerimientos_ordenados": requerimientos_ordenados,
        }
        self.advertencias = self._advertencias_capacidad()

    def _candidatos_base_para(
        self,
        requerimiento,
        empleados_por_area_cargo,
        disponibilidad_bloqueada,
        permisos_por_empleado,
        turnos_por_id,
    ):
        id_turno = obtener_valor(requerimiento, "id_turno")
        if id_turno not in turnos_por_id:
            return []
        fecha = normalizar_fecha(obtener_valor(requerimiento, "fecha"))
        id_area = obtener_valor(requerimiento, "id_area")
        id_cargo = obtener_valor(requerimiento, "id_cargo")
        candidatos = empleados_por_area_cargo.get((id_area, id_cargo), [])
        elegibles = []
        for empleado in candidatos:
            if not obtener_valor(empleado, "activo", False):
                continue
            id_empleado = obtener_valor(empleado, "id_empleado")
            if (id_empleado, fecha, id_turno) in disponibilidad_bloqueada:
                continue
            if any(
                inicio <= fecha <= fin
                for inicio, fin in permisos_por_empleado.get(id_empleado, [])
            ):
                continue
            elegibles.append(empleado)
        return elegibles

    def _advertencias_capacidad(self):
        demanda = defaultdict(float)
        capacidad = defaultdict(float)
        turnos = self.indices.get("turnos_por_id", {})
        for empleado in self.datos.get("empleados", []) or []:
            key = (
                obtener_valor(empleado, "id_area"),
                obtener_valor(empleado, "id_cargo"),
            )
            capacidad[key] += float(obtener_valor(empleado, "horas_contratadas", 0) or 0)
        for requerimiento in self.datos.get("requerimientos", []) or []:
            turno = turnos.get(obtener_valor(requerimiento, "id_turno"))
            key = (
                obtener_valor(requerimiento, "id_area"),
                obtener_valor(requerimiento, "id_cargo"),
            )
            demanda[key] += float(obtener_valor(turno, "duracion_horas", 0) or 0) * int(
                obtener_valor(requerimiento, "cantidad_requerida", 0) or 0
            )
        advertencias = []
        for key, horas_requeridas in demanda.items():
            horas_disponibles = capacidad.get(key, 0.0)
            if horas_requeridas > horas_disponibles:
                advertencias.append(
                    {
                        "id_area": key[0],
                        "id_cargo": key[1],
                        "horas_disponibles": round(horas_disponibles, 2),
                        "horas_requeridas": round(horas_requeridas, 2),
                        "deficit_horas": round(horas_requeridas - horas_disponibles, 2),
                        "mensaje": "La demanda supera la capacidad disponible para esta área y semana. La generación puede quedar parcial.",
                    }
                )
        return advertencias

    def generar_poblacion_inicial(self):
        self._asegurar_datos()
        inicio = perf_counter()
        poblacion = [self._generar_candidato_greedy()]
        while len(poblacion) < self.tamano_poblacion:
            poblacion.append(self._generar_candidato_aleatorio())
        self._registrar_tiempo("poblacion_inicial_ms", inicio)
        return poblacion

    def evaluar_poblacion(self, poblacion):
        inicio = perf_counter()
        evaluada = []
        for candidato in poblacion:
            evaluacion = evaluar_horario(candidato, self.datos)
            evaluada.append((candidato, evaluacion))
        self.tiempos["evaluacion_fitness_ms"] = (
            self.tiempos.get("evaluacion_fitness_ms", 0)
            + self._elapsed_ms(inicio)
        )
        return sorted(evaluada, key=lambda item: item[1]["fitness"])

    def seleccionar_padres(self, poblacion_evaluada):
        cantidad = min(3, len(poblacion_evaluada))
        torneo = self.random.sample(poblacion_evaluada, cantidad)
        return min(torneo, key=lambda item: item[1]["fitness"])[0]

    def cruzar(self, padre_a, padre_b):
        if not padre_a:
            return [dict(item) for item in padre_b]
        if not padre_b:
            return [dict(item) for item in padre_a]
        corte_a = self.random.randint(0, len(padre_a))
        corte_b = self.random.randint(0, len(padre_b))
        hijo = [dict(item) for item in padre_a[:corte_a] + padre_b[corte_b:]]
        return self.reparar_candidato(hijo)

    def mutar(self, candidato):
        mutado = [dict(item) for item in candidato]
        if self.random.random() > self.probabilidad_mutacion:
            return mutado

        requerimiento = self.random.choice(self.datos["requerimientos"])
        id_requerimiento = obtener_valor(requerimiento, "id_requerimiento")
        indices = [
            indice
            for indice, asignacion in enumerate(mutado)
            if obtener_valor(asignacion, "id_requerimiento") == id_requerimiento
        ]
        candidatos = self._candidatos_para(requerimiento)
        if indices and self.random.random() < 0.5:
            del mutado[self.random.choice(indices)]
        elif candidatos:
            mutado.append(
                self._crear_asignacion(requerimiento, self.random.choice(candidatos))
            )
        return self.reparar_candidato(mutado)

    def reparar_candidato(self, candidato):
        """Elimina genes incompatibles y rellena cupos cuando hay elegibles."""

        inicio = perf_counter()
        reparado = []
        estado = self._estado_asignacion_vacio()
        requerimientos_por_id = {
            obtener_valor(r, "id_requerimiento"): r
            for r in self.datos["requerimientos"]
        }
        empleados_por_id = {
            obtener_valor(e, "id_empleado"): e for e in self.datos["empleados"]
        }

        for asignacion in candidato:
            requerimiento = requerimientos_por_id.get(
                obtener_valor(asignacion, "id_requerimiento")
            )
            empleado = empleados_por_id.get(obtener_valor(asignacion, "id_empleado"))
            if requerimiento is None or empleado is None:
                continue
            if not self._empleado_elegible(empleado, requerimiento):
                continue
            if self._cantidad_para_requerimiento(reparado, requerimiento) >= int(
                obtener_valor(requerimiento, "cantidad_requerida", 0)
            ):
                continue
            copia = self._crear_asignacion(requerimiento, empleado)
            if self._puede_asignar_fast(copia, estado):
                reparado.append(copia)
                self._registrar_asignacion_en_estado(copia, estado)

        for requerimiento in self.indices.get("requerimientos_ordenados", self.datos["requerimientos"]):
            candidatos = self._candidatos_para(requerimiento)
            self.random.shuffle(candidatos)
            for empleado in candidatos:
                if self._cantidad_para_requerimiento(reparado, requerimiento) >= int(
                    obtener_valor(requerimiento, "cantidad_requerida", 0)
                ):
                    break
                asignacion = self._crear_asignacion(requerimiento, empleado)
                if self._puede_asignar_fast(asignacion, estado):
                    reparado.append(asignacion)
                    self._registrar_asignacion_en_estado(asignacion, estado)
        self.tiempos["reparacion_candidatos_ms"] = (
            self.tiempos.get("reparacion_candidatos_ms", 0)
            + self._elapsed_ms(inicio)
        )
        return reparado

    def ejecutar(self):
        inicio_total = perf_counter()
        if self.datos is None:
            self.cargar_datos()
        existente = self._horario_bloqueante(
            self.id_area, self.fecha_inicio, self.fecha_fin
        )
        if self.guardar_resultado and existente:
            raise HorarioIaServiceError(
                "Ya existe un horario para esta área y semana. Ver horario existente o eliminarlo para generar uno nuevo.",
                "SCHEDULE_ALREADY_EXISTS_FOR_AREA_WEEK",
                409,
                data={"id_horario": existente.id_horario, "horario": existente.to_dict()},
            )
        poblacion = self.evaluar_poblacion(self.generar_poblacion_inicial())
        mejor_candidato, mejor_evaluacion = poblacion[0]
        mejor_fitness = mejor_evaluacion["fitness"]
        generaciones_sin_mejora = 0
        self.generaciones_ejecutadas = 0

        inicio_evolucion = perf_counter()
        for generacion in range(self.generaciones):
            if perf_counter() - inicio_total >= self.max_runtime_seconds:
                self.tiempo_limite_alcanzado = True
                break
            if self._solucion_completa(mejor_evaluacion):
                self.early_stop = True
                break
            if generaciones_sin_mejora >= self.early_stop_generations:
                self.early_stop = True
                break
            nueva_poblacion = [
                [dict(item) for item in candidato]
                for candidato, _ in poblacion[: self.elite_size]
            ]
            while len(nueva_poblacion) < self.tamano_poblacion:
                if perf_counter() - inicio_total >= self.max_runtime_seconds:
                    self.tiempo_limite_alcanzado = True
                    break
                padre_a = self.seleccionar_padres(poblacion)
                padre_b = self.seleccionar_padres(poblacion)
                hijo = self.mutar(self.cruzar(padre_a, padre_b))
                nueva_poblacion.append(hijo)
            poblacion = self.evaluar_poblacion(nueva_poblacion)
            self.generaciones_ejecutadas = generacion + 1
            candidato_actual, evaluacion_actual = poblacion[0]
            if evaluacion_actual["fitness"] < mejor_fitness:
                mejor_candidato = candidato_actual
                mejor_evaluacion = evaluacion_actual
                mejor_fitness = evaluacion_actual["fitness"]
                generaciones_sin_mejora = 0
            else:
                generaciones_sin_mejora += 1
        self._registrar_tiempo("evolucion_ms", inicio_evolucion)

        respuesta = self._formatear_respuesta(mejor_candidato, mejor_evaluacion)
        respuesta["estado"] = self._estado_respuesta(respuesta)
        respuesta["mensaje"] = self._mensaje_respuesta(respuesta)
        respuesta["tiempos"] = {
            **self.tiempos,
            "generacion_total_ms": self._elapsed_ms(inicio_total),
        }
        respuesta["parametros_ejecucion"] = {
            "tamano_poblacion": self.tamano_poblacion,
            "generaciones_configuradas": self.generaciones,
            "generaciones_ejecutadas": self.generaciones_ejecutadas,
            "probabilidad_mutacion": self.probabilidad_mutacion,
            "elite_size": self.elite_size,
            "max_runtime_seconds": self.max_runtime_seconds,
            "early_stop_generations": self.early_stop_generations,
            "early_stop": self.early_stop,
            "tiempo_limite_alcanzado": self.tiempo_limite_alcanzado,
        }
        if self.advertencias:
            respuesta["advertencia_capacidad"] = self.advertencias[0]["mensaje"]
            respuesta["advertencias_capacidad"] = self.advertencias
        if existente:
            respuesta["advertencia"] = (
                "Ya existe un horario para esta área y semana. Puedes verlo o eliminarlo antes de guardar otro."
            )
            respuesta["horario_existente"] = existente.to_dict()
        if self.guardar_resultado:
            respuesta["id_horario"] = self._guardar_resultado(
                mejor_candidato,
                mejor_evaluacion,
                respuesta,
            )
            respuesta["guardado"] = True
        else:
            respuesta["guardado"] = False
        return respuesta

    def _solucion_completa(self, evaluacion):
        restricciones = evaluacion["restricciones"]
        return (
            restricciones["cubrir_requerimientos_por_cargo"].get("valido", False)
            and restricciones["empleado_activo"].get("valido", False)
            and restricciones["turno_activo"].get("valido", False)
            and restricciones["empleado_compatible_con_requerimiento"].get("valido", False)
            and restricciones["no_solapamiento_turnos"].get("valido", False)
            and restricciones["no_doble_turno_mismo_dia"].get("valido", False)
            and restricciones["respetar_disponibilidad"].get("valido", False)
            and restricciones["respetar_permisos_aprobados"].get("valido", False)
            and restricciones["no_exceder_horas_maximas"].get("valido", False)
            and restricciones["validar_descanso_minimo"].get("valido", False)
        )

    def _estado_respuesta(self, respuesta):
        metricas = respuesta.get("metricas") or {}
        if self.tiempo_limite_alcanzado:
            return "PARCIAL_TIEMPO_LIMITE"
        if (
            float(metricas.get("cobertura_porcentaje") or 0) >= 100
            and metricas.get("restricciones_duras_cumplidas")
        ):
            return "COMPLETA"
        return "PARCIAL"

    def _mensaje_respuesta(self, respuesta):
        estado = respuesta.get("estado")
        cobertura = (respuesta.get("metricas") or {}).get("cobertura_porcentaje")
        if estado == "PARCIAL_TIEMPO_LIMITE":
            return "Se alcanzó el tiempo máximo. Se devuelve la mejor propuesta encontrada."
        if estado == "COMPLETA":
            return "Horario generado con cobertura completa."
        return f"Se generó la mejor propuesta encontrada con cobertura {cobertura}%."

    def guardar_propuesta(self, data):
        self.cargar_datos()
        existente = self._horario_bloqueante(
            self.id_area, self.fecha_inicio, self.fecha_fin
        )
        if existente:
            raise HorarioIaServiceError(
                "Ya existe un horario para esta área y semana. Ver horario existente o eliminarlo para generar uno nuevo.",
                "SCHEDULE_ALREADY_EXISTS_FOR_AREA_WEEK",
                409,
                data={"id_horario": existente.id_horario, "horario": existente.to_dict()},
            )
        candidato = self._candidato_desde_propuesta(data.get("asignaciones"))
        evaluacion = evaluar_horario(candidato, self.datos)
        respuesta = self._formatear_respuesta(candidato, evaluacion)
        respuesta["estado"] = self._estado_respuesta(respuesta)
        respuesta["mensaje"] = "Propuesta IA guardada como borrador."
        respuesta["id_horario"] = self._guardar_resultado(
            candidato,
            evaluacion,
            respuesta,
        )
        respuesta["guardado"] = True
        return respuesta

    def _candidato_desde_propuesta(self, asignaciones):
        if not isinstance(asignaciones, list):
            raise HorarioIaServiceError(
                "Las asignaciones deben enviarse como lista",
                "INVALID_ASSIGNMENTS",
            )
        empleados = {
            obtener_valor(empleado, "id_empleado"): empleado
            for empleado in self.datos.get("empleados", [])
        }
        requerimientos = {
            obtener_valor(req, "id_requerimiento"): req
            for req in self.datos.get("requerimientos", [])
        }
        requerimientos_por_clave = {
            (
                normalizar_fecha(obtener_valor(req, "fecha")),
                obtener_valor(req, "id_turno"),
                obtener_valor(req, "id_cargo"),
                obtener_valor(req, "id_area"),
            ): req
            for req in self.datos.get("requerimientos", [])
        }
        candidato = []
        for item in asignaciones:
            if not isinstance(item, dict):
                raise HorarioIaServiceError(
                    "Cada asignación debe ser un objeto",
                    "INVALID_ASSIGNMENTS",
                )
            id_empleado = self._entero_opcional(item.get("id_empleado"))
            id_turno = self._entero_opcional(item.get("id_turno"))
            id_cargo = self._entero_opcional(item.get("id_cargo"))
            id_area = self._entero_opcional(item.get("id_area"))
            fecha = self._parsear_fecha(item.get("fecha"), "fecha")
            id_requerimiento = self._entero_opcional(item.get("id_requerimiento"))
            requerimiento = requerimientos.get(id_requerimiento)
            if requerimiento is None:
                requerimiento = requerimientos_por_clave.get(
                    (fecha, id_turno, id_cargo, id_area)
                )
            empleado = empleados.get(id_empleado)
            if empleado is None or requerimiento is None:
                raise HorarioIaServiceError(
                    "La propuesta contiene asignaciones que ya no son válidas.",
                    "INVALID_ASSIGNMENTS",
                    400,
                )
            candidato.append(self._crear_asignacion(requerimiento, empleado))
        return candidato

    def _generar_candidato_greedy(self, aleatorio=False):
        asignaciones = []
        estado = self._estado_asignacion_vacio()
        requerimientos = list(
            self.indices.get("requerimientos_ordenados")
            or self.datos["requerimientos"]
        )
        if aleatorio:
            self.random.shuffle(requerimientos)
        for requerimiento in requerimientos:
            candidatos = self._ordenar_candidatos(requerimiento, estado, aleatorio)
            for empleado in candidatos:
                if self._cantidad_para_requerimiento(asignaciones, requerimiento) >= int(
                    obtener_valor(requerimiento, "cantidad_requerida", 0)
                ):
                    break
                asignacion = self._crear_asignacion(requerimiento, empleado)
                if self._puede_asignar_fast(asignacion, estado):
                    asignaciones.append(asignacion)
                    self._registrar_asignacion_en_estado(asignacion, estado)
        return asignaciones

    def _generar_candidato_aleatorio(self):
        return self._generar_candidato_greedy(aleatorio=True)

    def _candidatos_para(self, requerimiento):
        id_requerimiento = obtener_valor(requerimiento, "id_requerimiento")
        if self.indices:
            return list(
                self.indices.get("candidatos_por_requerimiento", {}).get(
                    id_requerimiento,
                    [],
                )
            )
        return [
            empleado
            for empleado in self.datos["empleados"]
            if self._empleado_elegible(empleado, requerimiento)
        ]

    def _ordenar_candidatos(self, requerimiento, estado, aleatorio=False):
        candidatos = self._candidatos_para(requerimiento)
        if aleatorio:
            self.random.shuffle(candidatos)
        id_turno = obtener_valor(requerimiento, "id_turno")
        fecha = normalizar_fecha(obtener_valor(requerimiento, "fecha"))
        preferencias = self.indices.get("preferencias_por_empleado_turno", {})
        es_noche = self._es_turno_nocturno(id_turno)
        es_fin_semana = fecha.isoweekday() >= 6

        def score(empleado):
            id_empleado = obtener_valor(empleado, "id_empleado")
            preferencia = preferencias.get((id_empleado, id_turno))
            preferencia_score = 0
            if obtener_valor(preferencia, "tipo_preferencia") == "PREFERIDO":
                preferencia_score = -int(obtener_valor(preferencia, "peso", 1) or 1)
            elif obtener_valor(preferencia, "tipo_preferencia") == "EVITAR":
                preferencia_score = int(obtener_valor(preferencia, "peso", 1) or 1)
            return (
                estado["horas_por_empleado"].get(id_empleado, 0.0),
                estado["noches_por_empleado"].get(id_empleado, 0) if es_noche else 0,
                estado["fines_semana_por_empleado"].get(id_empleado, 0) if es_fin_semana else 0,
                preferencia_score,
                self.random.random() if aleatorio else 0,
                id_empleado,
            )

        return sorted(candidatos, key=score)

    def _estado_asignacion_vacio(self):
        return {
            "horas_por_empleado": defaultdict(float),
            "fechas_por_empleado": set(),
            "intervalos_por_empleado": defaultdict(list),
            "noches_por_empleado": defaultdict(int),
            "fines_semana_por_empleado": defaultdict(int),
        }

    def _turno_intervalo_asignacion(self, asignacion):
        fecha = normalizar_fecha(obtener_valor(asignacion, "fecha"))
        turno = self.indices.get("turnos_por_id", {}).get(
            obtener_valor(asignacion, "id_turno")
        )
        if turno is None:
            return None, None
        inicio = datetime.combine(fecha, obtener_valor(turno, "hora_inicio"))
        fin = datetime.combine(fecha, obtener_valor(turno, "hora_fin"))
        if obtener_valor(turno, "cruza_medianoche", False) or fin <= inicio:
            fin += timedelta(days=1)
        return inicio, fin

    def _puede_asignar_fast(self, asignacion, estado):
        id_empleado = obtener_valor(asignacion, "id_empleado")
        id_turno = obtener_valor(asignacion, "id_turno")
        fecha = normalizar_fecha(obtener_valor(asignacion, "fecha"))
        empleado = self.indices.get("empleados_por_id", {}).get(id_empleado)
        turno = self.indices.get("turnos_por_id", {}).get(id_turno)
        if empleado is None or turno is None:
            return False
        if (id_empleado, fecha) in estado["fechas_por_empleado"]:
            return False
        if (
            id_empleado,
            fecha,
            id_turno,
        ) in self.indices.get("disponibilidad_bloqueada", set()):
            return False
        if any(
            inicio <= fecha <= fin
            for inicio, fin in self.indices.get("permisos_por_empleado", {}).get(
                id_empleado,
                [],
            )
        ):
            return False
        duracion = float(obtener_valor(turno, "duracion_horas", 0) or 0)
        maximas = float(obtener_valor(empleado, "horas_maximas_semana", 0) or 0)
        if maximas and estado["horas_por_empleado"].get(id_empleado, 0.0) + duracion > maximas:
            return False
        inicio, fin = self._turno_intervalo_asignacion(asignacion)
        if inicio is None:
            return False
        descanso_minimo = float(self.datos.get("descanso_minimo_horas", 12))
        for existente_inicio, existente_fin in estado["intervalos_por_empleado"].get(
            id_empleado,
            [],
        ):
            if inicio < existente_fin and existente_inicio < fin:
                return False
            descanso_antes = (inicio - existente_fin).total_seconds() / 3600
            descanso_despues = (existente_inicio - fin).total_seconds() / 3600
            if 0 <= descanso_antes < descanso_minimo:
                return False
            if 0 <= descanso_despues < descanso_minimo:
                return False
        return True

    def _registrar_asignacion_en_estado(self, asignacion, estado):
        id_empleado = obtener_valor(asignacion, "id_empleado")
        id_turno = obtener_valor(asignacion, "id_turno")
        fecha = normalizar_fecha(obtener_valor(asignacion, "fecha"))
        turno = self.indices.get("turnos_por_id", {}).get(id_turno)
        inicio, fin = self._turno_intervalo_asignacion(asignacion)
        estado["fechas_por_empleado"].add((id_empleado, fecha))
        estado["intervalos_por_empleado"][id_empleado].append((inicio, fin))
        estado["horas_por_empleado"][id_empleado] += float(
            obtener_valor(turno, "duracion_horas", 0) or 0
        )
        if self._es_turno_nocturno(id_turno):
            estado["noches_por_empleado"][id_empleado] += 1
        if fecha.isoweekday() >= 6:
            estado["fines_semana_por_empleado"][id_empleado] += 1

    def _es_turno_nocturno(self, id_turno):
        turno = self.indices.get("turnos_por_id", {}).get(id_turno)
        if turno is None:
            return False
        nombre = str(obtener_valor(turno, "nombre", "") or "").lower()
        inicio = obtener_valor(turno, "hora_inicio", None)
        return (
            "noche" in nombre
            or bool(obtener_valor(turno, "cruza_medianoche", False))
            or (hasattr(inicio, "hour") and inicio.hour >= 18)
        )


    def _empleado_elegible(self, empleado, requerimiento):
        turnos_activos = {
            obtener_valor(turno, "id_turno") for turno in self.datos["turnos"]
        }
        if obtener_valor(requerimiento, "id_turno") not in turnos_activos:
            return False
        if not obtener_valor(empleado, "activo", False):
            return False
        if obtener_valor(empleado, "id_cargo") != obtener_valor(
            requerimiento, "id_cargo"
        ):
            return False
        id_area_req = obtener_valor(requerimiento, "id_area")
        empleado_area = obtener_valor(empleado, "id_area")
        if id_area_req is not None and empleado_area is not None and empleado_area != id_area_req:
            return False
        asignacion = self._crear_asignacion(requerimiento, empleado)
        return self._disponible(asignacion) and self._sin_permiso_aprobado(asignacion)

    def _no_genera_conflicto(self, asignacion, existentes):
        estado = self._estado_asignacion_vacio()
        for existente in existentes:
            if not self._puede_asignar_fast(existente, estado):
                return False
            self._registrar_asignacion_en_estado(existente, estado)
        return self._puede_asignar_fast(asignacion, estado)

    def _disponible(self, asignacion):
        for disponibilidad in self.datos.get("disponibilidades", []):
            if (
                obtener_valor(disponibilidad, "id_empleado")
                == obtener_valor(asignacion, "id_empleado")
                and normalizar_fecha(obtener_valor(disponibilidad, "fecha"))
                == normalizar_fecha(obtener_valor(asignacion, "fecha"))
                and obtener_valor(disponibilidad, "id_turno")
                == obtener_valor(asignacion, "id_turno")
            ):
                return bool(obtener_valor(disponibilidad, "disponible", True))
        return True

    def _sin_permiso_aprobado(self, asignacion):
        fecha = normalizar_fecha(obtener_valor(asignacion, "fecha"))
        id_empleado = obtener_valor(asignacion, "id_empleado")
        for permiso in self.datos.get("permisos_aprobados", []):
            if obtener_valor(permiso, "id_empleado") != id_empleado:
                continue
            if (
                normalizar_fecha(obtener_valor(permiso, "fecha_inicio"))
                <= fecha
                <= normalizar_fecha(obtener_valor(permiso, "fecha_fin"))
            ):
                return False
        return True

    def _formatear_respuesta(self, candidato, evaluacion):
        turnos = {
            obtener_valor(turno, "id_turno"): turno
            for turno in self.datos.get("turnos", [])
        }
        empleados = {
            obtener_valor(empleado, "id_empleado"): empleado
            for empleado in self.datos.get("empleados", [])
        }
        asignaciones = []
        for asignacion in sorted(
            candidato,
            key=lambda item: (
                obtener_valor(item, "fecha"),
                obtener_valor(item, "id_turno"),
                obtener_valor(item, "id_empleado"),
            ),
        ):
            empleado = empleados.get(obtener_valor(asignacion, "id_empleado"))
            turno = turnos.get(obtener_valor(asignacion, "id_turno"))
            asignaciones.append(
                {
                    "id_empleado": obtener_valor(asignacion, "id_empleado"),
                    "empleado": self._nombre_empleado(empleado),
                    "id_turno": obtener_valor(asignacion, "id_turno"),
                    "turno": obtener_valor(turno, "nombre"),
                    "id_cargo": obtener_valor(asignacion, "id_cargo"),
                    "id_area": obtener_valor(asignacion, "id_area"),
                    "id_requerimiento": obtener_valor(
                        asignacion,
                        "id_requerimiento",
                    ),
                    "area": self.area.nombre,
                    "fecha": obtener_valor(asignacion, "fecha"),
                    "hora_inicio": self._hora_iso(obtener_valor(turno, "hora_inicio")),
                    "hora_fin": self._hora_iso(obtener_valor(turno, "hora_fin")),
                    "estado": "propuesto",
                }
            )

        conflictos = self._formatear_conflictos(evaluacion)
        metricas = self._calcular_metricas(candidato, evaluacion, conflictos)
        return {
            "periodo": {
                "fecha_inicio": self.fecha_inicio.isoformat(),
                "fecha_fin": self.fecha_fin.isoformat(),
            },
            "fecha_inicio": self.fecha_inicio.isoformat(),
            "fecha_fin": self.fecha_fin.isoformat(),
            "id_area": self.id_area,
            "area_nombre": self.area.nombre,
            "semana": self._semana_iso(self.fecha_inicio),
            "metricas": metricas,
            "asignaciones": asignaciones,
            "conflictos": conflictos,
        }

    def _calcular_metricas(self, candidato, evaluacion, conflictos):
        restricciones = evaluacion["restricciones"]
        faltantes = restricciones["cubrir_requerimientos_por_cargo"].get(
            "faltantes", []
        )
        cupos_requeridos = sum(
            int(obtener_valor(r, "cantidad_requerida", 0) or 0)
            for r in self.datos.get("requerimientos", [])
        )
        cupos_faltantes = sum(item["faltantes"] for item in faltantes)
        cupos_cubiertos = max(0, cupos_requeridos - cupos_faltantes)
        cobertura = (
            round((cupos_cubiertos / cupos_requeridos) * 100, 2)
            if cupos_requeridos
            else 100.0
        )
        horas_por_empleado = self._horas_por_empleado(candidato)
        empleados_activos = len(self.datos.get("empleados", []) or [])
        horas_promedio = (
            round(sum(horas_por_empleado.values()) / empleados_activos, 2)
            if empleados_activos
            else 0
        )
        resumen = evaluacion.get("resumen", {})
        preferencias = restricciones["preferencias"]
        permisos = restricciones["respetar_permisos_aprobados"]
        hard_checks = (
            "empleado_activo",
            "turno_activo",
            "empleado_compatible_con_requerimiento",
            "no_solapamiento_turnos",
            "no_doble_turno_mismo_dia",
            "respetar_disponibilidad",
            "respetar_permisos_aprobados",
            "cubrir_requerimientos_por_cargo",
            "no_exceder_horas_maximas",
            "validar_descanso_minimo",
        )
        return {
            "fitness": evaluacion["fitness"],
            "cobertura_porcentaje": cobertura,
            "conflictos_total": len(conflictos),
            "horas_promedio": horas_promedio,
            "requerimientos_totales": len(self.datos.get("requerimientos", []) or []),
            "cupos_requeridos": cupos_requeridos,
            "cupos_cubiertos": cupos_cubiertos,
            "restricciones_duras_cumplidas": all(
                restricciones[name].get("valido", False) for name in hard_checks
            ),
            "restricciones_blandas_score": max(
                0,
                100 - int(resumen.get("preferencias_incumplidas", 0)) * 10,
            ),
            "balance_carga": resumen.get("desequilibrio_carga", 0),
            "desviacion_horas": resumen.get("desviacion_horas", 0),
            "distribucion_noches": resumen.get("distribucion_noches", {}),
            "empleados_sobrecargados": resumen.get("empleados_sobrecargados", []),
            "permisos_respetados": not permisos.get("conflictos")
            and not permisos.get("requerimientos_bloqueados"),
            "preferencias_respetadas": len(preferencias.get("respetadas", [])),
        }

    def _formatear_conflictos(self, evaluacion):
        restricciones = evaluacion["restricciones"]
        conflictos = []
        turnos = {
            obtener_valor(turno, "id_turno"): obtener_valor(turno, "nombre")
            for turno in self.datos.get("turnos", []) or []
        }
        cargos = {
            cargo.id_cargo: cargo.nombre
            for cargo in Cargo.query.filter(Cargo.activo.is_(True)).all()
        }
        areas = {
            area.id_area: area.nombre
            for area in Area.query.filter(Area.activo.is_(True)).all()
        }

        for item in restricciones["cubrir_requerimientos_por_cargo"].get("faltantes", []):
            detalle = dict(item)
            detalle["turno"] = turnos.get(item.get("id_turno"))
            detalle["cargo"] = cargos.get(item.get("id_cargo"))
            detalle["area"] = areas.get(item.get("id_area"))
            conflictos.append(
                {
                    "tipo": "turno_sin_cubrir",
                    "codigo": "REQUIREMENT_UNCOVERED",
                    "descripcion": "No se cubren todos los cupos requeridos para el turno",
                    "id_empleado": None,
                    "fecha": item["fecha"],
                    "severidad": "CRITICA",
                    "gravedad": "alta",
                    "detalle": detalle,
                }
            )
        for item in restricciones["turno_activo"].get("conflictos", []):
            conflictos.append(
                {
                    "tipo": "turno_inactivo",
                    "descripcion": "La asignacion usa un turno inexistente o inactivo",
                    "id_empleado": item.get("id_empleado"),
                    "fecha": item.get("fecha"),
                    "gravedad": "alta",
                    "detalle": item,
                }
            )
        for item in restricciones["empleado_activo"].get("conflictos", []):
            conflictos.append(
                {
                    "tipo": "empleado_inactivo",
                    "descripcion": "La asignacion usa un empleado inexistente o inactivo",
                    "id_empleado": item.get("id_empleado"),
                    "fecha": item.get("fecha"),
                    "gravedad": "alta",
                    "detalle": item,
                }
            )
        for item in restricciones["empleado_compatible_con_requerimiento"].get("conflictos", []):
            conflictos.append(
                {
                    "tipo": "cargo_incompatible",
                    "descripcion": "El empleado no cumple cargo o area del requerimiento",
                    "id_empleado": item.get("id_empleado"),
                    "fecha": item.get("fecha"),
                    "gravedad": "alta",
                    "detalle": item,
                }
            )
        for item in restricciones["no_solapamiento_turnos"].get("conflictos", []):
            conflictos.append(
                {
                    "tipo": "turnos_solapados",
                    "descripcion": "El empleado tiene turnos solapados",
                    "id_empleado": item.get("id_empleado"),
                    "fecha": item.get("fecha"),
                    "gravedad": "alta",
                    "detalle": item,
                }
            )
        for item in restricciones["no_doble_turno_mismo_dia"].get("conflictos", []):
            conflictos.append(
                {
                    "tipo": "doble_turno_mismo_dia",
                    "descripcion": "El empleado tiene mas de un turno en la misma fecha",
                    "id_empleado": item.get("id_empleado"),
                    "fecha": item.get("fecha"),
                    "gravedad": "alta",
                    "detalle": item,
                }
            )
        for item in restricciones["respetar_disponibilidad"].get("conflictos", []):
            conflictos.append(
                {
                    "tipo": "restriccion_disponibilidad_administrativa",
                    "descripcion": "El empleado tiene una restriccion administrativa que impide asignarlo a ese turno",
                    "id_empleado": item.get("id_empleado"),
                    "fecha": item.get("fecha"),
                    "severidad": "CRITICA",
                    "gravedad": "alta",
                    "detalle": item,
                }
            )
        permisos = restricciones["respetar_permisos_aprobados"]
        for item in permisos.get("conflictos", []):
            conflictos.append(
                {
                    "tipo": "PERMISO_APROBADO_CONFLICT",
                    "descripcion": "Empleado con permiso aprobado asignado en fecha no disponible.",
                    "mensaje": "Empleado con permiso aprobado asignado en fecha no disponible.",
                    "severidad": "CRITICA",
                    "id_empleado": item.get("id_empleado"),
                    "fecha": item.get("fecha"),
                    "gravedad": "alta",
                    "detalle": item,
                }
            )
        for item in permisos.get("requerimientos_bloqueados", []):
            conflictos.append(
                {
                    "tipo": "PERMISO_APROBADO_CONFLICT",
                    "descripcion": "Empleado con permiso aprobado asignado en fecha no disponible.",
                    "mensaje": "Empleado con permiso aprobado asignado en fecha no disponible.",
                    "severidad": "CRITICA",
                    "id_empleado": None,
                    "fecha": item.get("fecha"),
                    "gravedad": "alta",
                    "detalle": item,
                }
            )
        for item in restricciones["no_exceder_horas_maximas"].get("excesos", []):
            conflictos.append(
                {
                    "tipo": "exceso_horas_semanales",
                    "descripcion": "El empleado supera sus horas maximas semanales",
                    "id_empleado": item.get("id_empleado"),
                    "fecha": None,
                    "gravedad": "alta",
                    "detalle": item,
                }
            )
        for item in restricciones["validar_descanso_minimo"].get("conflictos", []):
            conflictos.append(
                {
                    "tipo": "descanso_insuficiente",
                    "descripcion": "El empleado no cumple el descanso minimo entre turnos",
                    "id_empleado": item.get("id_empleado"),
                    "fecha": item.get("fecha_siguiente"),
                    "gravedad": "media",
                    "detalle": item,
                }
            )
        for item in restricciones["preferencias"].get("incumplidas", []):
            conflictos.append(
                {
                    "tipo": "preferencia_ignorada",
                    "descripcion": "El empleado fue asignado a un turno que prefiere evitar",
                    "id_empleado": item.get("id_empleado"),
                    "fecha": None,
                    "gravedad": "baja",
                    "detalle": item,
                }
            )
        return conflictos

    def _guardar_resultado(self, candidato, evaluacion, respuesta):
        nombre = self.nombre or (
            "Propuesta IA "
            f"{self.fecha_inicio.isoformat()} a {self.fecha_fin.isoformat()}"
        )
        ahora = utc_now()
        horario = Horario(
            nombre=nombre,
            fecha_inicio=self.fecha_inicio,
            fecha_fin=self.fecha_fin,
            id_area=self.id_area,
            estado="GENERADO",
            fitness_score=evaluacion["fitness"],
            penalizaciones=json.dumps(
                {
                    "metricas": respuesta["metricas"],
                    "conflictos": respuesta["conflictos"],
                    "componentes": evaluacion["componentes"],
                },
                ensure_ascii=False,
                sort_keys=True,
            ),
            activo=True,
            creado_por=self.actor_id,
            actualizado_por=self.actor_id,
            fecha_creacion=ahora,
            fecha_actualizacion=ahora,
        )
        db.session.add(horario)
        try:
            db.session.flush()
            detalles = [
                HorarioDetalle(
                        id_horario=horario.id_horario,
                        fecha=normalizar_fecha(obtener_valor(asignacion, "fecha")),
                        id_turno=obtener_valor(asignacion, "id_turno"),
                        id_empleado=obtener_valor(asignacion, "id_empleado"),
                        id_cargo=obtener_valor(asignacion, "id_cargo"),
                        id_area=obtener_valor(asignacion, "id_area"),
                        creado_por=self.actor_id,
                        actualizado_por=self.actor_id,
                        fecha_creacion=ahora,
                        fecha_actualizacion=ahora,
                    )
                for asignacion in candidato
            ]
            if detalles:
                db.session.bulk_save_objects(detalles)
            db.session.commit()
        except (SQLAlchemyError, ValueError) as exc:
            db.session.rollback()
            raise HorarioIaServiceError(
                "No fue posible guardar el horario generado",
                "DATABASE_ERROR",
                500,
            ) from exc
        return horario.id_horario

    def _horas_por_empleado(self, candidato):
        turnos = {
            obtener_valor(turno, "id_turno"): turno
            for turno in self.datos.get("turnos", [])
        }
        horas = {}
        for asignacion in candidato:
            id_empleado = obtener_valor(asignacion, "id_empleado")
            turno = turnos.get(obtener_valor(asignacion, "id_turno"))
            horas[id_empleado] = horas.get(id_empleado, 0.0) + float(
                obtener_valor(turno, "duracion_horas", 0) or 0
            )
        return horas

    @staticmethod
    def _crear_asignacion(requerimiento, empleado):
        fecha = obtener_valor(requerimiento, "fecha")
        return {
            "id_turno": obtener_valor(requerimiento, "id_turno"),
            "id_empleado": obtener_valor(empleado, "id_empleado"),
            "fecha": fecha.isoformat() if hasattr(fecha, "isoformat") else str(fecha),
            "id_cargo": obtener_valor(requerimiento, "id_cargo"),
            "id_area": obtener_valor(requerimiento, "id_area"),
            "id_requerimiento": obtener_valor(requerimiento, "id_requerimiento"),
        }

    @staticmethod
    def _cantidad_para_requerimiento(candidato, requerimiento):
        id_requerimiento = obtener_valor(requerimiento, "id_requerimiento")
        return sum(
            1
            for asignacion in candidato
            if obtener_valor(asignacion, "id_requerimiento") == id_requerimiento
        )

    @staticmethod
    def _obtener_area_activa(id_area):
        area = db.session.get(Area, id_area)
        if area is None:
            raise HorarioIaServiceError("El área no existe", "AREA_NOT_FOUND", 404)
        if not area.activo:
            raise HorarioIaServiceError("El área está inactiva", "AREA_INACTIVE", 400)
        return area

    @staticmethod
    def _horario_bloqueante(id_area, fecha_inicio, fecha_fin):
        return Horario.query.filter(
            Horario.id_area == id_area,
            Horario.fecha_inicio == fecha_inicio,
            Horario.fecha_fin == fecha_fin,
            Horario.activo.is_(True),
            Horario.estado.in_(("GENERADO", "APROBADO", "PUBLICADO")),
        ).first()

    @staticmethod
    def _semana_iso(fecha):
        year, week, _ = fecha.isocalendar()
        return f"{year}-W{week:02d}"

    def _asegurar_datos(self):
        if self.datos is None:
            self.cargar_datos()

    @staticmethod
    def _parsear_fecha(valor, campo):
        if isinstance(valor, date) and not isinstance(valor, datetime):
            return valor
        if isinstance(valor, str):
            try:
                return datetime.strptime(valor, "%Y-%m-%d").date()
            except ValueError:
                pass
        raise HorarioIaServiceError(
            f"El campo {campo} debe usar el formato YYYY-MM-DD", "INVALID_DATE"
        )

    @staticmethod
    def _entero_positivo(valor, campo):
        if isinstance(valor, bool) or not isinstance(valor, int) or valor < 1:
            raise HorarioIaServiceError(
                f"{campo} debe ser un entero positivo", "INVALID_PARAMETERS"
            )
        return valor

    @staticmethod
    def _probabilidad(valor, campo):
        if isinstance(valor, bool) or not isinstance(valor, (int, float)):
            raise HorarioIaServiceError(
                f"{campo} debe ser numerica", "INVALID_PARAMETERS"
            )
        valor = float(valor)
        if valor < 0 or valor > 1:
            raise HorarioIaServiceError(
                f"{campo} debe estar entre 0 y 1", "INVALID_PARAMETERS"
            )
        return valor

    @staticmethod
    def _numero_positivo(valor, campo):
        if isinstance(valor, bool) or not isinstance(valor, (int, float)):
            raise HorarioIaServiceError(
                f"{campo} debe ser numerico", "INVALID_PARAMETERS"
            )
        valor = float(valor)
        if valor <= 0:
            raise HorarioIaServiceError(
                f"{campo} debe ser mayor a cero", "INVALID_PARAMETERS"
            )
        return valor

    @staticmethod
    def _booleano(valor, campo):
        if not isinstance(valor, bool):
            raise HorarioIaServiceError(
                f"{campo} debe ser booleano", "INVALID_PARAMETERS"
            )
        return valor

    @staticmethod
    def _nombre(valor):
        if valor is None:
            return None
        if not isinstance(valor, str) or not valor.strip():
            raise HorarioIaServiceError("El nombre es obligatorio", "INVALID_NAME")
        valor = valor.strip()
        if len(valor) > 150:
            raise HorarioIaServiceError(
                "El nombre no puede superar 150 caracteres", "INVALID_NAME"
            )
        return valor

    @staticmethod
    def _nombre_empleado(empleado):
        if empleado is None:
            return None
        nombres = obtener_valor(empleado, "nombres", "") or ""
        apellidos = obtener_valor(empleado, "apellidos", "") or ""
        return f"{nombres} {apellidos}".strip()

    @staticmethod
    def _hora_iso(valor):
        return valor.isoformat(timespec="minutes") if hasattr(valor, "isoformat") else None


# Compatibilidad con imports existentes del modulo IA.
GeneticSchedulerService = HorarioIaService
GeneticSchedulerServiceError = HorarioIaServiceError
