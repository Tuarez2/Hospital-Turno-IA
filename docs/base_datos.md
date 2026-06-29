# Base de datos

La persistencia usa SQLAlchemy y Flask-Migrate. La conexión se configura en
`database/connection.py` y el historial versionado vive en
`database/migrations/`. Las migraciones son la fuente autoritativa del esquema;
`schema.sql` documenta cómo validarlo sin duplicar el DDL.

Las migraciones existentes son parte del historial del proyecto y no deben
eliminarse durante reorganizaciones de carpetas.

Para preparar una base local:

```bash
flask db --directory database/migrations upgrade
mysql -u <usuario> -p <base_datos> < database/seed.sql
mysql -u <usuario> -p <base_datos> < database/demo_data.sql
```

`seed.sql` carga roles, cargos, áreas y turnos. `demo_data.sql` agrega usuarios,
empleados, disponibilidades, requerimientos y preferencias para el periodo del
1 al 3 de julio de 2026. Consulte
[`flujo_pruebas_backend.md`](flujo_pruebas_backend.md) para validar el endpoint
de generación.
