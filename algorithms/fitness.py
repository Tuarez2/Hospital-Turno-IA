"""Función de aptitud del algoritmo genético de horarios."""

from collections import Counter

from algorithms.constraints import empleado_activo, obtener_valor


PENALIZACION_CUPO_NO_CUBIERTO = 20.0
PENALIZACION_ASIGNACION_INVALIDA = 100.0
PENALIZACION_SOBRECOBERTURA = 10.0
PENALIZACION_DESBALANCE = 1.5
PENALIZACION_NOCTURNO_EXCESIVO = 3.0
BONO_PREFERIDO = 2.0
PENALIZACION_EVITAR = 3.0


def calcular_fitness(asignaciones, requerimientos, empleados, preferencias, turnos):
    """Retorna ``(score, resumen)``; un score mayor representa mejor solución.

    La escala se limita a 0..100. Los incumplimientos de cobertura dominan las
    preferencias para que una solución agradable pero incompleta no gane.
    """

    empleados_por_id = {
        obtener_valor(e, "id_empleado"): e for e in empleados
    }
    requerimientos_por_id = {
        obtener_valor(r, "id_requerimiento"): r for r in requerimientos
    }
    turnos_por_id = {obtener_valor(t, "id_turno"): t for t in turnos}
    preferencias_por_clave = {
        (obtener_valor(p, "id_empleado"), obtener_valor(p, "id_turno")): p
        for p in preferencias
        if obtener_valor(p, "activo", True)
    }

    cobertura = Counter()
    carga = Counter()
    carga_nocturna = Counter()
    claves_asignadas = set()
    invalidas = 0
    preferidas = 0
    evitadas = 0
    bono_preferencias = 0.0
    penalizacion_preferencias = 0.0

    for asignacion in asignaciones:
        id_empleado = obtener_valor(asignacion, "id_empleado")
        id_turno = obtener_valor(asignacion, "id_turno")
        id_cargo = obtener_valor(asignacion, "id_cargo")
        id_requerimiento = obtener_valor(asignacion, "id_requerimiento")
        fecha = str(obtener_valor(asignacion, "fecha"))
        empleado = empleados_por_id.get(id_empleado)
        requerimiento = requerimientos_por_id.get(id_requerimiento)
        clave = (id_empleado, fecha, id_turno)

        valida = (
            empleado_activo(empleado)
            and empleado is not None
            and obtener_valor(empleado, "id_cargo") == id_cargo
            and requerimiento is not None
            and obtener_valor(requerimiento, "id_turno") == id_turno
            and obtener_valor(requerimiento, "id_cargo") == id_cargo
            and str(obtener_valor(requerimiento, "fecha")) == fecha
            and clave not in claves_asignadas
        )
        if not valida:
            invalidas += 1
            continue

        claves_asignadas.add(clave)
        cobertura[id_requerimiento] += 1
        carga[id_empleado] += 1
        if obtener_valor(turnos_por_id.get(id_turno), "cruza_medianoche", False):
            carga_nocturna[id_empleado] += 1

        preferencia = preferencias_por_clave.get((id_empleado, id_turno))
        if preferencia:
            peso = max(1, int(obtener_valor(preferencia, "peso", 1)))
            if obtener_valor(preferencia, "tipo_preferencia") == "PREFERIDO":
                preferidas += 1
                bono_preferencias += peso * BONO_PREFERIDO
            elif obtener_valor(preferencia, "tipo_preferencia") == "EVITAR":
                evitadas += 1
                penalizacion_preferencias += peso * PENALIZACION_EVITAR

    cupos_requeridos = sum(
        int(obtener_valor(r, "cantidad_requerida", 0)) for r in requerimientos
    )
    cupos_no_cubiertos = 0
    sobrecobertura = 0
    for requerimiento in requerimientos:
        id_requerimiento = obtener_valor(requerimiento, "id_requerimiento")
        requerida = int(obtener_valor(requerimiento, "cantidad_requerida", 0))
        asignada = cobertura[id_requerimiento]
        cupos_no_cubiertos += max(0, requerida - asignada)
        sobrecobertura += max(0, asignada - requerida)

    activos = [
        obtener_valor(e, "id_empleado") for e in empleados if empleado_activo(e)
    ]
    cargas = [carga[id_empleado] for id_empleado in activos]
    desbalance = (max(cargas) - min(cargas)) if cargas else 0
    nocturnos_excesivos = sum(max(0, cantidad - 2) for cantidad in carga_nocturna.values())

    componentes = {
        "cupos_no_cubiertos": cupos_no_cubiertos * PENALIZACION_CUPO_NO_CUBIERTO,
        "asignaciones_invalidas": invalidas * PENALIZACION_ASIGNACION_INVALIDA,
        "sobrecobertura": sobrecobertura * PENALIZACION_SOBRECOBERTURA,
        "preferencias_evitar": penalizacion_preferencias,
        "carga_desbalanceada": desbalance * PENALIZACION_DESBALANCE,
        "turnos_nocturnos_excesivos": nocturnos_excesivos
        * PENALIZACION_NOCTURNO_EXCESIVO,
    }
    total_penalizaciones = sum(componentes.values())
    score = round(max(0.0, min(100.0, 100.0 - total_penalizaciones + bono_preferencias)), 2)
    resumen = {
        "score_base": 100.0,
        "total_penalizaciones": round(total_penalizaciones, 2),
        "bono_preferencias": round(bono_preferencias, 2),
        "componentes": {k: round(v, 2) for k, v in componentes.items()},
        "metricas": {
            "cupos_requeridos": cupos_requeridos,
            "cupos_cubiertos": cupos_requeridos - cupos_no_cubiertos,
            "cupos_no_cubiertos": cupos_no_cubiertos,
            "asignaciones_validas": sum(cobertura.values()),
            "asignaciones_invalidas": invalidas,
            "preferencias_preferidas_respetadas": preferidas,
            "preferencias_evitar_asignadas": evitadas,
            "diferencia_maxima_carga": desbalance,
            "turnos_nocturnos_excesivos": nocturnos_excesivos,
        },
    }
    return score, resumen
