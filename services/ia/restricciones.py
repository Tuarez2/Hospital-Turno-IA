"""Restricciones testeables para evaluar candidatos de horarios.

Este módulo pertenece a la capa de IA. Cada función retorna un diccionario
uniforme para que el fitness pueda sumar penalizaciones y la API pueda explicar
por qué una propuesta no es ideal.
"""

from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta


def obtener_valor(entidad, campo, predeterminado=None):
    """Lee atributos de modelos SQLAlchemy o claves de diccionarios por igual."""

    if isinstance(entidad, dict):
        return entidad.get(campo, predeterminado)
    return getattr(entidad, campo, predeterminado)


def normalizar_fecha(valor):
    """Convierte fechas de entrada al tipo date usado por restricciones."""

    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    if isinstance(valor, str):
        return datetime.strptime(valor, "%Y-%m-%d").date()
    raise ValueError("La fecha debe usar el formato YYYY-MM-DD")


def _normalizar_candidato(candidato):
    """Acepta un candidato individual o una lista y devuelve siempre lista."""

    if candidato is None:
        return []
    if isinstance(candidato, dict):
        return [candidato]
    return list(candidato)


def _resultado(valido, penalizacion, mensaje, **extra):
    """Construye el contrato común que consume la función de evaluación."""

    data = {
        "valido": bool(valido),
        "penalizacion": float(penalizacion),
        "mensaje": mensaje,
    }
    data.update(extra)
    return data


def _indice_por_id(items, campo):
    return {obtener_valor(item, campo): item for item in items or []}


def _turno_intervalo(fecha, turno):
    """Calcula intervalo real de un turno, incluyendo cruces de medianoche."""

    inicio = datetime.combine(fecha, obtener_valor(turno, "hora_inicio", time(0)))
    fin = datetime.combine(fecha, obtener_valor(turno, "hora_fin", time(0)))
    if obtener_valor(turno, "cruza_medianoche", False) or fin <= inicio:
        fin += timedelta(days=1)
    return inicio, fin


def empleado_activo(candidato, datos):
    """Valida que cada asignacion use un empleado activo existente."""

    empleados = _indice_por_id(datos.get("empleados", []), "id_empleado")
    conflictos = []
    for asignacion in _normalizar_candidato(candidato):
        id_empleado = obtener_valor(asignacion, "id_empleado")
        empleado = empleados.get(id_empleado)
        if empleado is None or not obtener_valor(empleado, "activo", False):
            conflictos.append(
                {
                    "id_empleado": id_empleado,
                    "fecha": obtener_valor(asignacion, "fecha"),
                    "id_turno": obtener_valor(asignacion, "id_turno"),
                }
            )
    return _resultado(
        not conflictos,
        len(conflictos),
        "Todos los empleados asignados estan activos"
        if not conflictos
        else "Existen asignaciones con empleados inexistentes o inactivos",
        conflictos=conflictos,
    )


def turno_activo(candidato, datos):
    """Valida que cada asignacion use un turno activo cargado para planificar."""

    turnos = _indice_por_id(datos.get("turnos", []), "id_turno")
    conflictos = []
    for asignacion in _normalizar_candidato(candidato):
        id_turno = obtener_valor(asignacion, "id_turno")
        turno = turnos.get(id_turno)
        if turno is None or not obtener_valor(turno, "activo", False):
            conflictos.append(
                {
                    "id_turno": id_turno,
                    "fecha": obtener_valor(asignacion, "fecha"),
                    "id_empleado": obtener_valor(asignacion, "id_empleado"),
                }
            )
    return _resultado(
        not conflictos,
        len(conflictos),
        "Todos los turnos asignados estan activos"
        if not conflictos
        else "Existen asignaciones con turnos inexistentes o inactivos",
        conflictos=conflictos,
    )


