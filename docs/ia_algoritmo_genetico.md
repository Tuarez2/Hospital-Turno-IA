# IA y algoritmo genético de OptiShift AI

## Propósito

La IA de OptiShift AI no es un modelo entrenado de machine learning. Es un
módulo de optimización que usa reglas hospitalarias y un algoritmo genético
para construir propuestas de horarios 24/7.

El objetivo es asignar empleados activos a requerimientos de cobertura por
plantilla global de área, turno y cargo, minimizando penalizaciones y dejando conflictos
explicables cuando no es posible cubrir todo.

## Flujo principal del MVP

La generación activa del MVP se realiza desde:

```text
services/ia/horario_ia_service.py
POST /api/ia/generar-horario
```

Este es el flujo que debe presentarse en exposición académica. Los módulos
`services/algoritmo_service.py`, `algorithms/` y el endpoint histórico
`POST /api/horarios/generar` se conservan como compatibilidad o referencia
previa, pero no son la IA principal del MVP actual.

El servicio recibe:

- Área hospitalaria.
- Rango de fechas.
- Empleados activos del área.
- Turnos activos.
- Requerimientos globales activos por turno, cargo y área.
- Disponibilidades administrativas.
- Permisos aprobados.
- Preferencias de turno.
- Parámetros del algoritmo: tamaño de población, generaciones, mutación,
  elitismo y semilla aleatoria opcional.

## Por qué algoritmo genético

La planificación de turnos combina muchas restricciones y posibles
combinaciones. Un algoritmo genético permite explorar soluciones candidatas,
evaluarlas con una función fitness y mejorar progresivamente las mejores
propuestas sin probar todas las combinaciones posibles.

En el MVP se usa porque:

- Es explicable para exposición académica.
- Permite combinar reglas duras y blandas.
- Puede generar una propuesta aunque existan restricciones difíciles.
- Entrega métricas y conflictos revisables por administración.

## Representación de soluciones

Una solución candidata es una lista de asignaciones:

```text
{fecha, id_turno, id_empleado, id_cargo, id_area, id_requerimiento}
```

Cada asignación intenta cubrir un cupo requerido. El algoritmo genera una
población inicial, repara candidatos inválidos, evalúa fitness, selecciona
padres, cruza soluciones, aplica mutación y conserva una élite de mejores
candidatos.

Antes de construir la población, el servicio expande en memoria cada
requerimiento global activo del área para cada día del rango seleccionado. Esa
expansión no inserta registros en `requerimientos_turno`; sólo produce los
cupos lógicos que el algoritmo debe cubrir. Los requerimientos legacy con
`tipo_requerimiento="FECHA"` siguen siendo válidos si existen en el rango.

## Restricciones duras

Las restricciones duras representan reglas que protegen operación, seguridad o
consistencia de datos:

- Empleado activo.
- Turno activo.
- Cargo y área compatibles con el requerimiento.
- Sin turnos solapados.
- Sin doble turno el mismo día.
- Respeto de disponibilidad administrativa negativa.
- Respeto de permisos aprobados.
- Cobertura de requerimientos por área, cargo y turno.
- No exceder horas máximas semanales.
- Descanso mínimo entre turnos.

Si no se puede cumplir una regla dura, la propuesta reporta conflictos para
revisión.

## Restricciones blandas

Las restricciones blandas mejoran calidad y aceptabilidad, pero no deberían
superar seguridad ni cobertura:

- Preferencias de turno.
- Balance de carga entre empleados del mismo cargo/área.
- Desviación frente a horas contratadas.
- Distribución de noches.
- Distribución de fines de semana.

## Fitness

El fitness es una penalización: menor valor significa mejor propuesta.

Los pesos se centralizan en `services/ia/fitness.py`. Las penalizaciones más
altas protegen restricciones duras y cobertura; las preferencias pesan menos
porque son deseables, pero no deben sacrificar operación.

Componentes principales:

- Conflictos duros.
- Cobertura incumplida.
- Exceso de horas.
- Descanso incumplido.
- Preferencias incumplidas.
- Desequilibrio de carga.
- Desviación de horas contratadas.
- Noches y fines de semana excesivos.

## Conflictos

Los conflictos se generan a partir de la evaluación de restricciones. Ejemplos:

- `REQUIREMENT_UNCOVERED`: cupos requeridos sin cubrir.
- `PERMISO_APROBADO_CONFLICT`: permiso aprobado bloquea asignación.
- `turnos_solapados`: el empleado tendría turnos incompatibles.
- `descanso_insuficiente`: no se cumple descanso mínimo.
- `preferencia_ignorada`: regla blanda no satisfecha.

Estos conflictos se devuelven en la respuesta y también se resumen en la traza
de generación.

## Guardado de horarios

Si `guardar_resultado=false`, el endpoint devuelve una vista previa y no crea
horario.

Si `guardar_resultado=true`, crea:

- Una cabecera `horarios` con estado `GENERADO`.
- Detalles en `horario_detalles`.
- Penalizaciones/metricas serializadas en la cabecera.

El sistema bloquea duplicados activos para la misma área y semana cuando se
intenta guardar.

## Registro de ejecuciones

Cada ejecución del endpoint principal registra una fila en `generaciones_ia`.
Se registran ejecuciones exitosas, con conflictos, fallidas por datos
insuficientes y bloqueadas por duplicado.

Estados usados:

- `EXITOSA`: generación completada sin conflictos reportados.
- `CONFLICTOS`: generación completada con conflictos pendientes.
- `FALLIDA`: no fue posible generar por validación, falta de datos o error.
- `DUPLICADA`: se bloqueó el guardado por horario existente.

Campos relevantes:

- Usuario solicitante, si existe.
- Área y rango de fechas.
- Horario creado, si aplica.
- Parámetros principales del algoritmo.
- Resumen de resultado.
- Fitness final.
- Cobertura.
- Totales de empleados, turnos, requerimientos, asignaciones y conflictos.
- Tiempo de ejecución en milisegundos.
- Mensaje técnico breve.

Los parámetros y resultados se guardan como JSON en texto. No se guardan
contraseñas ni datos sensibles.

## Historial IA

Endpoints:

```text
GET /api/ia/generaciones
GET /api/ia/generaciones/<id_generacion>
```

Requieren usuario activo con rol `Administrador` o `Planificador`. El listado
permite filtrar por `id_area`, `estado` y limitar resultados con `limite`.
La interfaz principal ya no muestra “Últimas generaciones IA”; la revisión
operativa se realiza desde Horarios. La tabla `generaciones_ia` y sus endpoints
se conservan para trazabilidad técnica.

## Módulos legacy o de compatibilidad

La generación activa del MVP está en `services/ia/horario_ia_service.py`.

`services/algoritmo_service.py` y `algorithms/` se conservan como
compatibilidad académica porque el endpoint histórico
`POST /api/horarios/generar` todavía los usa y existen pruebas asociadas. No
deben eliminarse hasta cerrar un bloque de limpieza específico.

## Limitaciones del MVP

- No aprende automáticamente de datos históricos.
- No entrena modelos predictivos.
- No modela reemplazos complejos entre cargos equivalentes.
- No contempla todas las reglas laborales locales posibles.
- La calidad depende de catálogos, empleados, requerimientos y permisos bien
  cargados.
- La propuesta requiere revisión administrativa antes de publicarse.
