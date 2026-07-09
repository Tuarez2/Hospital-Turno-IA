# API de planificación de OptiShift AI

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

En caso de error, `success` es `false` y la respuesta incluye `error_code`.
`data` normalmente es `null`, salvo errores que devuelven contexto accionable,
por ejemplo el horario existente al bloquear un duplicado. Los códigos HTTP usados son `200` para consultas y
actualizaciones, `201` para creación, `400` para datos inválidos, `401` para
una sesión no autenticada, `403` para una cuenta inactiva, `404` para recursos
inexistentes, `409` para conflictos de unicidad y `415` para un tipo de
contenido no soportado.

## Endpoints agregados para conexión MVP frontend

### `POST /api/auth/login`

Autentica únicamente por correo electrónico. No acepta `nombre_usuario` ni
`username` como identificador de acceso.

```json
{
  "email": "admin@optishift.local",
  "password": "Admin123!",
  "remember_me": false
}
```

Si el correo no existe, el formato no es válido o la contraseña es incorrecta,
la respuesta usa el mensaje `Correo o contraseña incorrectos`.

### `POST /api/auth/register`

El registro público está deshabilitado para evitar cuentas `Empleado` sin ficha
laboral asociada.

Respuesta:

```json
{
  "success": false,
  "message": "El registro público está deshabilitado. Solicita la creación de usuario a administración.",
  "error_code": "PUBLIC_REGISTRATION_DISABLED",
  "data": null
}
```

### `GET /api/roles`

Catálogo protegido de roles base. Requiere rol `Administrador` o
`Planificador`. No existen endpoints públicos para crear o eliminar roles.

Parámetro opcional:

```text
activo=true|false|all
```

Respuesta:

```json
{
  "roles": [
    {
      "id_rol": 1,
      "nombre": "Administrador",
      "descripcion": "Acceso completo al sistema",
      "activo": true
    }
  ],
  "total": 3
}
```

### `/api/usuarios`

Administración básica de cuentas. Todos los endpoints de este grupo requieren
rol `Administrador`. No exponen `password_hash` y no eliminan físicamente
usuarios.

Endpoints:

```text
GET /api/usuarios
GET /api/usuarios/<id>
POST /api/usuarios
PUT /api/usuarios/<id>
PATCH /api/usuarios/<id>/activar
PATCH /api/usuarios/<id>/desactivar
PATCH /api/usuarios/<id>/reset-password
```

Crear usuario:

```json
{
  "nombre_usuario": "planificador.local",
  "correo": "planificador@optishift.local",
  "id_rol": 2,
  "password": "Planificador123!",
  "activo": true
}
```

`POST /api/usuarios` no crea usuarios con rol `Empleado`; esos accesos deben
nacer desde `POST /api/empleados/registrar-completo` para mantener la ficha
laboral asociada.

Reset manual de contraseña:

```json
{
  "nueva_password": "Empleado123!"
}
```

No se permite desactivar la propia cuenta conectada ni dejar el sistema sin un
administrador activo.

### `POST /api/empleados/registrar-completo`

Crea en una sola transacción un `Usuario` con rol `Empleado` y su registro
`Empleado`. Si falla cualquier parte se hace rollback.

```json
{
  "nombres": "Ana",
  "apellidos": "Torres",
  "cedula": "1310000001",
  "telefono": "0990000001",
  "id_cargo": 1,
  "id_area": 1,
  "horas_contratadas": 40,
  "horas_maximas_semana": 48,
  "activo": true,
  "correo_acceso": "ana.torres@optishift.local",
  "password_temporal": "TempPass123!",
  "confirm_password": "TempPass123!"
}
```

La cédula y el celular deben tener exactamente 10 dígitos. El correo de acceso
debe ser único. La contraseña se guarda con `password_hash`, nunca en texto
plano.

La gestión de acceso se realiza principalmente desde la ficha del empleado.
`/api/usuarios` se conserva para administración secundaria y compatibilidad,
pero el flujo operativo recomendado es:

```text
PATCH /api/empleados/<id_empleado>/usuario/estado
PATCH /api/empleados/<id_empleado>/usuario/reset-password
```

Activar/desactivar acceso:

```json
{ "activo": false }
```

Reset de contraseña:

```json
{ "nueva_password": "Empleado123!" }
```

### `GET /api/dashboard/resumen`

Retorna KPIs y listas para el dashboard:

```json
{
  "empleados_activos": 48,
  "turnos_dia": 36,
  "cobertura_actual": 92,
  "cobertura_estado": "parcial",
  "cobertura_mensaje": "Cobertura parcial calculada desde asignaciones reales.",
  "requerimientos_hoy": 39,
  "conflictos": 4,
  "conflictos_estado": "detectados",
  "conflictos_mensaje": "Se detectaron 4 conflicto(s) con los datos actuales.",
  "turnos_hoy": [],
  "turnos_hoy_mensaje": "No hay turnos asignados para hoy.",
  "alertas": [],
  "resumen_operativo": [],
  "resumen_ia": "La cobertura actual es 92% y quedan 4 cupo(s) sin cubrir."
}
```

