"""Funcion objetivo para el MVP academico de optimizacion.

El fitness es una penalizacion: mientras menor sea el puntaje, mejor es la
solucion. Los pesos quedan centralizados para facilitar ajustes posteriores.
"""

from collections import Counter

from services.ia.constraints import (
    cubrir_requerimientos_por_cargo,
    empleado_activo,
    empleado_compatible_con_requerimiento,
    no_exceder_horas_maximas,
    no_doble_turno_mismo_dia,
    no_solapamiento_turnos,
    obtener_valor,
    respetar_disponibilidad,
    respetar_permisos_aprobados,
    validar_descanso_minimo,
)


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
}


def evaluar_horario(candidato, datos):
    empleados_activos = empleado_activo(candidato, datos)
    compatibilidad = empleado_compatible_con_requerimiento(candidato, datos)
    solapamientos = no_solapamiento_turnos(candidato, datos)
    doble_turno_dia = no_doble_turno_mismo_dia(candidato, datos)
    disponibilidad = respetar_disponibilidad(candidato, datos)
    permisos_aprobados = respetar_permisos_aprobados(candidato, datos)
    cobertura = cubrir_requerimientos_por_cargo(candidato, datos)
    horas = no_exceder_horas_maximas(candidato, datos)
    descanso = validar_descanso_minimo(candidato, datos)
    preferencias = _evaluar_preferencias(candidato, datos)
    desequilibrio = _calcular_desequilibrio_carga(candidato, datos)

    conflictos_duros = (
        empleados_activos["penalizacion"]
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
        "preferencias_incumplidas": preferencias["penalizacion"]
        * PESOS["preferencias_incumplidas"],
        "desequilibrio_carga": desequilibrio * PESOS["desequilibrio_carga"],
    }
    fitness = sum(componentes.values())

    return {
        "fitness": round(float(fitness), 2),
        "componentes": {k: round(float(v), 2) for k, v in componentes.items()},
        "resumen": {
            "conflictos": int(conflictos_duros),
            "exceso_horas": round(float(horas["penalizacion"]), 2),
            "preferencias_incumplidas": int(preferencias["penalizacion"]),
            "cobertura_incumplida": int(cobertura["penalizacion"]),
            "descanso_incumplido": int(descanso["penalizacion"]),
            "desequilibrio_carga": round(float(desequilibrio), 2),
        },
        "restricciones": {
            "empleado_activo": empleados_activos,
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


def _evaluar_preferencias(candidato, datos):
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

    penalizacion = sum(item["peso"] for item in incumplidas)
    return {
        "valido": not incumplidas,
        "penalizacion": penalizacion,
        "mensaje": "Preferencias blandas respetadas"
        if not incumplidas
        else "Existen asignaciones en turnos que el empleado prefiere evitar",
        "incumplidas": incumplidas,
    }


def _calcular_desequilibrio_carga(candidato, datos):
    ids_activos = [
        obtener_valor(empleado, "id_empleado")
        for empleado in datos.get("empleados", []) or []
        if obtener_valor(empleado, "activo", False)
    ]
    if not ids_activos:
        return 0
    carga = Counter()
    for asignacion in candidato or []:
        id_empleado = obtener_valor(asignacion, "id_empleado")
        if id_empleado in ids_activos:
            carga[id_empleado] += 1
    cargas = [carga[id_empleado] for id_empleado in ids_activos]
    return max(cargas) - min(cargas)
