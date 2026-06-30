# Algoritmo IA y restricciones

## Estado MVP

El generador visible en `/admin/generador-ia` mantiene una lógica simulada
controlada. Usa datos reales de empleados, áreas, cargos, turnos y
requerimientos para ajustar métricas y mensajes, pero todavía no reemplaza la
generación real de `/api/horarios/generar`.

Si se selecciona un área específica, el mock filtra empleados y requerimientos
por esa área. Si se elige “Todas las áreas”, considera todas las áreas activas.

## Restricciones duras

- Cumplir requerimientos mínimos por área, cargo y turno.
- Respetar descanso mínimo entre turnos.
- No asignar empleados inactivos.
- No asignar turnos inactivos.
- No superar horas máximas semanales.
- Respetar permisos aprobados.

El incumplimiento de una restricción dura debe reportarse como conflicto antes
de guardar un horario como versión final.

## Restricciones blandas

- Priorizar preferencias.
- Balancear carga horaria.
- Reducir conflictos.
- Respetar disponibilidad cuando sea posible, según configuración.
- Evitar turnos repetitivos.

Las restricciones blandas reducen la calidad de la propuesta, pero no siempre
invalidan el horario.

## Pendiente para IA real

- Integrar permisos aprobados como bloqueo duro dentro del scheduler.
- Validar requerimientos mínimos por área/cargo/turno en el fitness final.
- Persistir resolución formal de conflictos.
- Convertir los checkboxes del generador en parámetros del algoritmo real.
- Mostrar métricas calculadas desde penalizaciones reales, no desde mock.
