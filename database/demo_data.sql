-- Datos de demostración del flujo completo del backend.
-- Requisitos:
--   1. Ejecutar `flask db upgrade`.
--   2. Ejecutar `database/seed.sql`.
--   3. Ejecutar este archivo sobre la misma base MySQL.
-- El periodo demo es 2026-07-01 a 2026-07-03 y el script es idempotente.
-- Credenciales demo: admin@optishift.edu.ec / Demo1234!

START TRANSACTION;

SET @password_demo = 'pbkdf2:sha256:1000000$tbHnGSRmDVuhS5Oc$3597a7d0d3d91304fad5a00915414871646a262afa7c379bea691ef6228c5033';
SET @rol_admin = (SELECT id_rol FROM roles WHERE nombre = 'Administrador' LIMIT 1);
SET @rol_planificador = (SELECT id_rol FROM roles WHERE nombre = 'Planificador' LIMIT 1);
SET @rol_empleado = (SELECT id_rol FROM roles WHERE nombre = 'Empleado' LIMIT 1);

-- Usuarios: uno administrador, uno planificador y uno por cada empleado.
INSERT INTO usuarios (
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
    (@rol_empleado, 'medico_elena', 'elena.demo@optishift.local', @password_demo, 1, NOW(), NOW())
ON DUPLICATE KEY UPDATE
    id_rol = VALUES(id_rol),
    password_hash = VALUES(password_hash),
    activo = 1,
    fecha_actualizacion = NOW();

SET @admin = (SELECT id_usuario FROM usuarios WHERE correo = 'admin@optishift.edu.ec' LIMIT 1);
SET @cargo_enfermero = (SELECT id_cargo FROM cargos WHERE nombre = 'Enfermero' LIMIT 1);
SET @cargo_auxiliar = (SELECT id_cargo FROM cargos WHERE nombre = 'Auxiliar' LIMIT 1);
SET @cargo_medico = (SELECT id_cargo FROM cargos WHERE nombre = 'Médico' LIMIT 1);

-- Cinco empleados activos: 2 enfermeros, 2 auxiliares y 1 médico.
INSERT INTO empleados (
    id_usuario, id_cargo, cedula, nombres, apellidos, telefono,
    horas_contratadas, horas_maximas_semana, fecha_ingreso, activo,
    creado_por, actualizado_por, fecha_creacion, fecha_actualizacion
)
VALUES
    ((SELECT id_usuario FROM usuarios WHERE nombre_usuario = 'enfermero_ana'), @cargo_enfermero, 'DEMO-1001', 'Ana', 'Torres', '3000001001', 40.00, 48.00, '2026-01-15', 1, @admin, @admin, NOW(), NOW()),
    ((SELECT id_usuario FROM usuarios WHERE nombre_usuario = 'enfermero_bruno'), @cargo_enfermero, 'DEMO-1002', 'Bruno', 'Rojas', '3000001002', 40.00, 48.00, '2026-01-15', 1, @admin, @admin, NOW(), NOW()),
    ((SELECT id_usuario FROM usuarios WHERE nombre_usuario = 'auxiliar_carla'), @cargo_auxiliar, 'DEMO-2001', 'Carla', 'Méndez', '3000002001', 40.00, 48.00, '2026-01-15', 1, @admin, @admin, NOW(), NOW()),
    ((SELECT id_usuario FROM usuarios WHERE nombre_usuario = 'auxiliar_diego'), @cargo_auxiliar, 'DEMO-2002', 'Diego', 'López', '3000002002', 40.00, 48.00, '2026-01-15', 1, @admin, @admin, NOW(), NOW()),
    ((SELECT id_usuario FROM usuarios WHERE nombre_usuario = 'medico_elena'), @cargo_medico, 'DEMO-3001', 'Elena', 'Vargas', '3000003001', 40.00, 48.00, '2026-01-15', 1, @admin, @admin, NOW(), NOW())
ON DUPLICATE KEY UPDATE
    id_cargo = VALUES(id_cargo),
    nombres = VALUES(nombres),
    apellidos = VALUES(apellidos),
    activo = 1,
    actualizado_por = @admin,
    fecha_actualizacion = NOW();

SET @enfermero_ana = (SELECT id_empleado FROM empleados WHERE cedula = 'DEMO-1001' LIMIT 1);
SET @enfermero_bruno = (SELECT id_empleado FROM empleados WHERE cedula = 'DEMO-1002' LIMIT 1);
SET @auxiliar_carla = (SELECT id_empleado FROM empleados WHERE cedula = 'DEMO-2001' LIMIT 1);
SET @turno_manana = (SELECT id_turno FROM turnos WHERE nombre = 'Mañana' LIMIT 1);
SET @turno_tarde = (SELECT id_turno FROM turnos WHERE nombre = 'Tarde' LIMIT 1);
SET @turno_noche = (SELECT id_turno FROM turnos WHERE nombre = 'Noche' LIMIT 1);

-- Disponibilidad explícita: Ana no puede trabajar el turno mañana del día 1.
INSERT INTO disponibilidades (
    id_empleado, fecha, id_turno, disponible, motivo,
    creado_por, actualizado_por, fecha_creacion, fecha_actualizacion
)
SELECT @enfermero_ana, '2026-07-01', @turno_manana, 0, 'Cita médica',
       @admin, @admin, NOW(), NOW()
WHERE NOT EXISTS (
    SELECT 1 FROM disponibilidades
    WHERE id_empleado = @enfermero_ana
      AND fecha = '2026-07-01' AND id_turno = @turno_manana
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
      AND fecha = '2026-07-01' AND id_turno = @turno_manana
);

-- Un requerimiento pequeño por cada fecha, turno y cargo (3 x 3 x 3 = 27).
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
  ON cargos_demo.nombre IN ('Enfermero', 'Auxiliar', 'Médico')
WHERE NOT EXISTS (
    SELECT 1
    FROM requerimientos_turno AS existente
    WHERE existente.fecha = fechas.fecha
      AND existente.id_turno = turnos_demo.id_turno
      AND existente.id_cargo = cargos_demo.id_cargo
      AND existente.activo = 1
);

-- Preferencias con pesos dentro del rango de demostración solicitado (1 a 3).
INSERT INTO preferencias_turno (
    id_empleado, id_turno, tipo_preferencia, peso, activo,
    creado_por, actualizado_por, fecha_creacion, fecha_actualizacion
)
SELECT @enfermero_ana, @turno_tarde, 'PREFERIDO', 3, 1,
       @admin, @admin, NOW(), NOW()
WHERE NOT EXISTS (
    SELECT 1 FROM preferencias_turno
    WHERE id_empleado = @enfermero_ana AND id_turno = @turno_tarde AND activo = 1
);

INSERT INTO preferencias_turno (
    id_empleado, id_turno, tipo_preferencia, peso, activo,
    creado_por, actualizado_por, fecha_creacion, fecha_actualizacion
)
SELECT @auxiliar_carla, @turno_noche, 'EVITAR', 2, 1,
       @admin, @admin, NOW(), NOW()
WHERE NOT EXISTS (
    SELECT 1 FROM preferencias_turno
    WHERE id_empleado = @auxiliar_carla AND id_turno = @turno_noche AND activo = 1
);

COMMIT;

-- Comprobación rápida posterior a la carga:
SELECT 'roles' AS entidad, COUNT(*) AS total FROM roles
UNION ALL SELECT 'cargos', COUNT(*) FROM cargos WHERE nombre IN ('Enfermero', 'Auxiliar', 'Médico')
UNION ALL SELECT 'turnos', COUNT(*) FROM turnos WHERE nombre IN ('Mañana', 'Tarde', 'Noche')
UNION ALL SELECT 'empleados_demo', COUNT(*) FROM empleados WHERE cedula LIKE 'DEMO-%'
UNION ALL SELECT 'requerimientos_demo', COUNT(*) FROM requerimientos_turno WHERE fecha BETWEEN '2026-07-01' AND '2026-07-03';
