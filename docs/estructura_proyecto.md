# Estructura del proyecto

OptiShift AI usa una arquitectura Flask por capas. El flujo habitual es
`routes -> controllers -> services -> models`. El flujo oficial de IA entra por
`POST /api/ia/generar-horario`, usa `services/ia/` y, cuando
`guardar_resultado=true`, persiste una propuesta como `Horario` y
`HorarioDetalle`.

```text
OptiShift_AI/
├── app.py                    # Application factory y blueprints
├── config.py                 # Entorno, sesión y SQLAlchemy
├── algorithms/               # Cromosoma, restricciones, fitness y scheduler
├── controllers/              # Adaptación de servicios a respuestas HTTP
├── database/                 # Conexión, migraciones, seed y datos demo
├── docs/                     # Contratos y guías técnicas
├── middleware/               # Autenticación, roles y validación transversal
├── models/                   # Modelos SQLAlchemy y relaciones
├── routes/                   # Blueprints HTTP
├── services/                 # Reglas de negocio y persistencia
├── static/                   # Assets activos de la UI Flask vigente
├── templates/                # Templates activos renderizados por frontend_routes
├── tests/                    # Pruebas unitarias, API, algoritmo e integración
└── utils/                    # JSON, seguridad, validación y parsing de request
```

## Módulos funcionales

| Módulo | Modelo | Servicio | Controlador | Blueprint | Prueba |
| --- | --- | --- | --- | --- | --- |
| Autenticación y roles | `rol.py`, `usuario.py` | `auth_service.py` | `auth_controller.py` | `auth_routes.py` | `test_auth.py` |
| Áreas | `area.py` | `area_service.py` | `areas_controller.py` | `areas_routes.py` | `test_areas.py` |
| Cargos | `cargo.py` | `cargo_service.py` | `cargos_controller.py` | `cargos_routes.py` | `test_cargos.py` |
| Empleados | `empleado.py` | `empleado_service.py` | `empleados_controller.py` | `empleados_routes.py` | `test_empleados.py` |
| Turnos | `turno.py` | `turno_service.py` | `turnos_controller.py` | `turnos_routes.py` | `test_turnos.py` |
| Disponibilidades | `disponibilidad.py` | `disponibilidad_service.py` | `disponibilidades_controller.py` | `disponibilidades_routes.py` | `test_disponibilidades.py` |
| Requerimientos | `requerimiento_turno.py` | `requerimiento_service.py` | `requerimientos_controller.py` | `requerimientos_routes.py` | `test_requerimientos.py` |
| Preferencias | `preferencia_turno.py` | `preferencia_service.py` | `preferencias_controller.py` | `preferencias_routes.py` | `test_preferencias_turno.py` |
| Horarios y detalles | `horario.py`, `horario_detalle.py` | `horario_service.py` | `horarios_controller.py` | `horarios_routes.py` | `test_horarios.py` |
| IA oficial de horarios | modelos anteriores | `services/ia/` | `ia_controller.py` | `POST /api/ia/generar-horario` | `test_ia_horarios.py` |
| Algoritmo genético legacy | modelos anteriores | `algoritmo_service.py` | `horarios_controller.py` | `POST /api/horarios/generar` | `test_algoritmo.py` |

`test_flujo_completo.py` valida el recorrido integrado con datos equivalentes
a la demostración. `test_estructura_backend.py` comprueba imports, rutas
obligatorias y duplicados de método/ruta.

El flujo IA defendible para la demo es `POST /api/ia/generar-horario` y vive en
`services/ia/`. Interpreta disponibilidades como restricciones administrativas,
permisos aprobados como bloqueos duros y preferencias como penalizaciones
blandas. El directorio `algorithms/` y `services/algoritmo_service.py` se
mantienen para compatibilidad con pruebas y endpoints legacy, pero no son el
camino principal de generación.

## Blueprints registrados

`app.py` registra autenticación, áreas, cargos, empleados, turnos,
disponibilidades, requerimientos, preferencias, horarios, permisos, dashboard,
generador IA legacy, portal empleado, rutas frontend Jinja y el endpoint IA
oficial. No existe un blueprint separado para roles: el rol predeterminado
se usa durante el registro y los catálogos base se cargan mediante
`database/seed.sql`.

Los modelos `Configuracion`, `GeneracionIA` y `SolicitudPermiso` pertenecen al
esquema histórico/MVP. `SolicitudPermiso` ya tiene API de permisos; los otros
dos se conservan por compatibilidad con esquema y migraciones. No se mantienen
rutas, controladores o servicios vacíos para simular módulos que aún no están
implementados.

## Persistencia

`database/connection.py` expone `db` y `migrate`. Las migraciones de
`database/migrations/versions/` son la fuente autoritativa del DDL; no se
modifican migraciones antiguas. `seed.sql` contiene catálogos base y
`demo_data.sql` agrega el escenario reproducible de tres días.

## Utilidades vigentes

- `utils/response.py`: formato JSON común de éxito y error.
- `utils/request_helpers.py`: validación de cuerpos JSON.
- `utils/security.py`: hash y verificación de contraseñas.
- `utils/validators.py`: validadores de usuario, correo y contraseña.
- `middleware/auth.py`: autenticación, usuario activo y roles.

No existen `utils/responses.py` ni `utils/decorators.py`; esos nombres
pertenecían a documentación anterior.

## Validación

Desde la raíz del repositorio:

```bash
python -m pytest
flask routes
python -m compileall .
git status
```

En Windows sin el entorno activado pueden usarse los ejecutables bajo
`venv/Scripts/`.
