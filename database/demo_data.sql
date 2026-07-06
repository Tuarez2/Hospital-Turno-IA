-- Datos de demostracion del flujo completo del backend.
-- Requisitos:
--   1. Ejecutar `flask db upgrade` o `database/schema.sql`.
--   2. Ejecutar `database/seed.sql`.
--   3. Ejecutar este archivo sobre la misma base MySQL.
-- El periodo demo es 2026-07-01 a 2026-07-03 y el script es idempotente.
-- Credenciales demo: admin@optishift.edu.ec / Demo1234!

SET NAMES utf8mb4;

START TRANSACTION;

SET @password_demo = 'pbkdf2:sha256:1000000$tbHnGSRmDVuhS5Oc$3597a7d0d3d91304fad5a00915414871646a262afa7c379bea691ef6228c5033';
SET @rol_admin = (SELECT id_rol FROM roles WHERE nombre = 'Administrador' LIMIT 1);
SET @rol_planificador = (SELECT id_rol FROM roles WHERE nombre = 'Planificador' LIMIT 1);
SET @rol_empleado = (SELECT id_rol FROM roles WHERE nombre = 'Empleado' LIMIT 1);

-- Usuarios: uno administrador, uno planificador y uno por cada empleado.
INSERT IGNORE INTO usuarios (
    id_rol, nombre_usuario, correo, password_hash, activo,
    fecha_creacion, fecha_actualizacion
)
VALUES
    (@rol_admin, 'admin', 'admin@optishift.edu.ec', @password_demo, 1, NOW(), NOW()),
    (@rol_planificador, 'planificador_demo', 'planificador.demo@optishift.local', @password_demo, 1, NOW(), NOW()),
    (@rol_empleado, 'enfermero_ana', 'ana.demo@optishift.local', @password_demo, 1, NOW(), NOW()),
    (@rol_empleado, 'enfermero_bruno', 'bruno.demo@optishift.local', @password_demo, 1, NOW(), NOW()),
    (@rol_empleado, 'auxiliar_carla', 'carla.demo@optishift.local', @password_demo, 1, NOW(), NOW()),
    (@rol_empleado, 'auxiliar_diego', 'diego.demo@optishift.local', @password_demo, 1, NOW(), NOW()),
    (@rol_empleado, 'medico_elena', 'elena.demo@optishift.local', @password_demo, 1, NOW(), NOW());

UPDATE usuarios
SET
    id_rol = CASE correo
        WHEN 'admin@optishift.edu.ec' THEN @rol_admin
        WHEN 'planificador.demo@optishift.local' THEN @rol_planificador
        ELSE @rol_empleado
    END,
    password_hash = @password_demo,
    activo = 1,
    fecha_actualizacion = NOW()
WHERE correo IN (
    'admin@optishift.edu.ec',
    'planificador.demo@optishift.local',
    'ana.demo@optishift.local',
    'bruno.demo@optishift.local',
    'carla.demo@optishift.local',
    'diego.demo@optishift.local',
    'elena.demo@optishift.local'
);

SET @admin = (SELECT id_usuario FROM usuarios WHERE correo = 'admin@optishift.edu.ec' LIMIT 1);
SET @cargo_enfermero = (SELECT id_cargo FROM cargos WHERE nombre = 'Enfermero' LIMIT 1);
SET @cargo_auxiliar = (SELECT id_cargo FROM cargos WHERE nombre = 'Auxiliar' LIMIT 1);
SET @cargo_medico = (SELECT id_cargo FROM cargos WHERE nombre = 'Medico' LIMIT 1);
SET @cargo_medico = COALESCE(@cargo_medico, (SELECT id_cargo FROM cargos WHERE nombre = 'Médico' LIMIT 1));
SET @area_emergencia = (SELECT id_area FROM areas WHERE nombre = 'Emergencia' LIMIT 1);
SET @area_uci = (SELECT id_area FROM areas WHERE nombre = 'UCI' LIMIT 1);
SET @area_pediatria = (SELECT id_area FROM areas WHERE nombre = 'Pediatría' LIMIT 1);
SET @area_hospitalizacion = (SELECT id_area FROM areas WHERE nombre = 'Hospitalización' LIMIT 1);

