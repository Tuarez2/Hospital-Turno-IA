"""Algoritmo genético oficial para generar candidatos de horario.

Este módulo pertenece a la capa de IA. Implementa la búsqueda evolutiva sobre
asignaciones candidatas, separada de la carga de datos y de la serialización
para que las reglas de negocio puedan evaluarse de forma aislada.
"""

from collections import defaultdict
from datetime import datetime, timedelta
from time import perf_counter

from services.ia.restricciones import normalizar_fecha, obtener_valor
from services.ia.evaluacion import evaluar_horario


class AlgoritmoGenetico:
    """Mezcla de métodos evolutivos usada por HorarioIAService."""

    def generar_poblacion_inicial(self):
        """Crea una población inicial combinando un candidato voraz y variantes."""

        self._asegurar_datos()
        inicio = perf_counter()
        poblacion = [self._generar_candidato_greedy()]
        while len(poblacion) < self.tamano_poblacion:
            poblacion.append(self._generar_candidato_aleatorio())
        self._registrar_tiempo("poblacion_inicial_ms", inicio)
        return poblacion

    def evaluar_poblacion(self, poblacion):
        """Evalúa y ordena candidatos usando la función objetivo central."""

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
        """Selecciona padres por torneo para equilibrar calidad y diversidad."""

        cantidad = min(3, len(poblacion_evaluada))
        torneo = self.random.sample(poblacion_evaluada, cantidad)
        return min(torneo, key=lambda item: item[1]["fitness"])[0]

    def cruzar(self, padre_a, padre_b):
        """Combina dos candidatos y repara el resultado antes de evaluarlo."""

        if not padre_a:
            return [dict(item) for item in padre_b]
        if not padre_b:
            return [dict(item) for item in padre_a]
        corte_a = self.random.randint(0, len(padre_a))
        corte_b = self.random.randint(0, len(padre_b))
        hijo = [dict(item) for item in padre_a[:corte_a] + padre_b[corte_b:]]
        return self.reparar_candidato(hijo)

    def mutar(self, candidato):
        """Introduce cambios controlados para explorar nuevas asignaciones."""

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
        """Ejecuta el ciclo evolutivo completo y devuelve la mejor propuesta."""

        inicio_total = perf_counter()
        if self.datos is None:
            self.cargar_datos()
        existente = self._horario_bloqueante(
            self.id_area, self.fecha_inicio, self.fecha_fin
        )
        if existente:
            self._raise_horario_existente(existente)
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
            self._raise_horario_existente(existente)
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
            raise self.ServiceError(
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
                raise self.ServiceError(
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
                raise self.ServiceError(
                    "La propuesta contiene asignaciones que ya no son válidas.",
                    "INVALID_ASSIGNMENTS",
                    400,
                )
            candidato.append(self._crear_asignacion(requerimiento, empleado))
        return candidato

    def _generar_candidato_greedy(self, aleatorio=False):
        """Construye una solución priorizando requerimientos y empleados elegibles."""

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
        """Ordena empleados por carga, noches, fines de semana y preferencias."""

        candidatos = self._candidatos_para(requerimiento)
        if aleatorio:
            self.random.shuffle(candidatos)
        reglas = self.datos.get("reglas") or {}
        id_turno = obtener_valor(requerimiento, "id_turno")
        fecha = normalizar_fecha(obtener_valor(requerimiento, "fecha"))
        preferencias = self.indices.get("preferencias_por_empleado_turno", {})
        es_noche = self._es_turno_nocturno(id_turno)
        es_fin_semana = fecha.isoweekday() >= 6

        def score(empleado):
            id_empleado = obtener_valor(empleado, "id_empleado")
            preferencia = preferencias.get((id_empleado, id_turno))
            preferencia_score = 0
            if reglas.get("considerar_preferencias", True):
                if obtener_valor(preferencia, "tipo_preferencia") == "PREFERIDO":
                    preferencia_score = -int(obtener_valor(preferencia, "peso", 1) or 1)
                elif obtener_valor(preferencia, "tipo_preferencia") == "EVITAR":
                    preferencia_score = int(obtener_valor(preferencia, "peso", 1) or 1)
            carga_score = (
                estado["horas_por_empleado"].get(id_empleado, 0.0)
                if reglas.get("priorizar_equidad", True)
                else 0.0
            )
            noches_score = (
                estado["noches_por_empleado"].get(id_empleado, 0)
                if reglas.get("priorizar_equidad", True) and es_noche
                else 0
            )
            fin_semana_score = (
                estado["fines_semana_por_empleado"].get(id_empleado, 0)
                if reglas.get("priorizar_equidad", True) and es_fin_semana
                else 0
            )
            return (
                carga_score,
                noches_score,
                fin_semana_score,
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
        """Valida restricciones duras con índices precalculados para ganar tiempo."""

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
