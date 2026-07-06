# Limpieza tecnica pre correcciones

Fecha: 2026-07-03

Rama revisada: `desarrollo`

## Objetivo

Preparar el proyecto para corregir luego los hallazgos P1/P2 del Generador IA,
sin cambiar la logica central de IA ni el endpoint oficial:

```text
POST /api/ia/generar-horario
```

## Archivos eliminados

Se retiraron los scripts duplicados de datos demo IA:

- `scripts/reset_demo_ia.py`
- `scripts/seed_demo_ia.py`
- `scripts/seed_demo_ia_ligero.py`

Motivo: su funcionalidad quedo consolidada en `scripts/demo_ia.py`, con comandos
para estado, reset demo, seed, reset-seed y reset local protegido.

## Archivo oficial nuevo

Se creo:

```text
scripts/demo_ia.py
```

Comandos soportados:

```text
python scripts/demo_ia.py status
python scripts/demo_ia.py reset-demo
python scripts/demo_ia.py seed
python scripts/demo_ia.py reset-seed
python scripts/demo_ia.py reset-local-total --confirm LIMPIAR_BD_LOCAL
```

`reset-demo` elimina datos transaccionales demo cuando es seguro y desactiva
usuarios, empleados y catalogos demo para proteger claves foraneas historicas.

`reset-local-total` queda protegido por confirmacion exacta y validaciones de
entorno no productivo. Si no puede validar entorno local/desarrollo, se bloquea.

`reset-all-local` se conserva solo como alias legacy del comando nuevo para no
romper referencias manuales antiguas, pero la documentacion operativa debe usar
`reset-local-total`.

## Legacy revisado y mantenido

### `routes/generador_ia_routes.py`

Se mantiene.

Motivos:

- Esta registrado en `app.py` como `generador_ia_bp`.
- Expone `/api/generador-ia/datos-base` y `/api/generador-ia/generar-borrador`.
- La documentacion actual lo marca como compatibilidad legacy.
- Tests verifican que el frontend principal no consuma `/api/generador-ia/generar-borrador`.

### `/api/generador-ia/generar-borrador`

Se mantiene como compatibilidad legacy controlada.

Motivos:

- Sigue registrado por el blueprint legacy.
- No es consumido por el frontend principal.
- Borrarlo en esta fase podria romper integraciones o pruebas futuras no
  relacionadas con la limpieza de datos.

### `/api/horarios/generar`

Se mantiene como compatibilidad legacy controlada.

Motivos:

- Esta registrado en `routes/horarios_routes.py`.
- Usa `HorariosController.generar_horario`.
- Esta cubierto por `tests/test_algoritmo.py`, `tests/test_flujo_completo.py` y
  `tests/test_estructura_backend.py`.
- La documentacion ya aclara que el flujo oficial para la demo es
  `/api/ia/generar-horario`.

### `services/algoritmo_service.py`

Se mantiene.

Motivos:

- Es importado por `controllers/horarios_controller.py`.
- Respalda el endpoint legacy `POST /api/horarios/generar`.
- Importa `algorithms.genetic_scheduler`.
- Esta cubierto indirectamente por tests legacy.

### `algorithms/`

Se mantiene.

Motivos:

- Es importado por `services/algoritmo_service.py`.
- Esta cubierto por `tests/test_algoritmo.py` y `tests/test_estructura_backend.py`.
- Eliminarlo romperia el endpoint legacy de horarios.

### `services/horario_borrador_service.py`

Se mantiene.

Motivos:

- Es importado por `controllers/horarios_controller.py`.
- Respalda endpoints de borrador registrados en `routes/horarios_routes.py`.
- Puede seguir sirviendo como compatibilidad de vistas preliminares legacy.

## Documentacion actualizada

- `README.md`
- `docs/datos_demo_ia.md`
- `docs/pruebas_generador_ia.md`
- `docs/auditoria_ui_generador_ia.md`

La documentacion ahora apunta al script oficial:

```text
python scripts/demo_ia.py reset-local-total --confirm LIMPIAR_BD_LOCAL
python scripts/demo_ia.py seed
python scripts/demo_ia.py status
```

## No tocado por seguridad

No se modifico:

- `requirements.txt`
- `venv/`
- `.pytest_cache/`
- `__pycache__/`
- migraciones de Alembic
- estructura de base de datos
- logica central de IA en `services/ia/`
- endpoint oficial `POST /api/ia/generar-horario`

## Recomendaciones futuras

- Retirar `/api/horarios/generar`, `services/algoritmo_service.py` y
  `algorithms/` solo en una fase especifica de deprecacion legacy, ajustando
  tests y documentacion al mismo tiempo.
- Retirar `/api/generador-ia/generar-borrador` cuando no exista ningun consumo
  externo o prueba que dependa del contrato.
- Mantener `scripts/demo_ia.py` como unico punto de entrada para datos demo IA.
