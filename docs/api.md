# API de Cargos, Empleados y Turnos

Todos los endpoints descritos aquí requieren una sesión autenticada y un
usuario activo. Las solicitudes con cuerpo deben usar
`Content-Type: application/json`.

Las respuestas siguen este formato general:

```json
{
  "success": true,
  "message": "Operación realizada correctamente",
  "data": {}
}
```

En caso de error, `success` es `false`, `data` es `null` y la respuesta
incluye `error_code`. Los códigos HTTP usados son `200` para consultas y
actualizaciones, `201` para creación, `400` para datos inválidos, `401` para
una sesión no autenticada, `403` para una cuenta inactiva, `404` para recursos
inexistentes, `409` para conflictos de unicidad y `415` para un tipo de
contenido no soportado.

## Cargos

### `GET /api/cargos`

Lista los cargos activos. El parámetro opcional `activo` acepta `true`
(valor predeterminado), `false` o `all`.

### `GET /api/cargos/<id>`

Obtiene un cargo por su identificador, incluido si está inactivo.

### `POST /api/cargos`

Crea un cargo activo.

```json
{
  "nombre": "Enfermería",
  "descripcion": "Atención clínica"
}
```

`nombre` es obligatorio, único sin distinguir mayúsculas y minúsculas, y
admite hasta 100 caracteres. `descripcion` es opcional.

### `PUT /api/cargos/<id>`

Actualiza `nombre` y/o `descripcion`. No permite modificar desde el cliente
los campos de estado o auditoría.

### `PATCH /api/cargos/<id>/desactivar`

Realiza una baja lógica asignando `activo = false`. La fila no se elimina de
la base de datos.

## Empleados

### `GET /api/empleados`

Lista los empleados activos. El parámetro opcional `activo` acepta `true`
(valor predeterminado), `false` o `all`.

### `GET /api/empleados/<id>`

Obtiene un empleado por su identificador, incluido si está inactivo. La
respuesta incluye datos resumidos del usuario y del cargo relacionados.

### `POST /api/empleados`

Crea un empleado activo.

```json
{
  "id_usuario": 2,
  "id_cargo": 1,
  "cedula": "10000001",
  "nombres": "Ana María",
  "apellidos": "Pérez López",
  "telefono": "+57 300 123 4567",
  "horas_contratadas": 40,
  "horas_maximas_semana": 48,
  "fecha_ingreso": "2026-06-01"
}
```

Son obligatorios `id_usuario`, `id_cargo`, `cedula`, `nombres` y
`apellidos`. El usuario y el cargo deben existir y estar activos. La cédula
debe ser única y un usuario no puede estar asociado a más de un empleado.
`fecha_ingreso` usa el formato `YYYY-MM-DD`. Las horas contratadas no pueden
superar las horas máximas semanales.

### `PUT /api/empleados/<id>`

Actualiza uno o varios campos admitidos del empleado y vuelve a validar las
relaciones y restricciones de unicidad. No permite modificar desde el cliente
`activo` ni los campos de auditoría.

### `PATCH /api/empleados/<id>/desactivar`

Realiza una baja lógica asignando `activo = false`. La fila y sus relaciones
con Usuario y Cargo se conservan.

## Turnos

### `GET /api/turnos`

Lista los turnos activos ordenados por identificador. El parámetro opcional
`activo` acepta `true` (valor predeterminado), `false` o `all`.

Ejemplo de respuesta:

```json
{
  "success": true,
  "message": "Turnos obtenidos correctamente",
  "data": {
    "turnos": [
      {
        "id_turno": 1,
        "nombre": "Noche",
        "hora_inicio": "22:00:00",
        "hora_fin": "06:00:00",
        "duracion_horas": 8.0,
        "cruza_medianoche": true,
        "activo": true,
        "creado_por": 1,
        "actualizado_por": 1,
        "fecha_creacion": "2026-06-23T10:00:00",
        "fecha_actualizacion": "2026-06-23T10:00:00"
      }
    ],
    "total": 1
  }
}
```

### `GET /api/turnos/<id>`

Obtiene un turno por su identificador, incluido si está inactivo.

### `POST /api/turnos`

Crea un turno activo.

```json
{
  "nombre": "Noche",
  "hora_inicio": "22:00",
  "hora_fin": "06:00"
}
```

Los tres campos son obligatorios. `nombre` es único sin distinguir
mayúsculas y minúsculas y admite hasta 50 caracteres. Las horas aceptan los
formatos `HH:MM` y `HH:MM:SS`; no pueden ser iguales. El servidor calcula
`cruza_medianoche` y `duracion_horas`. Los nombres de turnos inactivos también
permanecen reservados.

Ejemplo de respuesta:

```json
{
  "success": true,
  "message": "Turno creado correctamente",
  "data": {
    "id_turno": 1,
    "nombre": "Noche",
    "hora_inicio": "22:00:00",
    "hora_fin": "06:00:00",
    "duracion_horas": 8.0,
    "cruza_medianoche": true,
    "activo": true,
    "creado_por": 1,
    "actualizado_por": 1,
    "fecha_creacion": "2026-06-23T10:00:00",
    "fecha_actualizacion": "2026-06-23T10:00:00"
  }
}
```

### `PUT /api/turnos/<id>`

Actualiza uno o varios de los campos `nombre`, `hora_inicio` y `hora_fin`.
Cada cambio de horario recalcula la duración y si el turno cruza medianoche.
No permite modificar desde el cliente el estado, los valores derivados ni
los campos de auditoría.

### `PATCH /api/turnos/<id>/desactivar`

Realiza una baja lógica asignando `activo = false`. La fila y sus relaciones
se conservan en la base de datos.
