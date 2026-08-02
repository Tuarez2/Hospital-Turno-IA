"""Servicio de IA para proponer horarios hospitalarios 24/7.

La implementación es deliberadamente simple: usa una aproximación evolutiva
sin dependencias externas y devuelve una propuesta explicable para el MVP.
"""

import json
import random
from datetime import date, datetime
from time import perf_counter

from sqlalchemy.exc import SQLAlchemyError

from database.connection import db
from models.area import Area
from models.empleado import Empleado
from models.generacion_ia import GeneracionIA
from models.horario import Horario
from models.horario_detalle import HorarioDetalle
from models.requerimiento_turno import RequerimientoTurno
from models.turno import Turno
from services.ia.restricciones import normalizar_fecha, obtener_valor
from services.ia.data_loader import HorarioDataLoader
from services.ia.evaluacion import PESOS
from services.ia.excepciones import HorarioIAServiceError
from services.ia.algoritmo_genetico import AlgoritmoGenetico
from services.ia.reglas_generacion import (
    GenerationRulesValidationError,
    MANDATORY_RESTRICTIONS,
    default_generation_rules,
    normalize_generation_rules,
    rules_from_stored_payload,
)
from services.ia.result_serializer import ResultSerializer
from services.horario_service import HorarioService as BaseHorarioService
from utils.datetime_utils import utc_now