def empleado_compatible_con_requerimiento(candidato, datos):
    """Valida cargo, area y coherencia basica contra el requerimiento."""

    empleados = _indice_por_id(datos.get("empleados", []), "id_empleado")
    requerimientos = _indice_por_id(
        datos.get("requerimientos", []), "id_requerimiento"
    )
    conflictos = []

    for asignacion in _normalizar_candidato(candidato):
        empleado = empleados.get(obtener_valor(asignacion, "id_empleado"))
        requerimiento = requerimientos.get(
            obtener_valor(asignacion, "id_requerimiento")
        )
        if empleado is None:
            continue

        id_cargo = obtener_valor(asignacion, "id_cargo")
        id_area = obtener_valor(asignacion, "id_area")
        if requerimiento is not None:
            id_cargo = obtener_valor(requerimiento, "id_cargo")
            id_area = obtener_valor(requerimiento, "id_area")
            if (
                obtener_valor(requerimiento, "id_turno")
                != obtener_valor(asignacion, "id_turno")
                or normalizar_fecha(obtener_valor(requerimiento, "fecha"))
                != normalizar_fecha(obtener_valor(asignacion, "fecha"))
            ):
                conflictos.append(
                    {
                        "id_empleado": obtener_valor(asignacion, "id_empleado"),
                        "id_requerimiento": obtener_valor(
                            asignacion, "id_requerimiento"
                        ),
                        "motivo": "La asignacion no coincide con fecha/turno del requerimiento",
                    }
                )
                continue

        empleado_area = obtener_valor(empleado, "id_area")
        if obtener_valor(empleado, "id_cargo") != id_cargo or (
            id_area is not None and empleado_area is not None and empleado_area != id_area
        ):
            conflictos.append(
                {
                    "id_empleado": obtener_valor(asignacion, "id_empleado"),
                    "id_requerimiento": obtener_valor(
                        asignacion, "id_requerimiento"
                    ),
                    "id_cargo": id_cargo,
                    "id_area": id_area,
                }
            )

    return _resultado(
        not conflictos,
        len(conflictos),
        "Los empleados son compatibles con cargo/area requeridos"
        if not conflictos
        else "Existen empleados incompatibles con el requerimiento asignado",
        conflictos=conflictos,
    )


def no_solapamiento_turnos(candidato, datos):
    """Impide que un empleado tenga dos turnos iguales o solapados."""

    turnos = _indice_por_id(datos.get("turnos", []), "id_turno")
    por_empleado = defaultdict(list)
    conflictos = []

    for asignacion in _normalizar_candidato(candidato):
        id_turno = obtener_valor(asignacion, "id_turno")
        turno = turnos.get(id_turno)
        if turno is None:
            continue
        fecha = normalizar_fecha(obtener_valor(asignacion, "fecha"))
        inicio, fin = _turno_intervalo(fecha, turno)
        por_empleado[obtener_valor(asignacion, "id_empleado")].append(
            (inicio, fin, asignacion)
        )

    for id_empleado, intervalos in por_empleado.items():
        intervalos.sort(key=lambda item: item[0])
        for anterior, actual in zip(intervalos, intervalos[1:]):
            if actual[0] < anterior[1]:
                conflictos.append(
                    {
                        "id_empleado": id_empleado,
                        "fecha": obtener_valor(actual[2], "fecha"),
                        "id_turno": obtener_valor(actual[2], "id_turno"),
                    }
                )

    return _resultado(
        not conflictos,
        len(conflictos),
        "No hay turnos solapados por empleado"
        if not conflictos
        else "Existen empleados asignados a turnos solapados",
        conflictos=conflictos,
    )


def no_doble_turno_mismo_dia(candidato, datos):
    """Impide que un empleado tenga mas de una asignacion en la misma fecha."""

    asignaciones_por_dia = defaultdict(list)
    conflictos = []

    for asignacion in _normalizar_candidato(candidato):
        clave = (
            obtener_valor(asignacion, "id_empleado"),
            normalizar_fecha(obtener_valor(asignacion, "fecha")),
        )
        asignaciones_por_dia[clave].append(asignacion)

    for (id_empleado, fecha), asignaciones in asignaciones_por_dia.items():
        if len(asignaciones) <= 1:
            continue
        for asignacion in asignaciones[1:]:
            conflictos.append(
                {
                    "id_empleado": id_empleado,
                    "fecha": fecha.isoformat(),
                    "id_turno": obtener_valor(asignacion, "id_turno"),
                }
            )

    return _resultado(
        not conflictos,
        len(conflictos),
        "No hay empleados con mas de un turno en la misma fecha"
        if not conflictos
        else "Existen empleados con mas de un turno en la misma fecha",
        conflictos=conflictos,
    )


def no_exceder_horas_maximas(candidato, datos):
    """Controla horas maximas semanales por empleado."""

    empleados = _indice_por_id(datos.get("empleados", []), "id_empleado")
    turnos = _indice_por_id(datos.get("turnos", []), "id_turno")
    horas_por_semana = defaultdict(float)
    excesos = []

    for asignacion in _normalizar_candidato(candidato):
        fecha = normalizar_fecha(obtener_valor(asignacion, "fecha"))
        id_empleado = obtener_valor(asignacion, "id_empleado")
        turno = turnos.get(obtener_valor(asignacion, "id_turno"))
        if turno is None:
            continue
        duracion = obtener_valor(turno, "duracion_horas", 0) or 0
        semana = fecha.isocalendar()[:2]
        horas_por_semana[(id_empleado, semana)] += float(duracion)

    for (id_empleado, semana), horas in horas_por_semana.items():
        empleado = empleados.get(id_empleado)
        maximo = obtener_valor(empleado, "horas_maximas_semana", None)
        if maximo is not None and horas > float(maximo):
            excesos.append(
                {
                    "id_empleado": id_empleado,
                    "semana": f"{semana[0]}-W{semana[1]:02d}",
                    "horas": round(horas, 2),
                    "maximo": float(maximo),
                    "exceso": round(horas - float(maximo), 2),
                }
            )

    penalizacion = sum(item["exceso"] for item in excesos)
    return _resultado(
        not excesos,
        penalizacion,
        "Ningun empleado excede sus horas maximas semanales"
        if not excesos
        else "Existen empleados con exceso de horas semanales",
        excesos=excesos,
    )


