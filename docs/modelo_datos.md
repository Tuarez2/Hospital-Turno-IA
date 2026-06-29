# Modelo de datos

## Áreas hospitalarias

`areas` representa unidades operativas del hospital, como Emergencia, UCI,
Pediatría y Hospitalización. Sirve para agrupar empleados, definir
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
- Una asignación de horario puede guardar el área mediante `horario_detalles.id_area`.

Los campos `id_area` en empleados, requerimientos y detalles son nullable para
no romper datos existentes. En integraciones nuevas del frontend se espera
enviar `id_area` cuando se cree un empleado, requerimiento o asignación.

## Semillas base

`database/seed.sql` crea o actualiza de forma idempotente:

- Emergencia
- UCI
- Pediatría
- Hospitalización

## API relacionada

El catálogo de áreas está disponible en:

- `GET /api/areas`
- `GET /api/areas/<id_area>`
- `POST /api/areas`
- `PUT /api/areas/<id_area>`
- `PATCH /api/areas/<id_area>/desactivar`
- `PATCH /api/areas/<id_area>/activar`