`cobertura_actual` y `conflictos` se calculan desde requerimientos y
asignaciones reales. Si no hay requerimientos para la fecha actual,
`cobertura_actual` puede ser `null` y la interfaz muestra un estado vacío.
El dashboard evalúa conflictos operativos con la información disponible:
requerimientos no cubiertos, permisos aprobados, disponibilidad bloqueada,
doble asignación diaria y compatibilidad cargo/área. No representa una
bitácora de eventos; el bloque visual muestra un resumen operativo actual.

### `GET /api/generador-ia/datos-base`

Endpoint de compatibilidad. Retorna conteos y catálogos reales para alimentar
el flujo visible como “Generar horarios”.

### `POST /api/generador-ia/generar-borrador`

Endpoint de compatibilidad que delega en el servicio IA real. Requiere los
mismos datos mínimos que `POST /api/ia/generar-horario` y no crea datos de
muestra.

```json
{
  "fecha_inicio": "2026-07-01",
  "fecha_fin": "2026-07-07",
  "id_area": 2,
  "guardar_resultado": true
}
```

## IA y optimización de horarios

El módulo `services/ia` implementa el flujo oficial del MVP académico para
proponer horarios hospitalarios 24/7. Por defecto no persiste el resultado; si
se envia `guardar_resultado: true`, guarda una cabecera `Horario` en estado
`GENERADO` y sus detalles usando los modelos existentes. Un horario `GENERADO`
es una propuesta para revisión; cuando administración lo cambia a `APROBADO`,
queda publicado y visible para empleados.

Los requerimientos principales son plantillas globales:

```json
{
  "tipo_requerimiento": "GLOBAL",
  "id_area": 1,
  "id_turno": 1,
  "id_cargo": 3,
  "cantidad_requerida": 3
}
```

`fecha` sigue disponible para registros legacy con `tipo_requerimiento:
"FECHA"`, pero no es obligatoria para el flujo principal. Al generar horarios,
la IA toma los requerimientos globales activos del área y los expande en
memoria para cada fecha del rango seleccionado; no crea requerimientos
duplicados por día.

Problema optimizado:

- Variables de decisión: asignaciones `{fecha, id_turno, id_empleado}`.
- Función objetivo: minimizar penalizaciones; menor `mejor_fitness` significa
  mejor propuesta.
- Restricciones duras: empleado activo, turno activo, cargo/area compatible,
  no doble turno en la misma fecha, disponibilidad administrativa explicita
  marcada como no asignable, permisos aprobados, horas maximas semanales,
  descanso minimo y cobertura por cargo/area.
- Restricciones blandas: preferencias de turno, desviacion contra horas
  contratadas, noches, fines de semana y equilibrio de carga entre empleados
  del mismo cargo/area.
- Método: algoritmo genético con población inicial, evaluación por fitness,
  selección por torneo, cruce, mutación, elitismo y reparación de candidatos.

La fórmula base usa pesos ajustables en `services/ia/fitness.py`:

```text
fitness =
    conflictos_duros * 1000
  + cobertura_incumplida * 800
  + exceso_horas * 500
  + descanso_incumplido * 400
  + preferencias_incumplidas * 50
  + desequilibrio_carga * 20
  + desviacion_horas_contratadas * 8
  + noches_excesivas * 30
  + fines_semana_excesivos * 25
```

Los pesos grandes protegen restricciones duras; las preferencias tienen menor
peso porque son deseables, pero no deben superar cobertura ni seguridad.
La IA no requiere que cada empleado declare disponibilidad diaria: por defecto,
un empleado activo y compatible puede ser asignado salvo que exista un permiso
aprobado, una restriccion administrativa explicita o una restriccion laboral
dura que lo impida.

### `POST /api/ia/generar-horario`

Genera una propuesta automatica por area hospitalaria y rango semanal. Si
`guardar_resultado` es `false`, no guarda registros. Si es `true`, persiste el
resultado generado como horario `GENERADO`.

```json
{
  "fecha_inicio": "2026-07-20",
  "fecha_fin": "2026-07-26",
  "id_area": 1,
  "guardar_resultado": false,
  "tamano_poblacion": 30,
  "generaciones": 50,
  "probabilidad_mutacion": 0.1,
  "elite_size": 2,
  "semilla_random": 42
}
```

`id_area` es obligatorio, debe existir y estar activo. La IA solo usa
requerimientos activos del area seleccionada dentro del rango, y solo asigna
empleados activos compatibles con esa area y cargo. Los parametros opcionales
son `guardar_resultado`, `nombre`, `tamano_poblacion`, `generaciones`,
`probabilidad_mutacion`, `elite_size` y `semilla_random`.

La generación no aplica reglas especiales por usuario autenticado. El rango,
área y datos almacenados en base de datos son la fuente de verdad.
Cada ejecución queda registrada en `generaciones_ia` con parámetros
principales, resultado resumido, estado, métricas y tiempo de ejecución.

