# Arquitectura

OptiShift AI mantiene una separación por capas:

- `routes/`: blueprints y definición de endpoints.
- `controllers/`: coordinación HTTP y traducción de respuestas.
- `services/`: reglas de negocio y transacciones.
- `services/ia/`: única implementación de generación inteligente.
- `models/`: entidades SQLAlchemy activas.
- `database/`: migraciones, `schema.sql` de referencia y seed mínimo.
- `scripts/`: utilidades operativas para administrador, seed académico y
  limpieza de datos locales.
- `templates/` y `static/`: frontend Flask/Jinja vigente.

El flujo oficial de generación de horarios es:

```text
routes/ia_routes.py
-> controllers/ia_controller.py
-> services/ia/horario_ia_service.py
-> services/ia/algoritmo_genetico.py
```

Las rutas y controladores no contienen lógica genética, restricciones ni
cálculos de fitness. El endpoint público de generación es
`POST /api/ia/generar-horario`.

## Modelos activos

Los modelos conservados representan entidades usadas por endpoints, relaciones,
servicios, seeds o pruebas: `Rol`, `Usuario`, `Area`, `Cargo`, `Empleado`,
`Turno`, `Disponibilidad`, `PreferenciaTurno`, `SolicitudPermiso`,
`RequerimientoTurno`, `Horario`, `HorarioDetalle` y `GeneracionIA`.

## Base de datos y datos iniciales

La estructura se administra con Alembic/Flask-Migrate:

```bash
flask db --directory database/migrations upgrade
```

`database/schema.sql` es una referencia manual sincronizada, no reemplaza las
migraciones. `database/seed.sql` carga catálogos mínimos. Para datos
académicos locales se usan `scripts/seed_initial_data.py` y
`scripts/check_seed_coverage.py`.
