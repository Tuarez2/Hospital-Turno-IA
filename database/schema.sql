-- Esquema de referencia de OptiShift AI para MySQL.
--
-- Uso recomendado en desarrollo:
--   1. Crear/seleccionar la base de datos.
--   2. Ejecutar este archivo si se necesita construir el esquema desde cero.
--   3. Ejecutar database/seed.sql.
--
-- En la aplicacion Flask, el flujo recomendado y autoritativo sigue siendo:
--   flask db --directory database/migrations upgrade
--
-- Este archivo es una referencia sincronizada con los modelos/migraciones
-- vigentes; las migraciones son la fuente principal de evolucion del esquema.

SET NAMES utf8mb4;

CREATE TABLE IF NOT EXISTS roles (
    id_rol INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(50) NOT NULL,
    descripcion TEXT NULL,
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    fecha_creacion DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    fecha_actualizacion DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_roles_nombre (nombre)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS usuarios (
    id_usuario INT AUTO_INCREMENT PRIMARY KEY,
    id_rol INT NOT NULL,
    nombre_usuario VARCHAR(50) NOT NULL,
    correo VARCHAR(100) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    ultimo_login DATETIME NULL,
    fecha_creacion DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    fecha_actualizacion DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_usuarios_nombre_usuario (nombre_usuario),
    UNIQUE KEY uq_usuarios_correo (correo),
    KEY ix_usuarios_id_rol (id_rol),
    CONSTRAINT fk_usuarios_roles
        FOREIGN KEY (id_rol) REFERENCES roles (id_rol)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS areas (
    id_area INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL,
    descripcion TEXT NULL,
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    fecha_creacion DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    fecha_actualizacion DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_areas_nombre (nombre)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS cargos (
    id_cargo INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL,
    descripcion TEXT NULL,
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    creado_por INT NULL,
    actualizado_por INT NULL,
    fecha_creacion DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    fecha_actualizacion DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_cargos_nombre (nombre),
    KEY ix_cargos_creado_por (creado_por),
    KEY ix_cargos_actualizado_por (actualizado_por),
    CONSTRAINT fk_cargos_creado_por
        FOREIGN KEY (creado_por) REFERENCES usuarios (id_usuario),
    CONSTRAINT fk_cargos_actualizado_por
        FOREIGN KEY (actualizado_por) REFERENCES usuarios (id_usuario)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS turnos (
    id_turno INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(50) NOT NULL,
    hora_inicio TIME NOT NULL,
    hora_fin TIME NOT NULL,
    duracion_horas DECIMAL(4, 2) NOT NULL,
    cruza_medianoche BOOLEAN NOT NULL DEFAULT FALSE,
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    creado_por INT NULL,
    actualizado_por INT NULL,
    fecha_creacion DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    fecha_actualizacion DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_turnos_nombre (nombre),
    KEY ix_turnos_creado_por (creado_por),
    KEY ix_turnos_actualizado_por (actualizado_por),
    CONSTRAINT fk_turnos_creado_por
        FOREIGN KEY (creado_por) REFERENCES usuarios (id_usuario),
    CONSTRAINT fk_turnos_actualizado_por
        FOREIGN KEY (actualizado_por) REFERENCES usuarios (id_usuario)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS empleados (
    id_empleado INT AUTO_INCREMENT PRIMARY KEY,
    id_usuario INT NOT NULL,
    id_cargo INT NOT NULL,
    id_area INT NULL,
    cedula VARCHAR(20) NOT NULL,
    nombres VARCHAR(100) NOT NULL,
    apellidos VARCHAR(100) NOT NULL,
    telefono VARCHAR(20) NULL,
    horas_contratadas DECIMAL(5, 2) NOT NULL DEFAULT 40.00,
    horas_maximas_semana DECIMAL(5, 2) NOT NULL DEFAULT 48.00,
    fecha_ingreso DATE NULL,
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    creado_por INT NULL,
    actualizado_por INT NULL,
    fecha_creacion DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    fecha_actualizacion DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_empleados_id_usuario (id_usuario),
    UNIQUE KEY uq_empleados_cedula (cedula),
    KEY ix_empleados_id_cargo (id_cargo),
    KEY ix_empleados_id_area (id_area),
    KEY ix_empleados_creado_por (creado_por),
    KEY ix_empleados_actualizado_por (actualizado_por),
    CONSTRAINT fk_empleados_usuarios
        FOREIGN KEY (id_usuario) REFERENCES usuarios (id_usuario),
    CONSTRAINT fk_empleados_cargos
        FOREIGN KEY (id_cargo) REFERENCES cargos (id_cargo),
    CONSTRAINT fk_empleados_areas
        FOREIGN KEY (id_area) REFERENCES areas (id_area),
    CONSTRAINT fk_empleados_creado_por
        FOREIGN KEY (creado_por) REFERENCES usuarios (id_usuario),
    CONSTRAINT fk_empleados_actualizado_por
        FOREIGN KEY (actualizado_por) REFERENCES usuarios (id_usuario)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS disponibilidades (
    id_disponibilidad INT AUTO_INCREMENT PRIMARY KEY,
    id_empleado INT NOT NULL,
    fecha DATE NOT NULL,
    id_turno INT NOT NULL,
    disponible BOOLEAN NOT NULL DEFAULT TRUE,
    motivo TEXT NULL,
    creado_por INT NULL,
    actualizado_por INT NULL,
    fecha_creacion DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    fecha_actualizacion DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_disponibilidades_empleado_fecha_turno (id_empleado, fecha, id_turno),
    KEY ix_disponibilidades_id_turno (id_turno),
    KEY ix_disponibilidades_creado_por (creado_por),
    KEY ix_disponibilidades_actualizado_por (actualizado_por),
    CONSTRAINT fk_disponibilidades_empleados
        FOREIGN KEY (id_empleado) REFERENCES empleados (id_empleado),
    CONSTRAINT fk_disponibilidades_turnos
        FOREIGN KEY (id_turno) REFERENCES turnos (id_turno),
    CONSTRAINT fk_disponibilidades_creado_por
        FOREIGN KEY (creado_por) REFERENCES usuarios (id_usuario),
    CONSTRAINT fk_disponibilidades_actualizado_por
        FOREIGN KEY (actualizado_por) REFERENCES usuarios (id_usuario)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS requerimientos_turno (
    id_requerimiento INT AUTO_INCREMENT PRIMARY KEY,
    fecha DATE NULL,
    id_turno INT NOT NULL,
    id_cargo INT NOT NULL,
    id_area INT NULL,
    cantidad_requerida INT NOT NULL,
    tipo_requerimiento VARCHAR(20) NOT NULL DEFAULT 'GLOBAL',
    dia_semana INT NULL,
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    activo_unico TINYINT GENERATED ALWAYS AS (
        CASE WHEN activo = 1 THEN 1 ELSE NULL END
    ) STORED,
    creado_por INT NULL,
    actualizado_por INT NULL,
    fecha_creacion DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    fecha_actualizacion DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_requerimientos_activos (tipo_requerimiento, fecha, id_turno, id_cargo, id_area, activo_unico),
    KEY ix_requerimientos_id_turno (id_turno),
    KEY ix_requerimientos_id_cargo (id_cargo),
    KEY ix_requerimientos_id_area (id_area),
    KEY ix_requerimientos_creado_por (creado_por),
    KEY ix_requerimientos_actualizado_por (actualizado_por),
    CONSTRAINT ck_requerimientos_cantidad_positiva CHECK (cantidad_requerida > 0),
    CONSTRAINT ck_requerimientos_tipo CHECK (tipo_requerimiento IN ('GLOBAL', 'FECHA')),
    CONSTRAINT ck_requerimientos_dia_semana CHECK (dia_semana IS NULL OR (dia_semana BETWEEN 1 AND 7)),
    CONSTRAINT fk_requerimientos_turnos
        FOREIGN KEY (id_turno) REFERENCES turnos (id_turno),
    CONSTRAINT fk_requerimientos_cargos
        FOREIGN KEY (id_cargo) REFERENCES cargos (id_cargo),
    CONSTRAINT fk_requerimientos_areas
        FOREIGN KEY (id_area) REFERENCES areas (id_area),
    CONSTRAINT fk_requerimientos_creado_por
        FOREIGN KEY (creado_por) REFERENCES usuarios (id_usuario),
    CONSTRAINT fk_requerimientos_actualizado_por
        FOREIGN KEY (actualizado_por) REFERENCES usuarios (id_usuario)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS preferencias_turno (
    id_preferencia INT AUTO_INCREMENT PRIMARY KEY,
    id_empleado INT NOT NULL,
    id_turno INT NOT NULL,
    tipo_preferencia VARCHAR(20) NOT NULL,
    peso INT NOT NULL DEFAULT 1,
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    activo_unico TINYINT GENERATED ALWAYS AS (
        CASE WHEN activo = 1 THEN 1 ELSE NULL END
    ) STORED,
    creado_por INT NULL,
    actualizado_por INT NULL,
    fecha_creacion DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    fecha_actualizacion DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_preferencias_activas (id_empleado, id_turno, activo_unico),
    KEY ix_preferencias_id_turno (id_turno),
    KEY ix_preferencias_creado_por (creado_por),
    KEY ix_preferencias_actualizado_por (actualizado_por),
    CONSTRAINT ck_preferencias_tipo CHECK (tipo_preferencia IN ('PREFERIDO', 'EVITAR')),
    CONSTRAINT ck_preferencias_peso_positivo CHECK (peso > 0),
    CONSTRAINT fk_preferencias_empleados
        FOREIGN KEY (id_empleado) REFERENCES empleados (id_empleado),
    CONSTRAINT fk_preferencias_turnos
        FOREIGN KEY (id_turno) REFERENCES turnos (id_turno),
    CONSTRAINT fk_preferencias_creado_por
        FOREIGN KEY (creado_por) REFERENCES usuarios (id_usuario),
    CONSTRAINT fk_preferencias_actualizado_por
        FOREIGN KEY (actualizado_por) REFERENCES usuarios (id_usuario)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS horarios (
    id_horario INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(150) NOT NULL,
    fecha_inicio DATE NOT NULL,
    fecha_fin DATE NOT NULL,
    id_area INT NULL,
    estado VARCHAR(20) NOT NULL DEFAULT 'BORRADOR',
    fitness_score DECIMAL(10, 2) NULL,
    penalizaciones TEXT NULL,
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    creado_por INT NULL,
    actualizado_por INT NULL,
    fecha_creacion DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    fecha_actualizacion DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    KEY ix_horarios_creado_por (creado_por),
    KEY ix_horarios_actualizado_por (actualizado_por),
    KEY ix_horarios_area_rango_estado (id_area, fecha_inicio, fecha_fin, estado, activo),
    CONSTRAINT ck_horarios_estado CHECK (estado IN ('BORRADOR', 'GENERADO', 'APROBADO', 'CANCELADO')),
    CONSTRAINT ck_horarios_rango_fechas CHECK (fecha_fin >= fecha_inicio),
    CONSTRAINT fk_horarios_id_area
        FOREIGN KEY (id_area) REFERENCES areas (id_area),
    CONSTRAINT fk_horarios_creado_por
        FOREIGN KEY (creado_por) REFERENCES usuarios (id_usuario),
    CONSTRAINT fk_horarios_actualizado_por
        FOREIGN KEY (actualizado_por) REFERENCES usuarios (id_usuario)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS horario_detalles (
    id_detalle INT AUTO_INCREMENT PRIMARY KEY,
    id_horario INT NOT NULL,
    fecha DATE NOT NULL,
    id_turno INT NOT NULL,
    id_empleado INT NOT NULL,
    id_cargo INT NOT NULL,
    id_area INT NULL,
    creado_por INT NULL,
    actualizado_por INT NULL,
    fecha_creacion DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    fecha_actualizacion DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY uq_horario_detalles_asignacion (id_horario, fecha, id_turno, id_empleado),
    KEY ix_detalles_id_turno (id_turno),
    KEY ix_detalles_id_empleado (id_empleado),
    KEY ix_detalles_id_cargo (id_cargo),
    KEY ix_detalles_id_area (id_area),
    KEY ix_detalles_creado_por (creado_por),
    KEY ix_detalles_actualizado_por (actualizado_por),
    CONSTRAINT fk_detalles_horarios
        FOREIGN KEY (id_horario) REFERENCES horarios (id_horario),
    CONSTRAINT fk_detalles_turnos
        FOREIGN KEY (id_turno) REFERENCES turnos (id_turno),
    CONSTRAINT fk_detalles_empleados
        FOREIGN KEY (id_empleado) REFERENCES empleados (id_empleado),
    CONSTRAINT fk_detalles_cargos
        FOREIGN KEY (id_cargo) REFERENCES cargos (id_cargo),
    CONSTRAINT fk_detalles_areas
        FOREIGN KEY (id_area) REFERENCES areas (id_area),
    CONSTRAINT fk_detalles_creado_por
        FOREIGN KEY (creado_por) REFERENCES usuarios (id_usuario),
    CONSTRAINT fk_detalles_actualizado_por
        FOREIGN KEY (actualizado_por) REFERENCES usuarios (id_usuario)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS solicitudes_permiso (
    id_permiso INT AUTO_INCREMENT PRIMARY KEY,
    id_empleado INT NOT NULL,
    tipo VARCHAR(50) NOT NULL,
    fecha_inicio DATE NOT NULL,
    fecha_fin DATE NOT NULL,
    motivo TEXT NULL,
    estado VARCHAR(20) NOT NULL DEFAULT 'PENDIENTE',
    fecha_solicitud DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    fecha_respuesta DATETIME NULL,
    aprobado_por INT NULL,
    observaciones TEXT NULL,
    fecha_creacion DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    fecha_actualizacion DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    KEY ix_permisos_id_empleado (id_empleado),
    KEY ix_permisos_aprobado_por (aprobado_por),
    CONSTRAINT ck_permisos_rango_fechas CHECK (fecha_fin >= fecha_inicio),
    CONSTRAINT fk_permisos_empleados
        FOREIGN KEY (id_empleado) REFERENCES empleados (id_empleado),
    CONSTRAINT fk_permisos_aprobado_por
        FOREIGN KEY (aprobado_por) REFERENCES usuarios (id_usuario)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS configuracion (
    id_configuracion INT AUTO_INCREMENT PRIMARY KEY,
    clave VARCHAR(100) NOT NULL,
    valor VARCHAR(255) NOT NULL,
    descripcion TEXT NULL,
    tipo VARCHAR(30) NOT NULL,
    unidad VARCHAR(30) NULL,
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    UNIQUE KEY uq_configuracion_clave (clave)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS generaciones_ia (
    id_generacion INT AUTO_INCREMENT PRIMARY KEY,
    id_usuario INT NULL,
    id_area INT NULL,
    id_horario INT NULL,
    algoritmo VARCHAR(100) NOT NULL,
    fecha_inicio DATE NULL,
    fecha_fin DATE NULL,
    parametros TEXT NULL,
    resultado TEXT NULL,
    fitness DECIMAL(10, 4) NULL,
    fitness_final DECIMAL(10, 4) NULL,
    cobertura_porcentaje DECIMAL(5, 2) NULL,
    total_empleados INT NULL,
    total_turnos INT NULL,
    total_requerimientos INT NULL,
    total_asignaciones INT NULL,
    total_conflictos INT NULL,
    tiempo_ejecucion_seg DECIMAL(10, 2) NULL,
    tiempo_ejecucion_ms INT NULL,
    fecha_generacion DATETIME NOT NULL,
    estado VARCHAR(30) NOT NULL,
    mensaje TEXT NULL,
    observaciones TEXT NULL,
    fecha_creacion DATETIME NULL,
    fecha_actualizacion DATETIME NULL,
    KEY ix_generaciones_ia_area_estado_fecha (id_area, estado, fecha_generacion),
    KEY ix_generaciones_ia_id_usuario (id_usuario),
    KEY ix_generaciones_ia_id_horario (id_horario),
    CONSTRAINT fk_generaciones_ia_usuario
        FOREIGN KEY (id_usuario) REFERENCES usuarios (id_usuario),
    CONSTRAINT fk_generaciones_ia_area
        FOREIGN KEY (id_area) REFERENCES areas (id_area),
    CONSTRAINT fk_generaciones_ia_horario
        FOREIGN KEY (id_horario) REFERENCES horarios (id_horario)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
