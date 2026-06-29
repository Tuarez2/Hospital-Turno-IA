-- Referencia del esquema de OptiShift AI.
--
-- El DDL autoritativo está versionado en database/migrations/versions/.
-- Mantener una segunda copia de CREATE TABLE aquí produciría divergencias con
-- Flask-Migrate; por eso este archivo verifica el resultado de las migraciones.
--
-- Aplicación del esquema:
--   flask db --directory database/migrations upgrade
--
-- La consulta siguiente debe listar las tablas principales del backend. Es
-- segura: no crea, altera ni elimina datos.

SELECT table_name
FROM information_schema.tables
WHERE table_schema = DATABASE()
  AND table_name IN (
      'roles',
      'usuarios',
      'areas',
      'cargos',
      'empleados',
      'turnos',
      'disponibilidades',
      'requerimientos_turno',
      'preferencias_turno',
      'horarios',
      'horario_detalles'
  )
ORDER BY table_name;
