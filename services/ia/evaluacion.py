"""Función objetivo para el MVP académico de optimización.

El fitness es una penalizacion: mientras menor sea el puntaje, mejor es la
solucion. Los pesos quedan centralizados para facilitar ajustes posteriores.
"""

from collections import Counter, defaultdict

from services.ia.restricciones import (
    cubrir_requerimientos_por_cargo,
    empleado_activo,
    empleado_compatible_con_requerimiento,
    no_exceder_horas_maximas,
    no_doble_turno_mismo_dia,
    no_solapamiento_turnos,
    obtener_valor,
    respetar_disponibilidad,
    respetar_permisos_aprobados,
    turno_activo,
    validar_descanso_minimo,
)
from services.ia.reglas_generacion import default_generation_rules


PESOS = {
    # Restricciones duras: un empleado inactivo o solapado invalida la solucion.
    "conflictos_duros": 1000,
    # La falta de cobertura afecta directamente la operacion hospitalaria.
    "cobertura_incumplida": 800,
    # Exceder horas maximas tiene impacto legal/laboral alto.
    "exceso_horas": 500,
    # El descanso insuficiente es riesgoso, pero puede repararse por reasignacion.
    "descanso_incumplido": 400,
    # Las preferencias son blandas: mejoran aceptacion, no bloquean operacion.
    "preferencias_incumplidas": 50,
    # El balance de carga ayuda a justicia y sostenibilidad de la propuesta.
    "desequilibrio_carga": 20,
    "desviacion_horas_contratadas": 8,
    "noches_excesivas": 30,
    "fines_semana_excesivos": 25,
}


def evaluar_horario(candidato, datos):
    """Calcula fitness, componentes y detalle de restricciones del candidato."""

    reglas = _reglas(datos)
    empleados_activos = empleado_activo(candidato, datos)
    turnos_activos = turno_activo(candidato, datos)
    compatibilidad = empleado_compatible_con_requerimiento(candidato, datos)
    solapamientos = no_solapamiento_turnos(candidato, datos)
    doble_turno_dia = no_doble_turno_mismo_dia(candidato, datos)
    disponibilidad = respetar_disponibilidad(candidato, datos)
    permisos_aprobados = respetar_permisos_aprobados(candidato, datos)
    cobertura = cubrir_requerimientos_por_cargo(candidato, datos)
    horas = no_exceder_horas_maximas(candidato, datos)
    descanso = validar_descanso_minimo(candidato, datos)
    preferencias = _evaluar_preferencias(candidato, datos, reglas)
    equidad = _calcular_equidad_carga(candidato, datos, reglas)

    conflictos_duros = (
        empleados_activos["penalizacion"]
        + turnos_activos["penalizacion"]
        + compatibilidad["penalizacion"]
        + solapamientos["penalizacion"]
        + doble_turno_dia["penalizacion"]
        + disponibilidad["penalizacion"]
        + permisos_aprobados["penalizacion"]
    )
    componentes = {
        "conflictos_duros": conflictos_duros * PESOS["conflictos_duros"],
        "cobertura_incumplida": cobertura["penalizacion"]
        * PESOS["cobertura_incumplida"],
        "exceso_horas": horas["penalizacion"] * PESOS["exceso_horas"],
        "descanso_incumplido": descanso["penalizacion"]
        * PESOS["descanso_incumplido"],
        "preferencias_incumplidas": preferencias["penalizacion_aplicada"]
        * PESOS["preferencias_incumplidas"],
        "desequilibrio_carga": equidad["balance_carga_aplicado"]
        * PESOS["desequilibrio_carga"],
        "desviacion_horas_contratadas": equidad["desviacion_horas_aplicada"]
        * PESOS["desviacion_horas_contratadas"],
        "noches_excesivas": equidad["noches_excesivas_aplicadas"]
        * PESOS["noches_excesivas"],
        "fines_semana_excesivos": equidad["fines_semana_excesivos_aplicados"]
        * PESOS["fines_semana_excesivos"],
    }
    fitness = sum(componentes.values())

    return {
        "fitness": round(float(fitness), 2),
        "componentes": {k: round(float(v), 2) for k, v in componentes.items()},
        "resumen": {
            "conflictos": int(conflictos_duros),
            "exceso_horas": round(float(horas["penalizacion"]), 2),
            "preferencias_incumplidas": int(preferencias["penalizacion"]),
            "preferencias_respetadas": len(preferencias["respetadas"]),
            "cobertura_incumplida": int(cobertura["penalizacion"]),
            "descanso_incumplido": int(descanso["penalizacion"]),
            "desequilibrio_carga": round(float(equidad["balance_carga"]), 2),
            "desviacion_horas": round(float(equidad["desviacion_horas"]), 2),
            "distribucion_noches": equidad["distribucion_noches"],
            "empleados_sobrecargados": equidad["empleados_sobrecargados"],
            "fines_semana_excesivos": int(equidad["fines_semana_excesivos"]),
        },
        "restricciones": {
            "empleado_activo": empleados_activos,
            "turno_activo": turnos_activos,
            "empleado_compatible_con_requerimiento": compatibilidad,
            "no_solapamiento_turnos": solapamientos,
            "no_doble_turno_mismo_dia": doble_turno_dia,
            "respetar_disponibilidad": disponibilidad,
            "respetar_permisos_aprobados": permisos_aprobados,
            "cubrir_requerimientos_por_cargo": cobertura,
            "no_exceder_horas_maximas": horas,
            "validar_descanso_minimo": descanso,
            "preferencias": preferencias,
        },
    }


