# Algoritmo genético MVP

> Documento legacy / referencia histórica. El flujo principal actual está
> documentado en `docs/ia_algoritmo_genetico.md` y se ejecuta mediante
> `services/ia/horario_ia_service.py` con `POST /api/ia/generar-horario`.

El planificador genera un horario para los requerimientos activos incluidos en
un rango de fechas. La implementación prioriza claridad académica y mantiene
separadas la representación, las restricciones, el fitness y la orquestación.

## Representación del cromosoma

Un `Chromosome` contiene una lista de genes. Cada gen representa una asignación
válida de un empleado a un cupo de un requerimiento:

```json
{
  "fecha": "2026-07-01",
  "id_turno": 1,
  "id_cargo": 2,
  "id_empleado": 5,
  "id_requerimiento": 3
}
```

Los cupos no cubiertos no se representan con genes vacíos. Se calculan al
comparar la cantidad de genes de cada requerimiento con su
`cantidad_requerida`. El cromosoma también conserva su `fitness_score` y el
resumen de penalizaciones.

## Población inicial

Para cada individuo se recorren los requerimientos en orden aleatorio. Sus
cupos se intentan llenar con empleados activos del cargo requerido, disponibles
en la fecha y turno, sin repetir empleado para la misma fecha y turno. Una
disponibilidad explícita con `disponible = false` excluye al empleado; la
ausencia de un registro de disponibilidad no lo excluye.

El tamaño predeterminado de la población es 30.

## Función fitness

La aptitud parte de 100 puntos, resta penalizaciones, suma bonificaciones y
limita el resultado al rango de 0 a 100. Los pesos del MVP son:

| Concepto | Efecto |
| --- | ---: |
| Cupo requerido no cubierto | -20 por cupo |
| Asignación inválida | -100 por asignación |
| Sobrecobertura | -10 por asignación extra |
| Preferencia `PREFERIDO` | +2 por cada punto de peso |
| Preferencia `EVITAR` | -3 por cada punto de peso |
| Desbalance de carga | -1.5 por turno de diferencia máxima |
| Exceso nocturno | -3 por turno nocturno después del segundo |

El resumen registra componentes y métricas: cupos requeridos, cubiertos y no
cubiertos, asignaciones válidas e inválidas, preferencias respetadas o evitadas,
desbalance y exceso nocturno. Este resumen se serializa como JSON en
`horarios.penalizaciones`.

## Restricciones duras

Una asignación solo entra al cromosoma si:

- el empleado está activo;
- el cargo del empleado coincide con el requerido;
- no existe una disponibilidad explícita marcada como no disponible;
- el empleado no está asignado dos veces en la misma fecha y turno;
- la fecha pertenece al rango solicitado.

La reparación posterior al cruce y a la mutación vuelve a aplicar estas reglas
y limita la cobertura a `cantidad_requerida`. Los cupos imposibles de cubrir se
mantienen sin gen y reciben la penalización fuerte del fitness.

## Restricciones blandas

El fitness premia asignaciones a turnos `PREFERIDO`, penaliza turnos `EVITAR`,
la diferencia entre la carga máxima y mínima de empleados activos y más de dos
turnos que cruzan medianoche para un mismo empleado.

## Selección y cruce

La selección usa torneos de hasta tres individuos. El cruce toma aleatoriamente
genes de ambos padres; después repara duplicados, incompatibilidades y
sobrecobertura e intenta completar cupos todavía vacíos con candidatos válidos.
Si no se ejecuta el cruce, el hijo es una copia independiente del primer padre.

## Mutación

Con la probabilidad configurada se elige un requerimiento al azar, se elimina
una de sus asignaciones y se repara el cromosoma. Esto permite reemplazar el
empleado y explorar combinaciones con preferencias o cargas diferentes.

## Criterio de parada

Se ejecuta un número fijo de generaciones, 50 de forma predeterminada. En cada
generación se conserva el mejor individuo (elitismo) y se reemplaza el resto de
la población mediante selección, cruce y mutación. El mejor individuo final es
el que se persiste.

## Persistencia

`AlgoritmoService` consulta los datos activos, ejecuta el planificador y guarda
la cabecera `Horario` con estado `GENERADO`, fitness y penalizaciones. Luego
guarda los genes válidos como `HorarioDetalle`. Cabecera y detalles se escriben
en una sola transacción; ante un error se revierte todo.

## Limitaciones del MVP

- Un empleado tiene un único cargo y no se modelan equivalencias entre cargos.
- No se limitan horas contratadas o máximas semanales.
- No se detectan descansos mínimos entre turnos de fechas consecutivas.
- La carga se mide por cantidad de turnos, no por horas de distinta duración.
- El umbral nocturno es fijo en dos turnos por periodo.
- El criterio de parada no detecta convergencia anticipada.
- Al ser estocástico, dos ejecuciones válidas pueden producir horarios distintos.
