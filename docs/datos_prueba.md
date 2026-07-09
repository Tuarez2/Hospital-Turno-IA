# Datos iniciales académicos

OptiShift AI no depende de un modo demo. Para desarrollo local/académico existe
un script opcional que carga datos ficticios, realistas y coherentes con un
entorno hospitalario.

## Cómo ejecutar

Desde la raíz del proyecto:

```bash
python scripts/create_admin.py
python scripts/clean_demo_data.py
python scripts/seed_initial_data.py
```

`scripts/create_admin.py` crea o actualiza el administrador oficial local.
`scripts/clean_demo_data.py` elimina registros simulados antiguos si existen.
`scripts/seed_initial_data.py` crea catálogos y datos operativos iniciales.

## Administrador local

- Correo: `admin@optishift.local`
- Contraseña: `Admin123!`

Estas credenciales son sólo para entorno local/académico. La contraseña se
guarda hasheada en la base de datos.

## Datos creados por el seed inicial

Roles:

- Administrador
- Planificador
- Empleado

Áreas hospitalarias:

- Emergencia
- UCI
- Hospitalización
- Pediatría
- Cirugía
- Laboratorio

Cargos:

- Médico General
- Médico Intensivista
- Enfermero/a
- Auxiliar de Enfermería
- Técnico de Laboratorio
- Camillero

Turnos:

- Mañana: 07:00 a 15:00
- Tarde: 15:00 a 23:00
- Noche: 23:00 a 07:00

Empleados ficticios:

- Ana Belén Zambrano Vera
- Luis Fernando Cedeño Moreira
- María José Intriago Santos
- Carlos Andrés Mendoza Ruiz
- Valeria Estefanía Molina Castro
- Jorge Luis Paredes Vélez
- Daniela Carolina Vera Solórzano
- Kevin Alexander Quiroz Macías
- Andrea Monserrate Delgado Choez
- Miguel Ángel Alcívar Zamora

El script completa un total de 20 empleados ficticios con correos
`@optishift.local`, cédulas y celulares ficticios con formato ecuatoriano,
usuarios asociados, cargos, áreas, horas contratadas y estado activo.

También crea requerimientos semanales, algunas disponibilidades,
preferencias y permisos para probar el flujo real de planificación.

## Módulos listos para probar

- Login de administrador por correo.
- Dashboard con indicadores calculados desde base de datos.
- Gestión de áreas, cargos, empleados y turnos.
- Disponibilidad y preferencias de turno.
- Requerimientos de cobertura.
- Solicitudes de permisos.
- Generar horarios con datos reales cargados por seed.
- Horarios y revisión de conflictos.