def _evaluar_preferencias(candidato, datos, reglas):
    """Penaliza preferencias EVITAR y reconoce PREFERIDO como señal blanda."""

    preferencias = {}
    for preferencia in datos.get("preferencias", []) or []:
        if not obtener_valor(preferencia, "activo", True):
            continue
        clave = (
            obtener_valor(preferencia, "id_empleado"),
            obtener_valor(preferencia, "id_turno"),
        )
        preferencias[clave] = preferencia

    incumplidas = []
    respetadas = []
    for asignacion in candidato or []:
        clave = (
            obtener_valor(asignacion, "id_empleado"),
            obtener_valor(asignacion, "id_turno"),
        )
        preferencia = preferencias.get(clave)
        if obtener_valor(preferencia, "tipo_preferencia") == "EVITAR":
            incumplidas.append(
                {
                    "id_empleado": clave[0],
                    "id_turno": clave[1],
                    "peso": int(obtener_valor(preferencia, "peso", 1) or 1),
                }
            )
        elif obtener_valor(preferencia, "tipo_preferencia") == "PREFERIDO":
            respetadas.append(
                {
                    "id_empleado": clave[0],
                    "id_turno": clave[1],
                    "peso": int(obtener_valor(preferencia, "peso", 1) or 1),
                }
            )

    penalizacion = sum(item["peso"] for item in incumplidas)
    considerar_preferencias = reglas.get("considerar_preferencias", True)
    penalizacion_aplicada = penalizacion if considerar_preferencias else 0
    return {
        "valido": not incumplidas or not considerar_preferencias,
        "penalizacion": penalizacion,
        "penalizacion_aplicada": penalizacion_aplicada,
        "mensaje": "Preferencias desactivadas para esta ejecución"
        if not considerar_preferencias
        else "Preferencias blandas respetadas"
        if not incumplidas
        else "Existen asignaciones en turnos que el empleado prefiere evitar",
        "incumplidas": incumplidas if considerar_preferencias else [],
        "respetadas": respetadas if considerar_preferencias else [],
    }


