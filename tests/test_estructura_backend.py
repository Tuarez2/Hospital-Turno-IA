"""Pruebas de humo para imports y registro de rutas del backend vigente."""

import importlib

from app import app


MODULOS_FUNCIONALES = [
    "models.rol",
    "models.usuario",
    "models.area",
    "models.cargo",
    "models.empleado",
    "models.turno",
    "models.disponibilidad",
    "models.requerimiento_turno",
    "models.preferencia_turno",
    "models.horario",
    "models.horario_detalle",
    "services.auth_service",
    "services.rol_service",
    "services.usuario_service",
    "services.area_service",
    "services.cargo_service",
    "services.empleado_service",
    "services.turno_service",
    "services.disponibilidad_service",
    "services.requerimiento_service",
    "services.preferencia_service",
    "services.horario_service",
    "services.ia",
    "services.ia.horario_ia_service",
    "services.ia.excepciones",
    "services.ia.data_loader",
    "services.ia.restricciones",
    "services.ia.evaluacion",
    "services.ia.algoritmo_genetico",
    "services.ia.result_serializer",
]

RUTAS_REQUERIDAS = {
    "/api/auth/login",
    "/api/auth/register",
    "/api/roles",
    "/api/usuarios",
    "/api/areas",
    "/api/cargos",
    "/api/empleados",
    "/api/turnos",
    "/api/disponibilidades",
    "/api/requerimientos",
    "/api/preferencias-turno",
    "/api/horarios",
    "/api/ia/generar-horario",
}

RUTAS_ELIMINADAS = {
    "/api/horarios/generar",
    "/api/horarios/borrador-actual",
    "/api/generador-ia/datos-base",
    "/api/generador-ia/generar-borrador",
}


def test_modulos_funcionales_se_pueden_importar():
    for module_name in MODULOS_FUNCIONALES:
        assert importlib.import_module(module_name) is not None


def test_rutas_funcionales_estan_registradas_sin_duplicados():
    rules = {rule.rule for rule in app.url_map.iter_rules()}
    assert RUTAS_REQUERIDAS <= rules
    assert RUTAS_ELIMINADAS.isdisjoint(rules)

    method_rules = []
    for rule in app.url_map.iter_rules():
        for method in rule.methods - {"HEAD", "OPTIONS"}:
            method_rules.append((method, rule.rule))
    assert len(method_rules) == len(set(method_rules))
