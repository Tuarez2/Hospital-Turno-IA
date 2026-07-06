"""Implementación MVP, sencilla y reproducible, del planificador genético."""

import random

from algorithms.chromosome import Chromosome
from algorithms.constraints import (
    area_compatible,
    empleado_disponible,
    obtener_valor,
    validar_asignacion,
)
from algorithms.fitness import calcular_fitness


class GeneticScheduler:
    def __init__(
        self,
        requerimientos,
        empleados,
        disponibilidades,
        preferencias,
        turnos,
        fecha_inicio,
        fecha_fin,
        tamano_poblacion=30,
        generaciones=50,
        probabilidad_cruce=0.8,
        probabilidad_mutacion=0.1,
        semilla=None,
    ):
        self.requerimientos = list(requerimientos)
        self.empleados = list(empleados)
        self.disponibilidades = list(disponibilidades)
        self.preferencias = list(preferencias)
        self.turnos = list(turnos)
        self.fecha_inicio = fecha_inicio
        self.fecha_fin = fecha_fin
        self.tamano_poblacion = tamano_poblacion
        self.generaciones = generaciones
        self.probabilidad_cruce = probabilidad_cruce
        self.probabilidad_mutacion = probabilidad_mutacion
        self.random = random.Random(semilla)
        self.empleados_por_id = {
            obtener_valor(e, "id_empleado"): e for e in self.empleados
        }
        self.turnos_activos = {
            obtener_valor(t, "id_turno")
            for t in self.turnos
            if obtener_valor(t, "activo", False)
        }

    def candidatos_para(self, requerimiento):
        if obtener_valor(requerimiento, "id_turno") not in self.turnos_activos:
            return []
        return [
            empleado
            for empleado in self.empleados
            if obtener_valor(empleado, "activo", False)
            and obtener_valor(empleado, "id_cargo")
            == obtener_valor(requerimiento, "id_cargo")
            and area_compatible(
                empleado,
                obtener_valor(requerimiento, "id_area"),
            )
            and empleado_disponible(
                empleado,
                obtener_valor(requerimiento, "fecha"),
                obtener_valor(requerimiento, "id_turno"),
                self.disponibilidades,
            )
        ]

    @staticmethod
    def _crear_asignacion(requerimiento, empleado):
        fecha = obtener_valor(requerimiento, "fecha")
        return {
            "fecha": fecha.isoformat() if hasattr(fecha, "isoformat") else str(fecha),
            "id_turno": obtener_valor(requerimiento, "id_turno"),
            "id_cargo": obtener_valor(requerimiento, "id_cargo"),
            "id_area": obtener_valor(requerimiento, "id_area"),
            "id_empleado": obtener_valor(empleado, "id_empleado"),
            "id_requerimiento": obtener_valor(requerimiento, "id_requerimiento"),
        }

    def generar_poblacion_inicial(self):
        return [self._crear_cromosoma_aleatorio() for _ in range(self.tamano_poblacion)]

    def _crear_cromosoma_aleatorio(self):
        asignaciones = []
        requerimientos = self.requerimientos[:]
        self.random.shuffle(requerimientos)
        for requerimiento in requerimientos:
            candidatos = self.candidatos_para(requerimiento)
            self.random.shuffle(candidatos)
            for empleado in candidatos:
                if self._cantidad_asignada(asignaciones, requerimiento) >= int(
                    obtener_valor(requerimiento, "cantidad_requerida")
                ):
                    break
                asignacion = self._crear_asignacion(requerimiento, empleado)
                if validar_asignacion(
                    asignacion,
                    empleado,
                    self.disponibilidades,
                    asignaciones,
                    self.fecha_inicio,
                    self.fecha_fin,
                ):
                    asignaciones.append(asignacion)
        return Chromosome(asignaciones)

    def evaluar_poblacion(self, poblacion):
        for cromosoma in poblacion:
            score, penalizaciones = calcular_fitness(
                cromosoma.asignaciones,
                self.requerimientos,
                self.empleados,
                self.preferencias,
                self.turnos,
            )
            cromosoma.fitness_score = score
            cromosoma.penalizaciones = penalizaciones
        return sorted(poblacion, key=lambda c: c.fitness_score, reverse=True)

    def seleccionar_padres(self, poblacion):
        """Selección por torneo de tres individuos."""

        cantidad = min(3, len(poblacion))
        torneo = self.random.sample(poblacion, cantidad)
        return max(torneo, key=lambda c: c.fitness_score)

    def cruzar(self, padre_a, padre_b):
        if self.random.random() > self.probabilidad_cruce:
            return padre_a.clone()
        genes = []
        for padre in (padre_a, padre_b):
            for asignacion in padre.asignaciones:
                if self.random.random() < 0.5:
                    genes.append(dict(asignacion))
        self.random.shuffle(genes)
        return Chromosome(self._reparar(genes))

    def mutar(self, cromosoma):
        if self.random.random() > self.probabilidad_mutacion:
            return cromosoma
        requerimiento = self.random.choice(self.requerimientos)
        id_requerimiento = obtener_valor(requerimiento, "id_requerimiento")
        indices = [
            i
            for i, a in enumerate(cromosoma.asignaciones)
            if obtener_valor(a, "id_requerimiento") == id_requerimiento
        ]
        if indices:
            del cromosoma.asignaciones[self.random.choice(indices)]
        cromosoma.asignaciones = self._reparar(cromosoma.asignaciones)
        cromosoma.fitness_score = None
        cromosoma.penalizaciones = {}
        return cromosoma

    def _reparar(self, genes):
        reparadas = []
        requerimientos_por_id = {
            obtener_valor(r, "id_requerimiento"): r for r in self.requerimientos
        }
        for asignacion in genes:
            requerimiento = requerimientos_por_id.get(
                obtener_valor(asignacion, "id_requerimiento")
            )
            empleado = self.empleados_por_id.get(obtener_valor(asignacion, "id_empleado"))
            if requerimiento is None or empleado is None:
                continue
            if self._cantidad_asignada(reparadas, requerimiento) >= int(
                obtener_valor(requerimiento, "cantidad_requerida")
            ):
                continue
            if validar_asignacion(
                asignacion,
                empleado,
                self.disponibilidades,
                reparadas,
                self.fecha_inicio,
                self.fecha_fin,
            ):
                reparadas.append(dict(asignacion))

        for requerimiento in self.requerimientos:
            candidatos = self.candidatos_para(requerimiento)
            self.random.shuffle(candidatos)
            for empleado in candidatos:
                if self._cantidad_asignada(reparadas, requerimiento) >= int(
                    obtener_valor(requerimiento, "cantidad_requerida")
                ):
                    break
                asignacion = self._crear_asignacion(requerimiento, empleado)
                if validar_asignacion(
                    asignacion,
                    empleado,
                    self.disponibilidades,
                    reparadas,
                    self.fecha_inicio,
                    self.fecha_fin,
                ):
                    reparadas.append(asignacion)
        return reparadas

    @staticmethod
    def _cantidad_asignada(asignaciones, requerimiento):
        id_requerimiento = obtener_valor(requerimiento, "id_requerimiento")
        return sum(
            1
            for asignacion in asignaciones
            if obtener_valor(asignacion, "id_requerimiento") == id_requerimiento
        )

    def ejecutar(self):
        poblacion = self.evaluar_poblacion(self.generar_poblacion_inicial())
        for _ in range(self.generaciones):
            nueva_poblacion = [poblacion[0].clone()]
            while len(nueva_poblacion) < self.tamano_poblacion:
                padre_a = self.seleccionar_padres(poblacion)
                padre_b = self.seleccionar_padres(poblacion)
                hijo = self.mutar(self.cruzar(padre_a, padre_b))
                nueva_poblacion.append(hijo)
            poblacion = self.evaluar_poblacion(nueva_poblacion)
        return poblacion[0]