def _calcular_equidad_carga(candidato, datos, reglas):
    """Mide balance de horas, noches y fines de semana entre empleados activos."""

    empleados = [
        empleado
        for empleado in datos.get("empleados", []) or []
        if obtener_valor(empleado, "activo", False)
    ]
    turnos = {
        obtener_valor(turno, "id_turno"): turno
        for turno in datos.get("turnos", []) or []
    }
    if not empleados:
        return {
            "balance_carga": 0,
            "balance_carga_aplicado": 0,
            "desviacion_horas": 0,
            "desviacion_horas_aplicada": 0,
            "distribucion_noches": {},
            "noches_excesivas": 0,
            "noches_excesivas_aplicadas": 0,
            "fines_semana_excesivos": 0,
            "fines_semana_excesivos_aplicados": 0,
            "empleados_sobrecargados": [],
        }

    horas = Counter()
    noches = Counter()
    fines_semana = Counter()
    for asignacion in candidato or []:
        id_empleado = obtener_valor(asignacion, "id_empleado")
        turno = turnos.get(obtener_valor(asignacion, "id_turno"))
        if not turno:
            continue
        duracion = float(obtener_valor(turno, "duracion_horas", 0) or 0)
        horas[id_empleado] += duracion
        nombre_turno = str(obtener_valor(turno, "nombre", "") or "").lower()
        inicio = obtener_valor(turno, "hora_inicio", None)
        es_noche = (
            "noche" in nombre_turno
            or bool(obtener_valor(turno, "cruza_medianoche", False))
            or (hasattr(inicio, "hour") and inicio.hour >= 18)
        )
        if es_noche:
            noches[id_empleado] += 1
        try:
            fecha = obtener_valor(asignacion, "fecha")
            if hasattr(fecha, "isoweekday"):
                dia = fecha.isoweekday()
            else:
                from services.ia.restricciones import normalizar_fecha

                dia = normalizar_fecha(fecha).isoweekday()
            if dia >= 6:
                fines_semana[id_empleado] += 1
        except (TypeError, ValueError):
            pass

    grupos = defaultdict(list)
    for empleado in empleados:
        grupos[
            (
                obtener_valor(empleado, "id_cargo"),
                obtener_valor(empleado, "id_area"),
            )
        ].append(empleado)

    ids = [obtener_valor(empleado, "id_empleado") for empleado in empleados]
    balance_carga = 0.0
    desviacion_horas = 0.0
    empleados_sobrecargados = []
    for empleados_grupo in grupos.values():
        ids_grupo = [
            obtener_valor(empleado, "id_empleado") for empleado in empleados_grupo
        ]
        horas_grupo = [float(horas[id_empleado]) for id_empleado in ids_grupo]
        if any(horas_grupo):
            balance_carga += max(horas_grupo) - min(horas_grupo)
            for empleado in empleados_grupo:
                id_empleado = obtener_valor(empleado, "id_empleado")
                contratadas = float(obtener_valor(empleado, "horas_contratadas", 0) or 0)
                asignadas = float(horas[id_empleado])
                if contratadas:
                    desviacion_horas += abs(contratadas - asignadas) / max(contratadas, 1)

        for empleado in empleados_grupo:
            id_empleado = obtener_valor(empleado, "id_empleado")
            maximas = float(obtener_valor(empleado, "horas_maximas_semana", 0) or 0)
            asignadas = float(horas[id_empleado])
            if maximas and asignadas > maximas * 0.9:
                empleados_sobrecargados.append(id_empleado)

    max_noches_semana = reglas.get("max_noches_semana", 2)
    max_turnos_fin_semana = reglas.get("max_turnos_fin_semana", 1)
    noches_excesivas = sum(
        max(0, cantidad - max_noches_semana) for cantidad in noches.values()
    )
    fines_semana_excesivos = sum(
        max(0, cantidad - max_turnos_fin_semana)
        for cantidad in fines_semana.values()
    )
    aplicar_equidad = reglas.get("priorizar_equidad", True)
    return {
        "balance_carga": round(float(balance_carga), 2),
        "balance_carga_aplicado": (
            round(float(balance_carga), 2) if aplicar_equidad else 0
        ),
        "desviacion_horas": round(float(desviacion_horas), 2),
        "desviacion_horas_aplicada": (
            round(float(desviacion_horas), 2) if aplicar_equidad else 0
        ),
        "distribucion_noches": {
            str(id_empleado): noches[id_empleado] for id_empleado in ids
        },
        "noches_excesivas": int(noches_excesivas),
        "noches_excesivas_aplicadas": int(noches_excesivas) if aplicar_equidad else 0,
        "fines_semana_excesivos": int(fines_semana_excesivos),
        "fines_semana_excesivos_aplicados": (
            int(fines_semana_excesivos) if aplicar_equidad else 0
        ),
        "empleados_sobrecargados": empleados_sobrecargados,
    }


def _reglas(datos):
    reglas = default_generation_rules()
    if isinstance(datos, dict) and isinstance(datos.get("reglas"), dict):
        reglas.update(datos["reglas"])
    return reglas