-- Cinco empleados activos: 2 enfermeros, 2 auxiliares y 1 medico.
INSERT IGNORE INTO empleados (
    id_usuario, id_cargo, id_area, cedula, nombres, apellidos, telefono,
    horas_contratadas, horas_maximas_semana, fecha_ingreso, activo,
    creado_por, actualizado_por, fecha_creacion, fecha_actualizacion
)
VALUES
    ((SELECT id_usuario FROM usuarios WHERE nombre_usuario = 'enfermero_ana'), @cargo_enfermero, @area_emergencia, '1000001001', 'Ana', 'Torres', '3000001001', 40.00, 48.00, '2026-01-15', 1, @admin, @admin, NOW(), NOW()),
    ((SELECT id_usuario FROM usuarios WHERE nombre_usuario = 'enfermero_bruno'), @cargo_enfermero, @area_uci, '1000001002', 'Bruno', 'Rojas', '3000001002', 40.00, 48.00, '2026-01-15', 1, @admin, @admin, NOW(), NOW()),
    ((SELECT id_usuario FROM usuarios WHERE nombre_usuario = 'auxiliar_carla'), @cargo_auxiliar, @area_pediatria, '1000002001', 'Carla', 'Méndez', '3000002001', 40.00, 48.00, '2026-01-15', 1, @admin, @admin, NOW(), NOW()),
    ((SELECT id_usuario FROM usuarios WHERE nombre_usuario = 'auxiliar_diego'), @cargo_auxiliar, @area_hospitalizacion, '1000002002', 'Diego', 'López', '3000002002', 40.00, 48.00, '2026-01-15', 1, @admin, @admin, NOW(), NOW()),
    ((SELECT id_usuario FROM usuarios WHERE nombre_usuario = 'medico_elena'), @cargo_medico, @area_emergencia, '1000003001', 'Elena', 'Vargas', '3000003001', 40.00, 48.00, '2026-01-15', 1, @admin, @admin, NOW(), NOW());

UPDATE empleados
SET
    id_cargo = CASE cedula
        WHEN '1000001001' THEN @cargo_enfermero
        WHEN '1000001002' THEN @cargo_enfermero
        WHEN '1000002001' THEN @cargo_auxiliar
        WHEN '1000002002' THEN @cargo_auxiliar
        WHEN '1000003001' THEN @cargo_medico
        ELSE id_cargo
    END,
    id_area = CASE cedula
        WHEN '1000001001' THEN @area_emergencia
        WHEN '1000001002' THEN @area_uci
        WHEN '1000002001' THEN @area_pediatria
        WHEN '1000002002' THEN @area_hospitalizacion
        WHEN '1000003001' THEN @area_emergencia
        ELSE id_area
    END,
    activo = 1,
    actualizado_por = @admin,
    fecha_actualizacion = NOW()
WHERE cedula IN (
    '1000001001',
    '1000001002',
    '1000002001',
    '1000002002',
    '1000003001'
);

SET @enfermero_ana = (SELECT id_empleado FROM empleados WHERE cedula = '1000001001' LIMIT 1);
SET @enfermero_bruno = (SELECT id_empleado FROM empleados WHERE cedula = '1000001002' LIMIT 1);
SET @auxiliar_carla = (SELECT id_empleado FROM empleados WHERE cedula = '1000002001' LIMIT 1);
SET @turno_manana = (SELECT id_turno FROM turnos WHERE nombre = 'Mañana' LIMIT 1);
SET @turno_tarde = (SELECT id_turno FROM turnos WHERE nombre = 'Tarde' LIMIT 1);
SET @turno_noche = (SELECT id_turno FROM turnos WHERE nombre = 'Noche' LIMIT 1);

-- Disponibilidad explicita: Ana no puede trabajar el turno manana del dia 1.
INSERT INTO disponibilidades (
    id_empleado, fecha, id_turno, disponible, motivo,
    creado_por, actualizado_por, fecha_creacion, fecha_actualizacion
)
SELECT @enfermero_ana, '2026-07-01', @turno_manana, 0, 'Cita médica',
       @admin, @admin, NOW(), NOW()
