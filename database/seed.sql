-- Catalogos base de OptiShift AI.
-- Requisito: ejecutar primero las migraciones (`flask db upgrade`) o `database/schema.sql`.
-- Este archivo es idempotente: puede cargarse mas de una vez sin duplicar filas.
-- Los usuarios, empleados y datos operativos deben crearse desde la aplicacion
-- o cargarse con scripts/create_admin.py y scripts/seed_initial_data.py.

SET NAMES utf8mb4;

START TRANSACTION;

-- Normalizacion de catalogos heredados sin tilde. Si solo existe la variante
-- antigua, se renombra antes de insertar los valores canonicos.
UPDATE cargos
SET nombre = 'Médico General'
WHERE nombre = 'Medico General'
  AND NOT EXISTS (
      SELECT 1 FROM (
          SELECT id_cargo FROM cargos WHERE nombre = 'Médico General'
      ) AS cargo_canonico
  );

UPDATE cargos
SET nombre = 'Médico Intensivista'
WHERE nombre = 'Medico Intensivista'
  AND NOT EXISTS (
      SELECT 1 FROM (
          SELECT id_cargo FROM cargos WHERE nombre = 'Médico Intensivista'
      ) AS cargo_canonico
  );

UPDATE cargos
SET nombre = 'Auxiliar de Enfermería'
WHERE nombre = 'Auxiliar de Enfermeria'
  AND NOT EXISTS (
      SELECT 1 FROM (
          SELECT id_cargo FROM cargos WHERE nombre = 'Auxiliar de Enfermería'
      ) AS cargo_canonico
  );

UPDATE cargos
SET nombre = 'Técnico de Laboratorio'
WHERE nombre = 'Tecnico de Laboratorio'
  AND NOT EXISTS (
      SELECT 1 FROM (
          SELECT id_cargo FROM cargos WHERE nombre = 'Técnico de Laboratorio'
      ) AS cargo_canonico
  );

UPDATE areas
SET nombre = 'Hospitalización'
WHERE nombre = 'Hospitalizacion'
  AND NOT EXISTS (
      SELECT 1 FROM (
          SELECT id_area FROM areas WHERE nombre = 'Hospitalización'
      ) AS area_canonica
  );

UPDATE areas
SET nombre = 'Pediatría'
WHERE nombre = 'Pediatria'
  AND NOT EXISTS (
      SELECT 1 FROM (
          SELECT id_area FROM areas WHERE nombre = 'Pediatría'
      ) AS area_canonica
  );

UPDATE areas
SET nombre = 'Cirugía'
WHERE nombre = 'Cirugia'
  AND NOT EXISTS (
      SELECT 1 FROM (
          SELECT id_area FROM areas WHERE nombre = 'Cirugía'
      ) AS area_canonica
  );

INSERT INTO roles (nombre, descripcion, activo, fecha_creacion, fecha_actualizacion)
VALUES
    ('Administrador', 'Acceso administrativo al sistema', 1, NOW(), NOW()),
    ('Planificador', 'Gestiona datos y genera horarios', 1, NOW(), NOW()),
    ('Empleado', 'Consulta su informacion de planificacion', 1, NOW(), NOW())
ON DUPLICATE KEY UPDATE
    descripcion = VALUES(descripcion),
    activo = VALUES(activo),
    fecha_actualizacion = NOW();

INSERT INTO cargos (
    nombre, descripcion, activo, fecha_creacion, fecha_actualizacion
)
VALUES
    ('Médico General', 'Atencion medica general por turno', 1, NOW(), NOW()),
    ('Médico Intensivista', 'Atencion especializada en cuidados criticos', 1, NOW(), NOW()),
    ('Enfermero/a', 'Cuidado directo y seguimiento de pacientes', 1, NOW(), NOW()),
    ('Auxiliar de Enfermería', 'Apoyo asistencial al equipo de enfermeria', 1, NOW(), NOW()),
    ('Técnico de Laboratorio', 'Procesamiento de muestras y apoyo diagnostico', 1, NOW(), NOW()),
    ('Camillero', 'Traslado interno seguro de pacientes', 1, NOW(), NOW())
ON DUPLICATE KEY UPDATE
    descripcion = VALUES(descripcion),
    activo = VALUES(activo),
    fecha_actualizacion = NOW();

INSERT INTO areas (
    nombre, descripcion, activo, fecha_creacion, fecha_actualizacion
)
VALUES
    ('Emergencia', 'Area hospitalaria para atencion inmediata', 1, NOW(), NOW()),
    ('UCI', 'Unidad de cuidados intensivos', 1, NOW(), NOW()),
    ('Hospitalización', 'Area de internacion y seguimiento clinico', 1, NOW(), NOW()),
    ('Pediatría', 'Area de atencion pediatrica', 1, NOW(), NOW()),
    ('Cirugía', 'Area de soporte asistencial para procesos quirurgicos', 1, NOW(), NOW()),
    ('Laboratorio', 'Area de procesamiento y soporte diagnostico', 1, NOW(), NOW())
ON DUPLICATE KEY UPDATE
    descripcion = VALUES(descripcion),
    activo = VALUES(activo),
    fecha_actualizacion = NOW();

INSERT INTO turnos (
    nombre, hora_inicio, hora_fin, duracion_horas, cruza_medianoche,
    activo, fecha_creacion, fecha_actualizacion
)
VALUES
    ('Mañana', '07:00:00', '15:00:00', 8.00, 0, 1, NOW(), NOW()),
    ('Tarde', '15:00:00', '23:00:00', 8.00, 0, 1, NOW(), NOW()),
    ('Noche', '23:00:00', '07:00:00', 8.00, 1, 1, NOW(), NOW())
ON DUPLICATE KEY UPDATE
    hora_inicio = VALUES(hora_inicio),
    hora_fin = VALUES(hora_fin),
    duracion_horas = VALUES(duracion_horas),
    cruza_medianoche = VALUES(cruza_medianoche),
    activo = VALUES(activo),
    fecha_actualizacion = NOW();

COMMIT;
