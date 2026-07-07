# Estructura del proyecto

```text
OptiShift_AI/
├── app.py
├── config.py
├── controllers/
├── database/
│   ├── schema.sql
│   ├── seed.sql
│   └── migrations/
├── middleware/
├── models/
├── routes/
├── scripts/
│   ├── clean_demo_data.py
│   ├── create_admin.py
│   └── seed_initial_data.py
├── services/
│   └── ia/
├── static/
├── templates/
└── tests/
```

## Capas

- `models/`: entidades SQLAlchemy.
- `services/`: reglas de negocio y acceso coordinado a modelos.
- `controllers/`: traducción de errores/respuestas HTTP.
- `routes/`: blueprints y parseo de request.
- `templates/` y `static/`: frontend activo.
- `database/`: estructura, migraciones y seed mínimo.
- `scripts/`: utilidades para crear administrador, limpiar registros antiguos
  y cargar datos académicos iniciales.

## Flujo vigente

El flujo principal de planificación es `POST /api/ia/generar-horario`, usando
datos reales de empleados, turnos, requerimientos, disponibilidades, permisos y
preferencias. Los endpoints de compatibilidad se conservan cubiertos por tests,
pero el frontend principal usa el endpoint IA real.
