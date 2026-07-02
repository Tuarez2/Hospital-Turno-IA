# Algoritmo IA y restricciones

## Estado MVP

El backend ya cuenta con un endpoint real de propuesta automatica en
`POST /api/ia/generar-horario`. Usa una aproximacion evolutiva simple en Python
puro, evalua restricciones con una funcion fitness y devuelve asignaciones,
metricas y conflictos explicables para revision administrativa.

El generador visible en `/admin/generador-ia` puede seguir usando una capa
controlada para la experiencia visual, pero el contrato de IA defendible del
MVP esta en `/api/ia/generar-horario`.

## Restricciones duras

- Cumplir requerimientos mínimos por área, cargo y turno.
- Respetar descanso mínimo entre turnos.
- No asignar empleados inactivos.
- No asignar turnos inactivos.
- No asignar dos turnos al mismo empleado en la misma fecha.
- No superar horas máximas semanales.
- Respetar disponibilidad explicita marcada como no disponible.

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
- Persistir resolución formal de conflictos.
- Convertir los checkboxes del generador en parámetros del algoritmo real.
- Sincronizar completamente la pantalla `/admin/generador-ia` con las metricas
  reales del endpoint IA.
