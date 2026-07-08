# Algoritmo IA y restricciones

> Documento complementario del flujo principal actual. La referencia técnica
> principal está en `docs/ia_algoritmo_genetico.md`; el endpoint de exposición
> es `POST /api/ia/generar-horario`.

## Estado MVP

El backend ya cuenta con un endpoint real de propuesta automatica en
`POST /api/ia/generar-horario`. Usa una aproximacion evolutiva simple en Python
puro, evalua restricciones con una funcion fitness y devuelve asignaciones,
metricas y conflictos explicables para revision administrativa.

El generador visible en `/admin/generador-ia` usa el contrato defendible del
MVP en `/api/ia/generar-horario`.

Cada ejecución del flujo principal se registra en `generaciones_ia` para dejar
trazabilidad académica: usuario solicitante, área, rango, estado, parámetros,
resultado resumido, métricas, conflictos y tiempo de ejecución.

La interpretacion oficial para el MVP es hospitalaria: el empleado no decide
libremente si trabaja cada turno. La IA parte de empleados activos,
contratos/horas, cargo, area, turnos activos, requerimientos de cobertura,
permisos aprobados y reglas laborales. Las disponibilidades se usan como
restricciones o excepciones administrativas; las preferencias se tratan como
señales blandas.

## Restricciones duras

- Cumplir requerimientos mínimos por área, cargo y turno.
- Respetar descanso mínimo entre turnos.
- No asignar empleados inactivos.
- No asignar turnos inactivos.
- No asignar dos turnos al mismo empleado en la misma fecha.
- No superar horas máximas semanales.
- Respetar disponibilidad explicita marcada como no disponible o no asignable.
- Respetar permisos aprobados como fechas no disponibles.
- Reportar requerimientos sin cobertura como conflicto critico
  `REQUIREMENT_UNCOVERED`.

El incumplimiento de una restricción dura debe reportarse como conflicto antes
de guardar un horario como versión final.

## Restricciones blandas

- Considerar preferencias de turno sin sacrificar cobertura.
- Balancear carga horaria entre empleados del mismo cargo y area.
- Penalizar exceso de noches y fines de semana.
- Penalizar desviacion importante frente a horas contratadas.
- Reducir conflictos.
- Evitar turnos repetitivos.

Las restricciones blandas reducen la calidad de la propuesta, pero no siempre
invalidan el horario.

## Metricas explicables

La respuesta de `/api/ia/generar-horario` conserva `asignaciones`,
`conflictos`, `metricas`, `fitness`, `cobertura_porcentaje` y
`conflictos_total`. Ademas puede exponer `restricciones_duras_cumplidas`,
`restricciones_blandas_score`, `balance_carga`, `desviacion_horas`,
`distribucion_noches`, `empleados_sobrecargados`, `permisos_respetados` y
`preferencias_respetadas` para explicar por que una propuesta es aceptable o
requiere revision.

## Pendiente para IA real

- Persistir resolución formal de conflictos.
- Convertir los checkboxes informativos del generador en parámetros reales solo
  si se decide que administración puede cambiar esos pesos.
- Modelar reemplazos entre cargos equivalentes y reglas sindicales/locales más
  detalladas.

## Compatibilidad legacy

La generación activa del MVP se realiza desde
`services/ia/horario_ia_service.py`. `services/algoritmo_service.py` y
`algorithms/` se conservan porque el endpoint histórico
`POST /api/horarios/generar` todavía los usa y hay pruebas asociadas. Su
eliminación o consolidación queda para un bloque posterior.
