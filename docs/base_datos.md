# Base de datos

La persistencia usa SQLAlchemy y Flask-Migrate. La conexión se configura en
`database/connection.py`, el esquema y las semillas se reservan en `schema.sql`
y `seed.sql`, y el historial versionado vive en `database/migrations/`.

Las migraciones existentes son parte del historial del proyecto y no deben
eliminarse durante reorganizaciones de carpetas.
