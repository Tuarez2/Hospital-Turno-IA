-- Catalogos base de OptiShift AI.
-- Requisito: ejecutar primero las migraciones (`flask db upgrade`) o `database/schema.sql`.
-- Este archivo es idempotente: puede cargarse mas de una vez sin duplicar filas.
-- Los usuarios, empleados y datos operativos estan en database/demo_data.sql.

SET NAMES utf8mb4;

START TRANSACTION;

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
    ('Enfermero', 'Personal profesional de enfermeria', 1, NOW(), NOW()),
    ('Auxiliar', 'Personal auxiliar asistencial', 1, NOW(), NOW()),
    ('Médico', 'Personal medico', 1, NOW(), NOW())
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
    ('Pediatría', 'Area de atencion pediatrica', 1, NOW(), NOW()),
    ('Hospitalización', 'Area de internacion y seguimiento clinico', 1, NOW(), NOW())
ON DUPLICATE KEY UPDATE
    descripcion = VALUES(descripcion),
    activo = VALUES(activo),
    fecha_actualizacion = NOW();

INSERT INTO turnos (
    nombre, hora_inicio, hora_fin, duracion_horas, cruza_medianoche,
    activo, fecha_creacion, fecha_actualizacion
)
VALUES
    ('Mañana', '06:00:00', '14:00:00', 8.00, 0, 1, NOW(), NOW()),
    ('Tarde', '14:00:00', '22:00:00', 8.00, 0, 1, NOW(), NOW()),
    ('Noche', '22:00:00', '06:00:00', 8.00, 1, 1, NOW(), NOW())
ON DUPLICATE KEY UPDATE
    hora_inicio = VALUES(hora_inicio),
    hora_fin = VALUES(hora_fin),
    duracion_horas = VALUES(duracion_horas),
    cruza_medianoche = VALUES(cruza_medianoche),
    activo = VALUES(activo),
    fecha_actualizacion = NOW();

COMMIT;