Si ya existe un horario activo en estado `GENERADO`, `APROBADO` o `PUBLICADO`
para la misma area y semana, el preview puede generarse con advertencia, pero
el guardado se bloquea con `SCHEDULE_ALREADY_EXISTS_FOR_AREA_WEEK` y devuelve
el `id_horario` existente cuando es posible.

Los permisos con estado `APROBADO` bloquean asignaciones de la IA durante todo
su rango (`fecha_inicio <= fecha_turno <= fecha_fin`). Los permisos
`PENDIENTE` o `RECHAZADO` no bloquean la generacion. Si no existe alternativa
para cubrir un requerimiento porque todos los empleados elegibles tienen
permiso aprobado, el endpoint conserva la compatibilidad de respuesta y agrega
un conflicto en `conflictos`.

Respuesta exitosa:

```json
{
  "success": true,
  "message": "Horario generado correctamente",
  "data": {
    "periodo": {
      "fecha_inicio": "2026-07-20",
      "fecha_fin": "2026-07-26"
    },
    "fecha_inicio": "2026-07-20",
    "fecha_fin": "2026-07-26",
    "id_area": 1,
    "area_nombre": "Emergencia",
    "semana": "2026-W30",
    "metricas": {
      "fitness": 0,
      "cobertura_porcentaje": 100,
      "conflictos_total": 0,
      "horas_promedio": 40,
      "restricciones_duras_cumplidas": true,
      "restricciones_blandas_score": 100,
      "balance_carga": 0,
      "desviacion_horas": 0,
      "distribucion_noches": {},
      "empleados_sobrecargados": [],
      "permisos_respetados": true,
      "preferencias_respetadas": 0
    },
    "asignaciones": [
      {
        "id_empleado": 5,
        "empleado": "Ana Torres",
        "id_turno": 1,
        "turno": "Mañana",
        "fecha": "2026-07-01",
        "hora_inicio": "07:00",
        "hora_fin": "15:00",
        "estado": "propuesto"
      }
    ],
    "conflictos": [],
    "guardado": false
  }
}
```

Ejemplo de conflicto por permiso aprobado:

```json
{
  "tipo": "PERMISO_APROBADO_CONFLICT",
  "severidad": "CRITICA",
  "mensaje": "Empleado con permiso aprobado asignado en fecha no disponible.",
  "id_empleado": 3,
  "fecha": "2026-07-10"
}
```

Errores propios del endpoint:

| HTTP | `error_code` | Causa |
| --- | --- | --- |
| 400 | `MISSING_FIELDS` | Falta `fecha_inicio` o `fecha_fin` |
| 400 | `INVALID_DATE` | Fecha distinta de `YYYY-MM-DD` |
| 400 | `INVALID_DATE_RANGE` | La fecha final es anterior a la inicial |
| 400 | `INVALID_PARAMETERS` | Parámetros inválidos o fuera de rango |
| 400 | `MISSING_FIELDS` | Falta `id_area`, `fecha_inicio` o `fecha_fin` |
| 400 | `AREA_INACTIVE` | El area esta inactiva |
| 400 | `NO_ACTIVE_EMPLOYEES` | No hay empleados activos |
| 400 | `NO_ACTIVE_REQUIREMENTS_FOR_AREA` | No hay requerimientos activos para esta área y semana |
| 404 | `AREA_NOT_FOUND` | El area no existe |
| 409 | `SCHEDULE_ALREADY_EXISTS_FOR_AREA_WEEK` | Ya existe un horario activo para la misma area y semana |
| 400 | `NO_ACTIVE_SHIFTS` | No hay turnos activos |
| 400 | `NO_ACTIVE_REQUIREMENTS_FOR_AREA` | No hay requerimientos activos para el area y periodo |
| 409 | `SCHEDULE_ALREADY_EXISTS_FOR_AREA_WEEK` | Ya existe un horario activo para esa area y semana |
| 500 | `DATABASE_ERROR` | No fue posible guardar el resultado solicitado |
| 500 | `INTERNAL_ERROR` | Error inesperado durante la generación |

### `GET /api/ia/estado`

Devuelve un diagnostico corto para saber si el modulo IA tiene datos minimos.
Acepta `fecha_inicio`, `fecha_fin` e `id_area` como query params para filtrar
conteos por area y semana, e informa si ya existe un horario activo para esa
misma combinacion.

```json
{
  "success": true,
  "message": "Estado del modulo IA obtenido correctamente",
  "data": {
    "ia_activa": true,
    "empleados_suficientes": true,
    "turnos_cargados": true,
    "requerimientos_cargados": false,
    "totales": {
      "empleados_activos": 12,
      "turnos_activos": 3,
      "requerimientos_activos": 0
    },
    "area": {
      "id_area": 1,
      "nombre": "Emergencia"
    },
    "horario_existente_activo": false,
    "horario_existente": null,
    "recomendaciones": [
      "Cargar requerimientos globales activos por área, turno y cargo."
    ]
  }
}
```