class HorarioIAService(HorarioDataLoader, AlgoritmoGenetico, ResultSerializer):
    """Fachada principal que valida requests, ejecuta IA y guarda trazabilidad."""

    ServiceError = HorarioIAServiceError
    DUPLICATE_ERROR = "SCHEDULE_ALREADY_EXISTS"
    DUPLICATE_MESSAGE = (
        "Ya existe un horario activo para esta área y semana. "
        "Anula el horario existente antes de generar uno nuevo."
    )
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
        "reglas",
    }
    CAMPOS_GUARDAR_PROPUESTA = {
        "fecha_inicio",
        "fecha_fin",
        "id_area",
        "nombre",
        "asignaciones",
        "metricas",
        "conflictos",
        "reglas",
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
        reglas=None,
        datos=None,
        actor_id=None,
    ):
        """Inicializa parámetros del generador y valida rango, área y límites."""

        self.fecha_inicio = self._parsear_fecha(fecha_inicio, "fecha_inicio")
        self.fecha_fin = self._parsear_fecha(fecha_fin, "fecha_fin")
        if self.fecha_fin < self.fecha_inicio:
            raise HorarioIAServiceError(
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
        try:
            self.reglas = normalize_generation_rules(reglas)
        except GenerationRulesValidationError as exc:
            raise HorarioIAServiceError(exc.message, exc.error_code, 400) from exc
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
        """Crea el servicio desde el payload HTTP validando campos permitidos."""

        if not isinstance(data, dict):
            raise HorarioIAServiceError(
                "El cuerpo debe ser un objeto JSON", "BAD_REQUEST"
            )
        desconocidos = set(data) - cls.CAMPOS
        if desconocidos:
            raise HorarioIAServiceError(
                "Campos no permitidos: " + ", ".join(sorted(desconocidos)),
                "INVALID_FIELDS",
            )
        for campo in ("fecha_inicio", "fecha_fin", "id_area"):
            if campo not in data:
                if campo == "id_area":
                    raise HorarioIAServiceError(
                        "Selecciona un área para generar el horario.",
                        "MISSING_FIELDS",
                    )
                raise HorarioIAServiceError(
                    f"El campo {campo} es obligatorio", "MISSING_FIELDS"
                )
        parametros = dict(cls.DEFAULTS)
        parametros.update({k: data[k] for k in data if k in parametros})
        return cls(
            fecha_inicio=data["fecha_inicio"],
            fecha_fin=data["fecha_fin"],
            id_area=data["id_area"],
            actor_id=actor_id,
            reglas=data.get("reglas"),
            **parametros,
        )

    @classmethod
    def ejecutar_desde_request(cls, data, actor_id=None):
        """Ejecuta generación desde API y registra éxito, conflicto o fallo."""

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
        except HorarioIAServiceError as exc:
            duracion_ms = cls._elapsed_ms(inicio)
            estado = (
                "DUPLICADA"
                if exc.error_code == cls.DUPLICATE_ERROR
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
            mensaje = "No fue posible generar el horario con IA en este momento."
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
                raise HorarioIAServiceError(
                    "id_area debe ser un entero", "INVALID_PARAMETERS"
                )
            query = query.filter(GeneracionIA.id_area == id_area)
        if filtros.get("estado"):
            query = query.filter(GeneracionIA.estado == filtros["estado"].upper())
        try:
            limite = int(filtros.get("limite") or filtros.get("limit") or 20)
        except (TypeError, ValueError):
            raise HorarioIAServiceError(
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
            raise HorarioIAServiceError(
                "La generación IA no existe", "GENERATION_NOT_FOUND", 404
            )
        return generacion.to_dict(incluir_resultado=True)

    @classmethod
    def guardar_propuesta_desde_request(cls, data, actor_id=None):
        """Persiste una propuesta revisada por el usuario sin regenerarla."""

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
        except HorarioIAServiceError as exc:
            duracion_ms = cls._elapsed_ms(inicio)
            if service is not None:
                service._registrar_generacion(
                    estado=(
                        "DUPLICADA"
                        if exc.error_code == cls.DUPLICATE_ERROR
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
            raise HorarioIAServiceError(
                "El cuerpo debe ser un objeto JSON", "BAD_REQUEST"
            )
        desconocidos = set(data) - cls.CAMPOS_GUARDAR_PROPUESTA
        if desconocidos:
            raise HorarioIAServiceError(
                "Campos no permitidos: " + ", ".join(sorted(desconocidos)),
                "INVALID_FIELDS",
            )
        for campo in ("fecha_inicio", "fecha_fin", "id_area", "asignaciones"):
            if campo not in data:
                raise HorarioIAServiceError(
                    f"El campo {campo} es obligatorio", "MISSING_FIELDS"
                )
        return cls(
            fecha_inicio=data["fecha_inicio"],
            fecha_fin=data["fecha_fin"],
            id_area=data["id_area"],
            guardar_resultado=False,
            nombre=data.get("nombre"),
            reglas=data.get("reglas"),
            actor_id=actor_id,
        )

    @staticmethod
    def estado_modulo(fecha_inicio=None, fecha_fin=None, id_area=None):
        """Devuelve diagnóstico de preparación de datos para la vista de IA."""

        area = None
        if id_area not in (None, ""):
            area = HorarioIAService._obtener_area_activa(
                HorarioIAService._entero_positivo(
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
                raise HorarioIAServiceError(
                    "fecha_inicio y fecha_fin deben enviarse juntas",
                    "INVALID_DATE_RANGE",
                )
            inicio = HorarioIAService._parsear_fecha(fecha_inicio, "fecha_inicio")
            fin = HorarioIAService._parsear_fecha(fecha_fin, "fecha_fin")
            if fin < inicio:
                raise HorarioIAServiceError(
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
                horario_existente = HorarioIAService._horario_bloqueante(
                    area.id_area, inicio, fin
                )
            else:
                horario_existente = None
        else:
            horario_existente = None

        requerimientos = requerimientos_query.all()
        if not requerimientos and periodo:
            fecha_query = RequerimientoTurno.query.filter(
                RequerimientoTurno.activo.is_(True),
                RequerimientoTurno.tipo_requerimiento == "FECHA",
                RequerimientoTurno.fecha >= inicio,
                RequerimientoTurno.fecha <= fin,
            )
            if area:
                fecha_query = fecha_query.filter(
                    RequerimientoTurno.id_area == area.id_area
                )
            fecha_query = fecha_query.filter(
                RequerimientoTurno.id_turno.in_(ids_turnos_activos)
            )
            requerimientos = fecha_query.all()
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
                BaseHorarioService.horario_existente_to_dict(horario_existente)
                if horario_existente
                else None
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
            return HorarioIAService._parsear_fecha(valor, "fecha")
        except HorarioIAServiceError:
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
            "reglas": data.get("reglas"),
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
        restricciones_consideradas = list(MANDATORY_RESTRICTIONS)
        if self.reglas["considerar_preferencias"]:
            restricciones_consideradas.append("preferencias")
        if self.reglas["priorizar_equidad"]:
            restricciones_consideradas.extend(
                [
                    "equidad_carga",
                    "max_noches_semana",
                    "max_turnos_fin_semana",
                ]
            )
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
            "reglas": dict(self.reglas),
            "pesos_fitness": PESOS,
            "restricciones_consideradas": restricciones_consideradas,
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
        """Guarda una fila de auditoría de ejecución con métricas resumidas."""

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
                algoritmo="HorarioIAService.AlgoritmoGenetico",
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

    def _guardar_resultado(self, candidato, evaluacion, respuesta):
        """Persiste el horario generado y sus detalles en una transacción."""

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
                    "reglas": dict(self.reglas),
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
            raise HorarioIAServiceError(
                "No fue posible guardar el horario generado",
                "DATABASE_ERROR",
                500,
            ) from exc
        return horario.id_horario

    @staticmethod
    def reglas_desde_horario(horario):
        """Obtiene reglas guardadas en un horario o usa defaults si faltan."""

        if horario is None or not getattr(horario, "penalizaciones", None):
            return default_generation_rules()
        try:
            payload = json.loads(horario.penalizaciones)
        except (TypeError, ValueError):
            return default_generation_rules()
        return rules_from_stored_payload(payload)

    @staticmethod
    def _crear_asignacion(requerimiento, empleado):
        """Transforma requerimiento y empleado en un gen de horario."""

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
            raise HorarioIAServiceError("El área no existe", "AREA_NOT_FOUND", 404)
        if not area.activo:
            raise HorarioIAServiceError("El área está inactiva", "AREA_INACTIVE", 400)
        return area

    @staticmethod
    def _horario_bloqueante(id_area, fecha_inicio, fecha_fin):
        return BaseHorarioService.horario_bloqueante(
            id_area,
            fecha_inicio,
            fecha_fin,
        )

    @classmethod
    def _raise_horario_existente(cls, horario):
        data = {
            "id_horario": horario.id_horario,
            "horario": BaseHorarioService.horario_existente_to_dict(horario),
        }
        raise HorarioIAServiceError(
            cls.DUPLICATE_MESSAGE,
            cls.DUPLICATE_ERROR,
            409,
            data=data,
        )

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
        raise HorarioIAServiceError(
            f"El campo {campo} debe usar el formato YYYY-MM-DD", "INVALID_DATE"
        )

    @staticmethod
    def _entero_positivo(valor, campo):
        if isinstance(valor, bool) or not isinstance(valor, int) or valor < 1:
            raise HorarioIAServiceError(
                f"{campo} debe ser un entero positivo", "INVALID_PARAMETERS"
            )
        return valor

    @staticmethod
    def _probabilidad(valor, campo):
        if isinstance(valor, bool) or not isinstance(valor, (int, float)):
            raise HorarioIAServiceError(
                f"{campo} debe ser numerica", "INVALID_PARAMETERS"
            )
        valor = float(valor)
        if valor < 0 or valor > 1:
            raise HorarioIAServiceError(
                f"{campo} debe estar entre 0 y 1", "INVALID_PARAMETERS"
            )
        return valor

    @staticmethod
    def _numero_positivo(valor, campo):
        if isinstance(valor, bool) or not isinstance(valor, (int, float)):
            raise HorarioIAServiceError(
                f"{campo} debe ser numerico", "INVALID_PARAMETERS"
            )
        valor = float(valor)
        if valor <= 0:
            raise HorarioIAServiceError(
                f"{campo} debe ser mayor a cero", "INVALID_PARAMETERS"
            )
        return valor

    @staticmethod
    def _booleano(valor, campo):
        if not isinstance(valor, bool):
            raise HorarioIAServiceError(
                f"{campo} debe ser booleano", "INVALID_PARAMETERS"
            )
        return valor

    @staticmethod
    def _nombre(valor):
        if valor is None:
            return None
        if not isinstance(valor, str) or not valor.strip():
            raise HorarioIAServiceError("El nombre es obligatorio", "INVALID_NAME")
        valor = valor.strip()
        if len(valor) > 150:
            raise HorarioIAServiceError(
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
