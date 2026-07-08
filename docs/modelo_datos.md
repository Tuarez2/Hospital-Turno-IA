# Modelo de datos

## Áreas hospitalarias

`areas` representa unidades operativas del hospital, como Emergencia, UCI,
Hospitalización, Pediatría, Cirugía y Laboratorio. Sirve para agrupar empleados, definir
requerimientos de cobertura por área y mostrar asignaciones de horario con su
contexto operativo.

Un cargo describe la función o habilidad del empleado, por ejemplo Enfermero,
Auxiliar o Médico. Un área describe dónde trabaja o dónde se necesita cubrir
un turno. La planificación usa ambos conceptos: cargo para compatibilidad de
habilidades y área para cobertura hospitalaria.

Relaciones vigentes:

- Un área tiene muchos empleados.
- Un empleado pertenece a un área principal mediante `empleados.id_area`.
- Un área tiene muchos requerimientos mediante `requerimientos_turno.id_area`.
- Una cabecera de horario puede asociarse a un área mediante `horarios.id_area`.
- Una asignación de horario puede guardar el área mediante `horario_detalles.id_area`.

Los campos `id_area` en empleados, requerimientos, horarios y detalles son
nullable para no romper datos existentes. En integraciones nuevas del frontend
se espera enviar `id_area` cuando se cree un empleado, requerimiento, horario o
asignación.

## Semillas base

`database/seed.sql` crea o actualiza de forma idempotente:

- Emergencia
- UCI
- Hospitalización
- Pediatría
- Cirugía
- Laboratorio

Los nombres canónicos usan tildes correctas en español para evitar variantes
como `Pediatria`, `Cirugia` u `Hospitalizacion`.

## API relacionada

El catálogo de áreas está disponible en:

- `GET /api/areas`
- `GET /api/areas/<id_area>`
- `POST /api/areas`
- `PUT /api/areas/<id_area>`
- `PATCH /api/areas/<id_area>/desactivar`
- `PATCH /api/areas/<id_area>/activar`

## Generaciones IA

`generaciones_ia` registra la trazabilidad del endpoint principal
`POST /api/ia/generar-horario`. Guarda usuario solicitante, área, horario
creado si aplica, rango, estado, parámetros JSON, resultado resumido, fitness,
cobertura, totales operativos, conflictos y tiempo de ejecución.

Estados vigentes:

- `EXITOSA`
- `CONFLICTOS`
- `FALLIDA`
- `DUPLICADA`

El historial se consulta desde:

- `GET /api/ia/generaciones`
- `GET /api/ia/generaciones/<id_generacion>`
