"""Planificador genetico MVP que devuelve propuestas sin persistirlas."""

import random
from copy import deepcopy
from datetime import date, datetime

from models.area import Area
from models.disponibilidad import Disponibilidad
from models.empleado import Empleado
from models.preferencia_turno import PreferenciaTurno
from models.requerimiento_turno import RequerimientoTurno
from models.turno import Turno
from services.ia.constraints import (
    cubrir_requerimientos_por_cargo,
    normalizar_fecha,
    obtener_valor,
)
from services.ia.fitness import evaluar_horario


class GeneticSchedulerServiceError(Exception):
    def __init__(self, message, error_code, status_code=400):
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.status_code = status_code


class GeneticSchedulerService:
    CAMPOS = {
        "fecha_inicio",
        "fecha_fin",
        "tamano_poblacion",
        "generaciones",
        "probabilidad_mutacion",
        "elite_size",
        "semilla_random",
    }
    DEFAULTS = {
        "tamano_poblacion": 30,
        "generaciones": 50,
        "probabilidad_mutacion": 0.1,
        "elite_size": 2,
        "semilla_random": None,
    }

    def __init__(
        self,
        fecha_inicio,
        fecha_fin,
        tamano_poblacion=30,
        generaciones=50,
        probabilidad_mutacion=0.1,
        elite_size=2,
        semilla_random=None,
        datos=None,
    ):
        self.fecha_inicio = self._parsear_fecha(fecha_inicio, "fecha_inicio")
        self.fecha_fin = self._parsear_fecha(fecha_fin, "fecha_fin")
        if self.fecha_fin < self.fecha_inicio:
            raise GeneticSchedulerServiceError(
                "La fecha_fin no puede ser menor que la fecha_inicio",
                "INVALID_DATE_RANGE",
            )
        self.tamano_poblacion = self._entero_positivo(
            tamano_poblacion, "tamano_poblacion"
        )
        self.generaciones = self._entero_positivo(generaciones, "generaciones")
        self.probabilidad_mutacion = self._probabilidad(
            probabilidad_mutacion, "probabilidad_mutacion"
        )
        self.elite_size = max(1, self._entero_positivo(elite_size, "elite_size"))
        self.elite_size = min(self.elite_size, self.tamano_poblacion)
        self.random = random.Random(semilla_random)
        self.datos = datos
        self._evaluaciones = {}

    @classmethod
    def desde_request(cls, data):
        if not isinstance(data, dict):
            raise GeneticSchedulerServiceError(
                "El cuerpo debe ser un objeto JSON", "BAD_REQUEST"
            )
        desconocidos = set(data) - cls.CAMPOS
        if desconocidos:
            raise GeneticSchedulerServiceError(
                "Campos no permitidos: " + ", ".join(sorted(desconocidos)),
                "INVALID_FIELDS",
            )
        for campo in ("fecha_inicio", "fecha_fin"):
            if campo not in data:
                raise GeneticSchedulerServiceError(
                    f"El campo {campo} es obligatorio", "MISSING_FIELDS"
                )
        parametros = dict(cls.DEFAULTS)
        parametros.update({k: data[k] for k in data if k in parametros})
        return cls(
            fecha_inicio=data["fecha_inicio"],
            fecha_fin=data["fecha_fin"],
            **parametros,
        )

    def cargar_datos(self):
        """Carga modelos actuales; no crea ni modifica registros."""

        areas = Area.query.filter(Area.activo.is_(True)).all()
        ids_areas_activas = {area.id_area for area in areas}
        requerimientos = RequerimientoTurno.query.filter(
            RequerimientoTurno.activo.is_(True),
            RequerimientoTurno.fecha >= self.fecha_inicio,
            RequerimientoTurno.fecha <= self.fecha_fin,
        ).order_by(RequerimientoTurno.fecha, RequerimientoTurno.id_requerimiento).all()
        requerimientos = [
            requerimiento
            for requerimiento in requerimientos
            if requerimiento.id_area is None
            or requerimiento.id_area in ids_areas_activas
        ]
        if not requerimientos:
            raise GeneticSchedulerServiceError(
                "No existen requerimientos activos en el rango solicitado",
                "NO_ACTIVE_REQUIREMENTS",
            )

        empleados = Empleado.query.all()
        if not any(empleado.activo for empleado in empleados):
            raise GeneticSchedulerServiceError(
                "No existen empleados activos para generar el horario",
                "NO_ACTIVE_EMPLOYEES",
            )
        turnos = Turno.query.filter(Turno.activo.is_(True)).all()
        ids_empleados = [empleado.id_empleado for empleado in empleados]
        disponibilidades = Disponibilidad.query.filter(
            Disponibilidad.id_empleado.in_(ids_empleados),
            Disponibilidad.fecha >= self.fecha_inicio,
            Disponibilidad.fecha <= self.fecha_fin,
        ).all()
        preferencias = PreferenciaTurno.query.filter(
            PreferenciaTurno.activo.is_(True),
            PreferenciaTurno.id_empleado.in_(ids_empleados),
        ).all()
        self.datos = {
            "fecha_inicio": self.fecha_inicio,
            "fecha_fin": self.fecha_fin,
            "empleados": empleados,
            "turnos": turnos,
            "disponibilidades": disponibilidades,
            "preferencias": preferencias,
            "requerimientos": requerimientos,
            "descanso_minimo_horas": 12,
        }
        return self.datos

    def generar_poblacion_inicial(self):
        self._asegurar_datos()
        return [self._generar_candidato_aleatorio() for _ in range(self.tamano_poblacion)]

    def evaluar_poblacion(self, poblacion):
        evaluada = []
        self._evaluaciones = {}
        for candidato in poblacion:
            evaluacion = evaluar_horario(candidato, self.datos)
            evaluada.append((candidato, evaluacion))
            self._evaluaciones[self._clave_candidato(candidato)] = evaluacion
        return sorted(evaluada, key=lambda item: item[1]["fitness"])

    def seleccionar_padres(self, poblacion_evaluada):
        cantidad = min(3, len(poblacion_evaluada))
        torneo = self.random.sample(poblacion_evaluada, cantidad)
        return min(torneo, key=lambda item: item[1]["fitness"])[0]

    def cruzar(self, padre_a, padre_b):
        if not padre_a:
            return deepcopy(padre_b)
        if not padre_b:
            return deepcopy(padre_a)
        corte_a = self.random.randint(0, len(padre_a))
        corte_b = self.random.randint(0, len(padre_b))
        hijo = deepcopy(padre_a[:corte_a] + padre_b[corte_b:])
        return self.reparar_candidato(hijo)

    def mutar(self, candidato):
        mutado = deepcopy(candidato)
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
                self._crear_asignacion(
                    requerimiento, self.random.choice(candidatos)
                )
            )
        return self.reparar_candidato(mutado)

    def reparar_candidato(self, candidato):
        """Elimina genes incompatibles y rellena cupos cuando hay elegibles."""

        reparado = []
        vistos = set()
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
            clave = self._clave_asignacion(asignacion)
            if clave in vistos:
                continue
            if self._cantidad_para_requerimiento(reparado, requerimiento) >= int(
                obtener_valor(requerimiento, "cantidad_requerida", 0)
            ):
                continue
            copia = self._crear_asignacion(requerimiento, empleado)
            if self._no_genera_conflicto(copia, reparado):
                vistos.add(clave)
                reparado.append(copia)

        for requerimiento in self.datos["requerimientos"]:
            candidatos = self._candidatos_para(requerimiento)
            self.random.shuffle(candidatos)
            for empleado in candidatos:
                if self._cantidad_para_requerimiento(reparado, requerimiento) >= int(
                    obtener_valor(requerimiento, "cantidad_requerida", 0)
                ):
                    break
                asignacion = self._crear_asignacion(requerimiento, empleado)
                clave = self._clave_asignacion(asignacion)
                if clave in vistos:
                    continue
                if self._no_genera_conflicto(asignacion, reparado):
                    vistos.add(clave)
                    reparado.append(asignacion)
        return reparado

    def ejecutar(self):
        if self.datos is None:
            self.cargar_datos()
        poblacion = self.evaluar_poblacion(self.generar_poblacion_inicial())

        for _ in range(self.generaciones):
            nueva_poblacion = [
                deepcopy(candidato)
                for candidato, _ in poblacion[: self.elite_size]
            ]
            while len(nueva_poblacion) < self.tamano_poblacion:
                padre_a = self.seleccionar_padres(poblacion)
                padre_b = self.seleccionar_padres(poblacion)
                hijo = self.mutar(self.cruzar(padre_a, padre_b))
                nueva_poblacion.append(hijo)
            poblacion = self.evaluar_poblacion(nueva_poblacion)

        mejor_candidato, mejor_evaluacion = poblacion[0]
        return {
            "mejor_fitness": mejor_evaluacion["fitness"],
            "generaciones": self.generaciones,
            "horario": [
                {
                    "id_turno": asignacion["id_turno"],
                    "id_empleado": asignacion["id_empleado"],
                    "fecha": asignacion["fecha"],
                    "id_cargo": asignacion.get("id_cargo"),
                    "id_area": asignacion.get("id_area"),
                    "id_requerimiento": asignacion.get("id_requerimiento"),
                }
                for asignacion in mejor_candidato
            ],
            "resumen": mejor_evaluacion["resumen"],
            "componentes": mejor_evaluacion["componentes"],
        }

    def _generar_candidato_aleatorio(self):
        asignaciones = []
        requerimientos = list(self.datos["requerimientos"])
        self.random.shuffle(requerimientos)
        for requerimiento in requerimientos:
            candidatos = self._candidatos_para(requerimiento)
            self.random.shuffle(candidatos)
            for empleado in candidatos:
                if self._cantidad_para_requerimiento(asignaciones, requerimiento) >= int(
                    obtener_valor(requerimiento, "cantidad_requerida", 0)
                ):
                    break
                asignacion = self._crear_asignacion(requerimiento, empleado)
                if self._no_genera_conflicto(asignacion, asignaciones):
                    asignaciones.append(asignacion)
        return asignaciones

    def _candidatos_para(self, requerimiento):
        return [
            empleado
            for empleado in self.datos["empleados"]
            if self._empleado_elegible(empleado, requerimiento)
        ]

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
        if id_area_req is not None and obtener_valor(empleado, "id_area") not in (
            None,
            id_area_req,
        ):
            return False
        prueba = self._crear_asignacion(requerimiento, empleado)
        disponibilidad = self._disponible(prueba)
        return disponibilidad

    def _no_genera_conflicto(self, asignacion, existentes):
        prueba = existentes + [asignacion]
        cobertura = cubrir_requerimientos_por_cargo(prueba, self.datos)
        # La cobertura puede seguir incompleta durante la construccion; solo
        # evitamos duplicar/solapar via fitness parcial de reparacion.
        _ = cobertura
        evaluacion = evaluar_horario(prueba, self.datos)
        return evaluacion["resumen"]["conflictos"] == 0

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
    def _clave_asignacion(asignacion):
        return (
            obtener_valor(asignacion, "id_empleado"),
            obtener_valor(asignacion, "fecha"),
            obtener_valor(asignacion, "id_turno"),
        )

    @staticmethod
    def _clave_candidato(candidato):
        return tuple(
            sorted(
                (
                    obtener_valor(a, "fecha"),
                    obtener_valor(a, "id_turno"),
                    obtener_valor(a, "id_empleado"),
                    obtener_valor(a, "id_requerimiento"),
                )
                for a in candidato
            )
        )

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
        raise GeneticSchedulerServiceError(
            f"El campo {campo} debe usar el formato YYYY-MM-DD", "INVALID_DATE"
        )

    @staticmethod
    def _entero_positivo(valor, campo):
        if isinstance(valor, bool) or not isinstance(valor, int) or valor < 1:
            raise GeneticSchedulerServiceError(
                f"{campo} debe ser un entero positivo", "INVALID_PARAMETERS"
            )
        return valor

    @staticmethod
    def _probabilidad(valor, campo):
        if isinstance(valor, bool) or not isinstance(valor, (int, float)):
            raise GeneticSchedulerServiceError(
                f"{campo} debe ser numerica", "INVALID_PARAMETERS"
            )
        valor = float(valor)
        if valor < 0 or valor > 1:
            raise GeneticSchedulerServiceError(
                f"{campo} debe estar entre 0 y 1", "INVALID_PARAMETERS"
            )
        return valor


# Punto de compatibilidad: el endpoint nuevo vive en horario_ia_service, pero
# algunos tests e imports historicos siguen apuntando a este modulo.
from services.ia.horario_ia_service import (  # noqa: E402,F401
    HorarioIaService as GeneticSchedulerService,
    HorarioIaServiceError as GeneticSchedulerServiceError,
)
