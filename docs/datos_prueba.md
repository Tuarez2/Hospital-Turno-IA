# Datos de prueba

El archivo `database/seed_dev.py` carga datos mínimos para probar el MVP de OptiShift AI en desarrollo.

## Cómo ejecutar

Desde la raíz del proyecto:

```bash
python database/seed_dev.py
```

El script usa la configuración actual del proyecto (`config.py` y `.env`), crea solo registros faltantes y muestra en consola qué datos fueron creados o ya existían. Si ocurre un error, realiza rollback.

## Usuarios de prueba

Administrador:
- Correo: admin@optishift.edu.ec
- Contraseña: Admin12345

Empleado:
- Correo: maria.intriago@optishift.edu.ec
- Contraseña: Empleado12345

Empleado:
- Correo: cristhian.tuarez@optishift.edu.ec
- Contraseña: Empleado12345

Empleado:
- Correo: ana.zambrano@optishift.edu.ec
- Contraseña: Empleado12345

Empleado:
- Correo: luis.vera@optishift.edu.ec
- Contraseña: Empleado12345

El login del MVP acepta únicamente correo electrónico. No debe iniciarse sesión
con `admin`, `maria.intriago` u otro nombre de usuario corto.

## Datos cargados

Roles:
- Administrador
- Empleado

Áreas:
- Emergencia
- UCI
- Pediatría
- Hospitalización

Cargos:
- Enfermera
- Médico residente
- Auxiliar
- Enfermero
- Jefe de área

Turnos:
- Mañana: 07:00 a 15:00, activo
- Tarde: 15:00 a 23:00, activo
- Noche: 23:00 a 07:00, activo
- Refuerzo: 10:00 a 14:00, inactivo

Empleados:
- María Intriago, Enfermera, Emergencia
- Cristhian Tuárez, Médico residente, UCI
- Ana Zambrano, Auxiliar, Hospitalización
- Luis Vera, Enfermero, Pediatría

Disponibilidades:
- María Intriago: lunes 2026-06-29, mañana, disponible
- María Intriago: miércoles 2026-07-01, mañana, disponible
- Cristhian Tuárez: martes 2026-06-30, tarde, disponible
- Cristhian Tuárez: viernes 2026-07-03, noche, no disponible
- Ana Zambrano: viernes 2026-07-03, noche, disponible
- Luis Vera: sábado 2026-07-04, mañana, no disponible

Preferencias:
- María Intriago: turno Mañana preferido, peso alto
- Cristhian Tuárez: evitar turno Noche, peso medio

Requerimientos:
- Emergencia, Mañana, Enfermera, mínimo 2
- UCI, Noche, Médico residente, mínimo 1
- Pediatría, Tarde, Auxiliar, mínimo 1
- Hospitalización, Noche, Enfermero, mínimo 1

Permisos:
- María Intriago: Permiso personal, 2026-07-01 a 2026-07-01, pendiente
- Cristhian Tuárez: Capacitación, 2026-07-03 a 2026-07-04, aprobado
- Ana Zambrano: Permiso médico, 2026-07-05 a 2026-07-06, pendiente

Horario:
- Borrador semanal de datos de prueba para la semana 2026-06-29 a 2026-07-05.
- Incluye asignaciones iniciales para María, Cristhian, Ana y Luis.

## Módulos listos para probar

- Login de administrador por correo.
- Login de empleados por correo.
- Dashboard con conteos base.
- Gestión y listado de áreas.
- Gestión y listado de cargos.
- Gestión de áreas dentro de la pantalla de Cargos.
- Gestión y listado de empleados.
- Gestión y listado de turnos.
- Disponibilidad.
- Preferencias de turno.
- Requerimientos de cobertura.
- Solicitudes de permisos.
- Solicitudes de permisos desde el portal empleado.
- Generador IA inicial con datos base.
- Horarios y borrador semanal.

## Pendiente detectado

El modelo actual de preferencias (`PreferenciaTurno`) no permite registrar una preferencia por día sin asociarla a un turno. Por eso no se carga la preferencia "Ana Zambrano: Día libre preferido, Domingo"; queda pendiente ampliar el modelo si esa regla será parte del MVP.
