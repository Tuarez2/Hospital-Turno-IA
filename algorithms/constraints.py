"""Restricciones duras usadas al construir horarios candidatos."""

from datetime import date, datetime


def obtener_valor(entidad, campo, predeterminado=None):
    """Lee indistintamente diccionarios u objetos de modelo."""

    if isinstance(entidad, dict):
        return entidad.get(campo, predeterminado)
    return getattr(entidad, campo, predeterminado)


def normalizar_fecha(valor):
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    if isinstance(valor, str):
        return datetime.strptime(valor, "%Y-%m-%d").date()
    raise ValueError("La fecha debe usar el formato YYYY-MM-DD")


def empleado_activo(empleado):
    return bool(empleado and obtener_valor(empleado, "activo", False))


def cargo_compatible(empleado, id_cargo):
    return empleado is not None and obtener_valor(empleado, "id_cargo") == id_cargo


def area_compatible(empleado, id_area):
    if id_area is None:
        return True
    return empleado is not None and obtener_valor(empleado, "id_area") == id_area


def empleado_disponible(empleado, fecha, id_turno, disponibilidades):
    """Ausencia de registro significa disponibilidad; un ``false`` bloquea."""

    if empleado is None:
        return False
    id_empleado = obtener_valor(empleado, "id_empleado")
    fecha = normalizar_fecha(fecha)
    for disponibilidad in disponibilidades:
        if (
            obtener_valor(disponibilidad, "id_empleado") == id_empleado
            and normalizar_fecha(obtener_valor(disponibilidad, "fecha")) == fecha
            and obtener_valor(disponibilidad, "id_turno") == id_turno
        ):
            return bool(obtener_valor(disponibilidad, "disponible", True))
    return True


def sin_duplicidad_mismo_turno(asignacion, asignaciones):
    clave = (
        obtener_valor(asignacion, "id_empleado"),
        normalizar_fecha(obtener_valor(asignacion, "fecha")),
        obtener_valor(asignacion, "id_turno"),
    )
    return all(
        (
            obtener_valor(existente, "id_empleado"),
            normalizar_fecha(obtener_valor(existente, "fecha")),
            obtener_valor(existente, "id_turno"),
        )
        != clave
        for existente in asignaciones
    )


def fecha_en_rango(fecha, fecha_inicio, fecha_fin):
    fecha = normalizar_fecha(fecha)
    return normalizar_fecha(fecha_inicio) <= fecha <= normalizar_fecha(fecha_fin)


def validar_asignacion(
    asignacion,
    empleado,
    disponibilidades,
    asignaciones_existentes,
    fecha_inicio,
    fecha_fin,
):
    """Valida todas las restricciones duras de una asignación individual."""

    return all(
        (
            empleado_activo(empleado),
            cargo_compatible(empleado, obtener_valor(asignacion, "id_cargo")),
            area_compatible(empleado, obtener_valor(asignacion, "id_area")),
            empleado_disponible(
                empleado,
                obtener_valor(asignacion, "fecha"),
                obtener_valor(asignacion, "id_turno"),
                disponibilidades,
            ),
            sin_duplicidad_mismo_turno(asignacion, asignaciones_existentes),
            fecha_en_rango(
                obtener_valor(asignacion, "fecha"), fecha_inicio, fecha_fin
            ),
        )
    )