def respetar_disponibilidad(candidato, datos):
    """Una excepcion administrativa explicita en false bloquea la asignacion.

    La ausencia de registro no se interpreta como falta de disponibilidad: un
    empleado activo y compatible es asignable por defecto. Un registro en true
    solo confirma que no hay bloqueo administrativo para ese turno.
    """

    disponibilidades = datos.get("disponibilidades", []) or []
    indice = {}
    for disponibilidad in disponibilidades:
        clave = (
            obtener_valor(disponibilidad, "id_empleado"),
            normalizar_fecha(obtener_valor(disponibilidad, "fecha")),
            obtener_valor(disponibilidad, "id_turno"),
        )
        indice[clave] = bool(obtener_valor(disponibilidad, "disponible", True))

    conflictos = []
    for asignacion in _normalizar_candidato(candidato):
        clave = (
            obtener_valor(asignacion, "id_empleado"),
            normalizar_fecha(obtener_valor(asignacion, "fecha")),
            obtener_valor(asignacion, "id_turno"),
        )
        if clave in indice and not indice[clave]:
            conflictos.append(
                {
                    "id_empleado": clave[0],
                    "fecha": clave[1].isoformat(),
                    "id_turno": clave[2],
                }
            )

    return _resultado(
        not conflictos,
        len(conflictos),
        "Todas las asignaciones respetan restricciones administrativas de disponibilidad"
        if not conflictos
        else "Existen asignaciones bloqueadas por restricciones administrativas de disponibilidad",
        conflictos=conflictos,
    )


def respetar_permisos_aprobados(candidato, datos):
    """Un permiso aprobado bloquea asignaciones durante todo su rango."""

    permisos = datos.get("permisos_aprobados", []) or []
    empleados = _indice_por_id(datos.get("empleados", []), "id_empleado")
    turnos = _indice_por_id(datos.get("turnos", []), "id_turno")
    bloqueos = defaultdict(list)
    for permiso in permisos:
        id_empleado = obtener_valor(permiso, "id_empleado")
        fecha_inicio = normalizar_fecha(obtener_valor(permiso, "fecha_inicio"))
        fecha_fin = normalizar_fecha(obtener_valor(permiso, "fecha_fin"))
        bloqueos[id_empleado].append((fecha_inicio, fecha_fin, permiso))

    conflictos = []
    for asignacion in _normalizar_candidato(candidato):
        id_empleado = obtener_valor(asignacion, "id_empleado")
        fecha = normalizar_fecha(obtener_valor(asignacion, "fecha"))
        for fecha_inicio, fecha_fin, permiso in bloqueos.get(id_empleado, []):
            if fecha_inicio <= fecha <= fecha_fin:
                conflictos.append(
                    {
                        "id_empleado": id_empleado,
                        "fecha": fecha.isoformat(),
                        "id_turno": obtener_valor(asignacion, "id_turno"),
                        "id_permiso": obtener_valor(permiso, "id_permiso"),
                        "fecha_inicio": fecha_inicio.isoformat(),
                        "fecha_fin": fecha_fin.isoformat(),
                    }
                )
                break

    requerimientos_bloqueados = []
    for requerimiento in datos.get("requerimientos", []) or []:
        fecha = normalizar_fecha(obtener_valor(requerimiento, "fecha"))
        id_turno = obtener_valor(requerimiento, "id_turno")
        if id_turno not in turnos:
            continue
        id_cargo = obtener_valor(requerimiento, "id_cargo")
        id_area = obtener_valor(requerimiento, "id_area")
        compatibles = []
        for empleado in datos.get("empleados", []) or []:
            if not obtener_valor(empleado, "activo", False):
                continue
            empleado_area = obtener_valor(empleado, "id_area")
            if obtener_valor(empleado, "id_cargo") != id_cargo:
                continue
            if id_area is not None and empleado_area is not None and empleado_area != id_area:
                continue
            compatibles.append(empleado)
        if not compatibles:
            continue

        bloqueados = []
        for empleado in compatibles:
            id_empleado = obtener_valor(empleado, "id_empleado")
            tiene_permiso = any(
                fecha_inicio <= fecha <= fecha_fin
                for fecha_inicio, fecha_fin, _ in bloqueos.get(id_empleado, [])
            )
            if tiene_permiso:
                bloqueados.append(id_empleado)
        if len(bloqueados) == len(compatibles):
            requerimientos_bloqueados.append(
                {
                    "id_requerimiento": obtener_valor(
                        requerimiento, "id_requerimiento"
                    ),
                    "fecha": fecha.isoformat(),
                    "id_turno": id_turno,
                    "id_cargo": id_cargo,
                    "id_area": id_area,
                    "empleados_bloqueados": bloqueados,
                }
            )

    penalizacion = len(conflictos) + len(requerimientos_bloqueados)
    return _resultado(
        not conflictos and not requerimientos_bloqueados,
        penalizacion,
        "Las asignaciones respetan permisos aprobados"
        if not conflictos and not requerimientos_bloqueados
        else "Existen asignaciones o requerimientos bloqueados por permisos aprobados",
        conflictos=conflictos,
        requerimientos_bloqueados=requerimientos_bloqueados,
    )


