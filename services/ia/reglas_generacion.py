"""Configuración validada de reglas de generación IA.

Centraliza los valores predeterminados y la validación de reglas ajustables por
ejecución para evitar lecturas dispersas de parámetros sin validar.
"""

DEFAULT_GENERATION_RULES = {
    "descanso_minimo_horas": 12,
    "considerar_preferencias": True,
    "priorizar_equidad": True,
    "max_noches_semana": 2,
    "max_turnos_fin_semana": 1,
}

MANDATORY_RESTRICTIONS = (
    "empleado_activo",
    "turno_activo",
    "empleado_compatible_con_requerimiento",
    "compatibilidad_area",
    "respetar_permisos_aprobados",
    "respetar_disponibilidad",
    "no_doble_turno_mismo_dia",
    "no_solapamiento_turnos",
    "no_exceder_horas_maximas",
    "validar_descanso_minimo",
    "cubrir_requerimientos_por_cargo",
)


class GenerationRulesValidationError(ValueError):
    """Error controlado para reglas inválidas en la generación."""

    def __init__(self, message, error_code="INVALID_RULES"):
        super().__init__(message)
        self.message = message
        self.error_code = error_code


def default_generation_rules():
    """Devuelve una copia de las reglas predeterminadas vigentes."""

    return dict(DEFAULT_GENERATION_RULES)


def normalize_generation_rules(value):
    """Valida y normaliza reglas ajustables por ejecución."""

    if value is None:
        return default_generation_rules()
    if not isinstance(value, dict):
        raise GenerationRulesValidationError(
            "El campo reglas debe ser un objeto JSON"
        )

    unknown = set(value) - set(DEFAULT_GENERATION_RULES)
    if unknown:
        raise GenerationRulesValidationError(
            "Campos no permitidos en reglas: " + ", ".join(sorted(unknown))
        )

    normalized = default_generation_rules()
    normalized["descanso_minimo_horas"] = _normalize_int_range(
        value.get("descanso_minimo_horas", normalized["descanso_minimo_horas"]),
        "reglas.descanso_minimo_horas",
        8,
        24,
    )
    normalized["considerar_preferencias"] = _normalize_boolean(
        value.get(
            "considerar_preferencias",
            normalized["considerar_preferencias"],
        ),
        "reglas.considerar_preferencias",
    )
    normalized["priorizar_equidad"] = _normalize_boolean(
        value.get("priorizar_equidad", normalized["priorizar_equidad"]),
        "reglas.priorizar_equidad",
    )
    normalized["max_noches_semana"] = _normalize_int_range(
        value.get("max_noches_semana", normalized["max_noches_semana"]),
        "reglas.max_noches_semana",
        0,
        7,
    )
    normalized["max_turnos_fin_semana"] = _normalize_int_range(
        value.get(
            "max_turnos_fin_semana",
            normalized["max_turnos_fin_semana"],
        ),
        "reglas.max_turnos_fin_semana",
        0,
        2,
    )
    return normalized


def rules_from_stored_payload(payload):
    """Lee reglas guardadas desde JSON histórico con fallback seguro."""

    if not isinstance(payload, dict):
        return default_generation_rules()
    try:
        return normalize_generation_rules(payload.get("reglas"))
    except GenerationRulesValidationError:
        return default_generation_rules()


def _normalize_boolean(value, field_name):
    if not isinstance(value, bool):
        raise GenerationRulesValidationError(f"{field_name} debe ser booleano")
    return value


def _normalize_int_range(value, field_name, minimum, maximum):
    if isinstance(value, bool) or not isinstance(value, int):
        raise GenerationRulesValidationError(
            f"{field_name} debe ser un entero entre {minimum} y {maximum}"
        )
    if value < minimum or value > maximum:
        raise GenerationRulesValidationError(
            f"{field_name} debe estar entre {minimum} y {maximum}"
        )
    return value