### `GET /api/ia/generaciones`

Lista las últimas ejecuciones registradas de IA. Requiere rol `Administrador`
o `Planificador`. Acepta filtros opcionales `id_area`, `estado` y `limite`
(máximo 100).

```text
GET /api/ia/generaciones?id_area=1&estado=EXITOSA&limite=10
```

### `GET /api/ia/generaciones/<id_generacion>`

Obtiene el detalle de una ejecución, incluyendo `parametros` y `resultado`
resumido. No incluye contraseñas ni datos sensibles.

### `GET /api/horarios/borrador-actual`

Devuelve el horario BORRADOR activo. Si no hay detalles persistidos, retorna
una vista temporal usando empleados, turnos y áreas reales. Es un endpoint de
compatibilidad y no reemplaza el flujo principal `/api/ia/generar-horario`.

### `PATCH /api/horarios/<id>/guardar-borrador`

Mantiene el horario como BORRADOR activo.

### `PATCH|DELETE /api/horarios/<id>/descartar`

Marca el horario como `CANCELADO` e inactivo.

### `PATCH|DELETE /api/horarios/<id>/cancelar`

Realiza baja logica de un horario `GENERADO` o `APROBADO`. Cambia el estado a
`CANCELADO`, lo marca como inactivo y libera la combinacion area/semana para
generar otro horario. No elimina fisicamente cabecera ni detalles.

### `GET /api/horarios/<id>/conflictos/candidatos`

Lista candidatos para resolver un requerimiento sin cubrir. Parametros
aceptados: `fecha`, `id_turno`, `id_area`, `id_cargo` e `id_requerimiento`.
Devuelve empleados elegibles y empleados bloqueados con razones como permiso
aprobado, disponibilidad administrativa negativa, cargo incompatible, area
incompatible, horas maximas o solapamiento.

### `POST /api/horarios/<id>/resolver-conflicto`

Asigna manualmente un empleado elegible a un requerimiento pendiente. La
asignacion se valida contra restricciones duras antes de crear el
`HorarioDetalle`.

```json
{
  "id_requerimiento": 1,
  "id_empleado": 10
}
```

### `GET /api/permisos`

Lista solicitudes de permiso.

### `GET /api/permisos/<id>`

Obtiene una solicitud de permiso.

### `POST /api/permisos`

Crea una solicitud. Desde empleado siempre se usa estado pendiente; desde admin
puede enviarse `estado` inicial.

```json
{
  "id_empleado": 1,
  "tipo_permiso": "Cita médica",
  "fecha_inicio": "2026-07-02",
  "fecha_fin": "2026-07-02",
  "motivo": "Control médico",
  "estado": "PENDIENTE"
}
```

### `PATCH /api/permisos/<id>/aprobar`

Aprueba una solicitud.

### `PATCH /api/permisos/<id>/rechazar`

Rechaza una solicitud.

Ambas acciones actualizan `estado`, `fecha_respuesta`, `fecha_actualizacion`,
`aprobado_por` y `observaciones` cuando se envía una respuesta. Es una
trazabilidad mínima de resolución, no una bitácora avanzada de auditoría.

### `GET /api/empleado/mi-horario`

Retorna turnos del empleado asociado al usuario autenticado solo desde horarios
activos en estado `APROBADO`. No retorna `BORRADOR`, `GENERADO` ni
`CANCELADO`; si no hay publicaciones, responde con lista vacía y el mensaje
“Aún no tienes horarios publicados.”. Si la sesión no tiene empleado asociado,
responde `404` con `EMPLEADO_PROFILE_NOT_FOUND`.

### `GET /api/empleado/mi-perfil`

Retorna datos personales, usuario, cargo, área y horas contratadas del
empleado autenticado. Requiere que el usuario tenga un empleado asociado.

### `GET /api/empleado/mis-permisos`

Lista las solicitudes del empleado autenticado.

### `POST /api/empleado/cambiar-password`

Actualiza la contraseña del usuario empleado autenticado. Valida contraseña
actual, complejidad de la nueva contraseña y confirmación; guarda únicamente
el hash.

```json
{
  "password_actual": "EmpleadoPass123",
  "password_nueva": "NuevaPass123",
  "confirm_password": "NuevaPass123"
}
```

### `POST /api/empleado/mis-permisos`

Crea una solicitud propia en estado `PENDIENTE`.

```json
{
  "tipo_permiso": "Cita médica",
  "fecha_inicio": "2026-07-02",
  "fecha_fin": "2026-07-02",
  "motivo": "Control médico"
}
```

### `PATCH /api/turnos/<id>/estado`

Activa o desactiva explícitamente un turno.

```json
{
  "activo": true
}
```

## Áreas

Un área representa una unidad hospitalaria operativa donde se planifican
turnos, por ejemplo Emergencia, UCI, Pediatría u Hospitalización. A diferencia
del cargo, que describe la función o habilidad del empleado, el área describe
el lugar o servicio principal donde trabaja.