def cubrir_requerimientos_por_cargo(candidato, datos):
    """Compara cobertura contra requerimientos activos por fecha, turno y cargo."""

    requerimientos = datos.get("requerimientos", []) or []
    if not requerimientos:
        return _resultado(
            True,
            0,
            "No hay requerimientos activos para contrastar cobertura",
            faltantes=[],
        )

    cobertura = Counter()
    for asignacion in _normalizar_candidato(candidato):
        clave = (
            normalizar_fecha(obtener_valor(asignacion, "fecha")),
            obtener_valor(asignacion, "id_turno"),
            obtener_valor(asignacion, "id_cargo"),
            obtener_valor(asignacion, "id_area"),
        )
        cobertura[clave] += 1

    faltantes = []
    for requerimiento in requerimientos:
        clave = (
            normalizar_fecha(obtener_valor(requerimiento, "fecha")),
            obtener_valor(requerimiento, "id_turno"),
            obtener_valor(requerimiento, "id_cargo"),
            obtener_valor(requerimiento, "id_area"),
        )
        requerido = int(obtener_valor(requerimiento, "cantidad_requerida", 0) or 0)
        asignado = cobertura[clave]
        if asignado < requerido:
            faltantes.append(
                {
                    "id_requerimiento": obtener_valor(
                        requerimiento, "id_requerimiento"
                    ),
                    "fecha": clave[0].isoformat(),
                    "id_turno": clave[1],
                    "id_cargo": clave[2],
                    "id_area": clave[3],
                    "requerido": requerido,
                    "asignado": asignado,
                    "faltantes": requerido - asignado,
                }
            )

    penalizacion = sum(item["faltantes"] for item in faltantes)
    return _resultado(
        not faltantes,
        penalizacion,
        "Todos los requerimientos por cargo estan cubiertos"
        if not faltantes
        else "Hay requerimientos por cargo sin cubrir",
        faltantes=faltantes,
    )


def validar_descanso_minimo(candidato, datos):
    """Valida descanso minimo entre el fin de un turno y el inicio del siguiente."""

    descanso_minimo = float(datos.get("descanso_minimo_horas", 12))
    turnos = _indice_por_id(datos.get("turnos", []), "id_turno")
    por_empleado = defaultdict(list)
    conflictos = []

    for asignacion in _normalizar_candidato(candidato):
        turno = turnos.get(obtener_valor(asignacion, "id_turno"))
        if turno is None:
            continue
        fecha = normalizar_fecha(obtener_valor(asignacion, "fecha"))
        inicio, fin = _turno_intervalo(fecha, turno)
        por_empleado[obtener_valor(asignacion, "id_empleado")].append(
            (inicio, fin, asignacion)
        )

    for id_empleado, intervalos in por_empleado.items():
        intervalos.sort(key=lambda item: item[0])
        for anterior, actual in zip(intervalos, intervalos[1:]):
            descanso = (actual[0] - anterior[1]).total_seconds() / 3600
            if descanso < descanso_minimo:
                conflictos.append(
                    {
                        "id_empleado": id_empleado,
                        "fecha_anterior": obtener_valor(anterior[2], "fecha"),
                        "id_turno_anterior": obtener_valor(anterior[2], "id_turno"),
                        "fecha_siguiente": obtener_valor(actual[2], "fecha"),
                        "id_turno_siguiente": obtener_valor(actual[2], "id_turno"),
                        "descanso_horas": round(descanso, 2),
                        "minimo_horas": descanso_minimo,
                    }
                )

    return _resultado(
        not conflictos,
        len(conflictos),
        "Se respeta el descanso minimo entre turnos"
        if not conflictos
        else "Hay empleados sin descanso minimo entre turnos",
        conflictos=conflictos,
    )