WHERE NOT EXISTS (
    SELECT 1 FROM disponibilidades
    WHERE id_empleado = @enfermero_ana
      AND fecha = '2026-07-01'
      AND id_turno = @turno_manana
);

INSERT INTO disponibilidades (
    id_empleado, fecha, id_turno, disponible, motivo,
    creado_por, actualizado_por, fecha_creacion, fecha_actualizacion
)
SELECT @enfermero_bruno, '2026-07-01', @turno_manana, 1,
       'Disponibilidad confirmada', @admin, @admin, NOW(), NOW()
WHERE NOT EXISTS (
    SELECT 1 FROM disponibilidades
    WHERE id_empleado = @enfermero_bruno
      AND fecha = '2026-07-01'
      AND id_turno = @turno_manana
);

-- Un requerimiento pequeno por cada fecha, turno y cargo (3 x 3 x 3 = 27).
INSERT INTO requerimientos_turno (
    fecha, id_turno, id_cargo, cantidad_requerida, activo,
    creado_por, actualizado_por, fecha_creacion, fecha_actualizacion
)
SELECT fechas.fecha, turnos_demo.id_turno, cargos_demo.id_cargo, 1, 1,
       @admin, @admin, NOW(), NOW()
FROM (
    SELECT DATE('2026-07-01') AS fecha
    UNION ALL SELECT DATE('2026-07-02')
    UNION ALL SELECT DATE('2026-07-03')
) AS fechas
JOIN turnos AS turnos_demo
  ON turnos_demo.nombre IN ('Mañana', 'Tarde', 'Noche')
JOIN cargos AS cargos_demo
  ON cargos_demo.nombre IN ('Enfermero', 'Auxiliar', 'Médico', 'Medico')
WHERE NOT EXISTS (
    SELECT 1
    FROM requerimientos_turno AS existente
    WHERE existente.fecha = fechas.fecha
      AND existente.id_turno = turnos_demo.id_turno
      AND existente.id_cargo = cargos_demo.id_cargo
      AND existente.activo = 1
);

-- Preferencias con pesos dentro del rango de demostracion solicitado (1 a 3).
INSERT INTO preferencias_turno (
    id_empleado, id_turno, tipo_preferencia, peso, activo,
    creado_por, actualizado_por, fecha_creacion, fecha_actualizacion
)
SELECT @enfermero_ana, @turno_tarde, 'PREFERIDO', 3, 1,
       @admin, @admin, NOW(), NOW()
WHERE NOT EXISTS (
    SELECT 1 FROM preferencias_turno
    WHERE id_empleado = @enfermero_ana
      AND id_turno = @turno_tarde
      AND activo = 1
);

INSERT INTO preferencias_turno (
    id_empleado, id_turno, tipo_preferencia, peso, activo,
    creado_por, actualizado_por, fecha_creacion, fecha_actualizacion
)
SELECT @auxiliar_carla, @turno_noche, 'EVITAR', 2, 1,
       @admin, @admin, NOW(), NOW()
WHERE NOT EXISTS (
    SELECT 1 FROM preferencias_turno
    WHERE id_empleado = @auxiliar_carla
      AND id_turno = @turno_noche
      AND activo = 1
);

COMMIT;

-- Comprobacion rapida posterior a la carga:
SELECT 'roles' AS entidad, COUNT(*) AS total FROM roles
UNION ALL SELECT 'cargos', COUNT(*) FROM cargos WHERE nombre IN ('Enfermero', 'Auxiliar', 'Médico', 'Medico')
UNION ALL SELECT 'turnos', COUNT(*) FROM turnos WHERE nombre IN ('Mañana', 'Tarde', 'Noche')
UNION ALL SELECT 'empleados_demo', COUNT(*) FROM empleados WHERE cedula IN ('1000001001', '1000001002', '1000002001', '1000002002', '1000003001')
UNION ALL SELECT 'requerimientos_demo', COUNT(*) FROM requerimientos_turno WHERE fecha BETWEEN '2026-07-01' AND '2026-07-03';