### `GET /api/areas`

Lista las áreas activas. Por defecto no incluye áreas inactivas. Para incluir
todas use:

```text
GET /api/areas?incluir_inactivos=true
```

### `GET /api/areas/<id_area>`

Obtiene un área por su identificador, incluso si está inactiva.

### `POST /api/areas`

Crea un área activa.

```json
{
  "nombre": "Emergencia",
  "descripcion": "Área hospitalaria para atención inmediata"
}
```

Ejemplo de respuesta:

```json
{
  "id_area": 1,
  "nombre": "Emergencia",
  "descripcion": "Área hospitalaria para atención inmediata",
  "activo": true
}
```

`nombre` es obligatorio, único sin distinguir mayúsculas, minúsculas ni
espacios externos, y admite hasta 100 caracteres. `descripcion` es opcional.

### `PUT /api/areas/<id_area>`

Actualiza `nombre` y/o `descripcion`.

### `PATCH /api/areas/<id_area>/desactivar`

Realiza una baja lógica asignando `activo = false`. Si existen empleados o
requerimientos activos asociados, retorna `409` con
`AREA_HAS_ACTIVE_DEPENDENCIES`.

### `PATCH /api/areas/<id_area>/activar`

Reactiva un área previamente desactivada.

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

### `PUT|PATCH /api/cargos/<id>`

Actualiza `nombre` y/o `descripcion`. No permite modificar desde el cliente
los campos de estado o auditoría.

### `PATCH /api/cargos/<id>/estado`

Activa o desactiva explícitamente un cargo. Solo admite un booleano `activo`:

```json
{
  "activo": true
}
```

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
  "id_area": 1,
  "cedula": "1000000001",
  "nombres": "Ana María",
  "apellidos": "Pérez López",
  "telefono": "3001234567",
  "horas_contratadas": 40,
  "horas_maximas_semana": 48,
  "fecha_ingreso": "2026-06-01"
}
```

Son obligatorios `id_usuario`, `id_cargo`, `cedula`, `nombres` y
`apellidos`. El usuario y el cargo deben existir y estar activos. La cédula
debe tener exactamente 10 dígitos, ser única, y un usuario no puede estar
asociado a más de un empleado. El celular, cuando se envía, debe tener 10
dígitos.
`fecha_ingreso` usa el formato `YYYY-MM-DD`. Las horas contratadas no pueden
superar las horas máximas semanales. `id_area` es opcional por compatibilidad
con datos existentes; cuando se envía, el área debe existir y estar activa. La
respuesta incluye `id_area`, `area_nombre` y el objeto resumido `area` si la
relación existe.

### `PUT|PATCH /api/empleados/<id>`

Actualiza uno o varios campos admitidos del empleado y vuelve a validar las
relaciones y restricciones de unicidad. No permite modificar desde el cliente
`activo` ni los campos de auditoría.

### `PATCH /api/empleados/<id>/estado`

Activa o desactiva explícitamente un empleado. Solo admite un booleano
`activo`:

```json
{
  "activo": false
}
```

Cuando `activo=false`, también se desactiva el usuario asociado si no tiene rol
`Administrador`. La reactivación del empleado no reactiva automáticamente el
usuario, para respetar bloqueos administrativos de acceso.

### `PATCH /api/empleados/<id>/desactivar`

Realiza una baja lógica asignando `activo = false`. La fila y sus relaciones
con Usuario y Cargo se conservan. Aplica la misma regla de desactivar el
usuario asociado no administrador.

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

## Disponibilidades

Una disponibilidad representa una restriccion o excepcion administrativa para
un empleado, fecha y turno. La ausencia de registros no significa que el
empleado no pueda trabajar: la IA considera asignable a un empleado activo,
compatible y sin bloqueos. Un registro explicito con `disponible=false`
bloquea la asignacion; `disponible=true` confirma que no hay bloqueo puntual,
pero no es requisito para ser asignado. No puede existir más de un registro
para la misma combinación de empleado, fecha y turno.

### `GET /api/disponibilidades`

Lista disponibilidades ordenadas por identificador. Admite los filtros
opcionales `id_empleado`, `id_turno`, `fecha` (`YYYY-MM-DD`) y `disponible`
(`true` o `false`). Los filtros pueden combinarse.

```text
GET /api/disponibilidades?id_turno=2&disponible=true
```

Ejemplo de respuesta:

```json
{
  "success": true,
  "message": "Disponibilidades obtenidas correctamente",
  "data": {
    "disponibilidades": [
      {
        "id_disponibilidad": 1,
        "id_empleado": 1,
        "id_turno": 2,
        "fecha": "2026-07-01",
        "disponible": false,
        "motivo": "Permiso médico",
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

### `GET /api/disponibilidades/<id>`

Obtiene una disponibilidad por identificador. Retorna `404` si no existe.

### `POST /api/disponibilidades`

Crea una disponibilidad. El empleado y el turno son obligatorios, deben
existir y estar activos. `fecha` es obligatoria y usa el formato
`YYYY-MM-DD`; `disponible` es booleano y toma `true` por defecto; `motivo` es
opcional.

```json
{
  "id_empleado": 1,
  "id_turno": 2,
  "fecha": "2026-07-01",
  "disponible": false,
  "motivo": "Permiso médico"
}
```

Una combinación duplicada de empleado, fecha y turno retorna `409` con
`error_code` igual a `DISPONIBILIDAD_ALREADY_EXISTS`.

### `PUT /api/disponibilidades/<id>`

Actualiza uno o varios de los campos admitidos: `id_empleado`, `id_turno`,
`fecha`, `disponible` y `motivo`. Se vuelven a validar las relaciones activas
y la restricción de unicidad. Los campos de auditoría no se aceptan desde el
cliente.

### `DELETE /api/disponibilidades/<id>`

Elimina físicamente la disponibilidad. A diferencia de los catálogos de
cargos, empleados y turnos, este recurso representa una condición puntual de
planificación y no maneja estado activo/inactivo. Retorna `404` si no existe.

## Requerimientos de Turno

Un requerimiento define cuántos empleados de un cargo se necesitan en una
fecha, turno y área. Para el generador IA se trata como restricción dura.
Solo puede existir un requerimiento activo para una misma combinación de área,
cargo y turno. Si `id_area` se omite, se conserva compatibilidad histórica.

### `GET /api/requerimientos`

Lista los requerimientos activos ordenados por identificador. Admite los
filtros opcionales `fecha` (`YYYY-MM-DD`), `id_turno`, `id_cargo`, `id_area` y
`activo`. `activo` acepta `true` (valor predeterminado), `false` o `all`;
todos los filtros pueden combinarse.

```text
GET /api/requerimientos?fecha=2026-07-01&id_turno=1&id_cargo=2&id_area=1
```

Ejemplo de respuesta:

```json
{
  "success": true,
  "message": "Requerimientos obtenidos correctamente",
  "data": {
    "requerimientos": [
      {
        "id_requerimiento": 1,
        "fecha": "2026-07-01",
        "id_turno": 1,
        "id_cargo": 2,
        "id_area": 1,
        "area_nombre": "Emergencia",
        "cantidad_requerida": 3,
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

### `GET /api/requerimientos/<id>`

Obtiene un requerimiento por identificador, incluido si está inactivo.
Retorna `404` con `REQUERIMIENTO_NOT_FOUND` si no existe.

### `POST /api/requerimientos`

Crea un requerimiento activo. La fecha, el turno, el cargo y la cantidad son
obligatorios. El turno y el cargo deben existir y estar activos; la cantidad
debe ser un entero mayor a cero.

```json
{
  "fecha": "2026-07-01",
  "id_turno": 1,
  "id_cargo": 2,
  "id_area": 1,
  "cantidad_minima": 3
}
```

`id_area` es opcional por compatibilidad inicial; si se envía, debe existir y
estar activa. Un duplicado activo retorna `409` con `error_code` igual a
`REQUERIMIENTO_ALREADY_EXISTS` y mensaje
`Ya existe un requerimiento activo para esta área, cargo y turno.`
`cantidad_requerida` sigue aceptándose como alias compatible.

### `PUT /api/requerimientos/<id>`

Actualiza uno o varios de los campos `fecha`, `id_turno`, `id_cargo`,
`id_area`, `cantidad_requerida` o `cantidad_minima`. Se vuelven a validar las
relaciones activas, la cantidad y la regla de unicidad. No permite modificar desde el cliente el
estado ni los campos de auditoría.

### `PATCH /api/requerimientos/<id>/desactivar`

Realiza una baja lógica asignando `activo = false`. El registro permanece en
la base de datos y puede consultarse con `activo=false` o `activo=all`.

### `PATCH /api/requerimientos/<id>/activar`

Reactiva un requerimiento si sus relaciones existen, están activas y no genera
un duplicado exacto activo.

## Preferencias de Turno

Una preferencia expresa si un empleado prefiere (`PREFERIDO`) o desea evitar
(`EVITAR`) un turno, junto con un peso entero positivo que representa su
importancia. Solo puede existir una preferencia activa para una misma
combinación de empleado y turno.

### `GET /api/preferencias-turno`

Lista las preferencias activas ordenadas por identificador. Admite los filtros
opcionales `id_empleado`, `id_turno`, `tipo_preferencia` y `activo`. El filtro
`activo` acepta `true` (valor predeterminado), `false` o `all`; los filtros se
pueden combinar.

```text
GET /api/preferencias-turno?id_empleado=1&activo=true
```

Ejemplo de respuesta:

```json
{
  "success": true,
  "message": "Preferencias de turno obtenidas correctamente",
  "data": {
    "preferencias": [
      {
        "id_preferencia": 1,
        "id_empleado": 1,
        "id_turno": 2,
        "tipo_preferencia": "PREFERIDO",
        "peso": 3,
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

### `GET /api/preferencias-turno/<id>`

Obtiene una preferencia por identificador, incluida si está inactiva. Retorna
`404` con `PREFERENCIA_NOT_FOUND` si no existe.

### `POST /api/preferencias-turno`

Crea una preferencia activa. `id_empleado`, `id_turno`, `tipo_preferencia` y
`peso` son obligatorios. El empleado y el turno deben existir y estar activos;
el tipo solo puede ser `PREFERIDO` o `EVITAR`, y el peso debe ser un entero
mayor a cero.

```json
{
  "id_empleado": 1,
  "id_turno": 2,
  "tipo_preferencia": "PREFERIDO",
  "peso": 3
}
```

Ejemplo para evitar un turno:

```json
{
  "id_empleado": 1,
  "id_turno": 3,
  "tipo_preferencia": "EVITAR",
  "peso": 2
}
```

Un duplicado activo para el mismo empleado y turno retorna `409` con
`error_code` igual a `PREFERENCIA_ALREADY_EXISTS`.

### `PUT /api/preferencias-turno/<id>`

Actualiza uno o varios campos entre `id_empleado`, `id_turno`,
`tipo_preferencia` y `peso`. Se vuelven a validar las relaciones activas, el
tipo, el peso y la unicidad. El estado y los campos de auditoría no se aceptan
desde el cliente.

```json
{
  "tipo_preferencia": "EVITAR",
  "peso": 2
}
```

### `PATCH /api/preferencias-turno/<id>/desactivar`

Realiza una baja lógica asignando `activo = false`. El registro se conserva y
puede consultarse con `activo=false` o `activo=all`. Tras desactivarlo, se puede
crear una nueva preferencia activa para el mismo empleado y turno.

### `PATCH /api/preferencias-turno/<id>/activar`

Reactiva la preferencia existente sin crear un nuevo registro. Valida que no
exista otra preferencia activa para el mismo empleado y turno.

## Horarios

Un horario es la cabecera de un resultado de planificación. Sus asignaciones
se guardan como detalles independientes, de modo que este módulo puede recibir
posteriormente los resultados del algoritmo genético sin acoplarse a él.

Todos los endpoints requieren un usuario autenticado y activo.

### `POST /api/horarios/generar`

Endpoint de compatibilidad que genera y persiste automáticamente un horario mediante el
algoritmo genético anterior. Se conserva por compatibilidad y pruebas; el flujo
principal usa `POST /api/ia/generar-horario`.

```json
{
  "nombre": "Horario semana 1 julio 2026",
  "fecha_inicio": "2026-07-01",
  "fecha_fin": "2026-07-07",
  "parametros": {
    "tamano_poblacion": 30,
    "generaciones": 50,
    "probabilidad_cruce": 0.8,
    "probabilidad_mutacion": 0.1
  }
}
```

`parametros` es opcional. Cada valor omitido usa el valor mostrado en el
ejemplo; los tamaños deben ser enteros positivos y las probabilidades deben
estar entre 0 y 1.

La creación exitosa responde `201`:

```json
{
  "success": true,
  "message": "Horario generado correctamente",
  "data": {
    "id_horario": 1,
    "nombre": "Horario semana 1 julio 2026",
    "fecha_inicio": "2026-07-01",
    "fecha_fin": "2026-07-07",
    "estado": "GENERADO",
    "fitness_score": 85.5,
    "penalizaciones": "{\"componentes\": {}, \"metricas\": {}}",
    "detalles": [
      {
        "id_detalle": 1,
        "id_horario": 1,
        "fecha": "2026-07-01",
        "id_turno": 1,
        "id_empleado": 5,
        "id_cargo": 2,
        "id_requerimiento": 3
      }
    ]
  }
}
```

El horario se guarda incluso si quedan cupos sin cubrir; esos cupos aparecen en
las métricas y reducen fuertemente el fitness. No se guarda ningún detalle que
viole una restricción dura.

Para ejecutar un escenario reproducible de desarrollo local, cargue
`database/seed.sql`, ejecute `scripts/create_admin.py` y, si necesita datos
académicos ficticios, ejecute `scripts/seed_initial_data.py`.

Errores propios del endpoint:

| HTTP | `error_code` | Causa |
| --- | --- | --- |
| 400 | `MISSING_FIELDS` | Falta nombre o alguna fecha |
| 400 | `INVALID_NAME` | Nombre vacío o mayor de 150 caracteres |
| 400 | `INVALID_DATE` | Fecha distinta de `YYYY-MM-DD` |
| 400 | `INVALID_DATE_RANGE` | La fecha final es anterior a la inicial |
| 400 | `INVALID_PARAMETERS` | Parámetros o probabilidades fuera de rango |
| 400 | `NO_ACTIVE_REQUIREMENTS` | No hay requerimientos activos en el periodo |
| 400 | `NO_ACTIVE_EMPLOYEES` | No hay empleados activos |
| 400 | `NO_ELIGIBLE_EMPLOYEES` | Ningún empleado puede cubrir ningún requerimiento |
| 500 | `DATABASE_ERROR` | No fue posible persistir la transacción |

### `GET /api/horarios`

Lista horarios reales guardados, ordenados por fecha de creación descendente e
ID descendente para mostrar primero los más recientes. Cada item incluye
cabecera, estado, fechas de auditoría, `total_detalles` y
`cantidad_asignaciones`. Admite los filtros opcionales `estado`,
`fecha_inicio`, `fecha_fin` y `activo`. Las fechas usan el formato
`YYYY-MM-DD`; `activo` acepta `true` (predeterminado), `false` o `all`.

```text
GET /api/horarios?estado=GENERADO&activo=all
```

### `GET /api/horarios/<id>`

Obtiene una cabecera por identificador, incluso si está inactiva. Incluye
detalles completos, asignaciones listas para la UI y `total_detalles`. Retorna
`404` con `HORARIO_NOT_FOUND` cuando no existe.

### `POST /api/horarios`

Crea un horario activo. `nombre`, `fecha_inicio`, `fecha_fin` y `estado` son
obligatorios. La fecha final no puede ser anterior a la inicial. Los estados
permitidos son `BORRADOR`, `GENERADO`, `APROBADO` y `CANCELADO`.
`fitness_score` es numérico y opcional. `penalizaciones` acepta texto, un
objeto JSON o una lista JSON; las estructuras JSON se almacenan serializadas.

```json
{
  "nombre": "Horario semana 1 julio 2026",
  "fecha_inicio": "2026-07-01",
  "fecha_fin": "2026-07-07",
  "estado": "BORRADOR"
}
```

### `PUT /api/horarios/<id>`

Actualiza uno o varios campos admitidos en la creación. Si se modifica el
rango, ningún detalle existente puede quedar fuera de las nuevas fechas. Los
campos de auditoría y `activo` no se aceptan desde el cliente.

### `PATCH /api/horarios/<id>/desactivar`

Realiza una baja lógica. La cabecera y sus detalles permanecen almacenados;
no se pueden agregar nuevas asignaciones a un horario inactivo.

### `PATCH /api/horarios/<id>/cancelar`

Cancela por baja logica un horario `GENERADO` o `APROBADO`: cambia
`estado = CANCELADO` y `activo = false`. Un horario cancelado deja de bloquear
la generacion de otro horario para la misma area y semana. Para MVP,
`PUBLICADO` queda bloqueado por la validacion actual.

### `GET /api/horarios/<id>/detalles`

Lista las asignaciones del horario. Admite los filtros opcionales `fecha`,
`id_turno`, `id_empleado`, `id_cargo` e `id_area`.

```text
GET /api/horarios/1/detalles?fecha=2026-07-01&id_turno=1
```

### `POST /api/horarios/<id>/detalles`

Agrega una asignación a un horario activo. El horario, turno, empleado y cargo
deben existir y estar activos; el empleado debe pertenecer al cargo indicado y
la fecha debe estar dentro del rango de la cabecera.

```json
{
  "fecha": "2026-07-01",
  "id_turno": 1,
  "id_empleado": 3,
  "id_cargo": 2,
  "id_area": 1
}
```

`id_area` es opcional; si se omite y el empleado tiene área principal, se usa
esa área. Si se envía, el área debe existir, estar activa y coincidir con el
área principal del empleado cuando esta esté definida. Las respuestas de
detalles incluyen `area_nombre` cuando la relación existe.

No se puede asignar dos veces al mismo empleado en la misma fecha y turno del
mismo horario. El duplicado retorna `409` con
`HORARIO_DETALLE_ALREADY_EXISTS`.

### `DELETE /api/horarios/<id>/detalles/<id_detalle>`

Elimina físicamente una asignación del horario. Retorna `404` con
`HORARIO_DETALLE_NOT_FOUND` si el detalle no existe o pertenece a otra
cabecera.

### `GET /api/horarios/<id>/conflictos/candidatos`

Lista candidatos para cubrir manualmente un requerimiento sin cubrir.

Parametros:

```text
id_requerimiento=<ID>
fecha=YYYY-MM-DD&id_turno=<ID>&id_area=<ID>&id_cargo=<ID>
```

Devuelve `empleados_elegibles`, `empleados_bloqueados`, razones de bloqueo
(`permiso aprobado`, `disponibilidad administrativa negativa`, `cargo
incompatible`, `area incompatible`, `descanso minimo`, `horas maximas`,
`solapamiento`, `empleado inactivo`) y la cobertura actual del requerimiento.

### `POST /api/horarios/<id>/resolver-conflicto`

Asigna un empleado elegible al requerimiento indicado:

```json
{
  "id_requerimiento": 1,
  "id_empleado": 10
}
```

Valida restricciones duras, crea `HorarioDetalle`, rechaza empleados no
elegibles con `EMPLOYEE_NOT_ELIGIBLE` y devuelve el horario y cobertura
actualizados.
