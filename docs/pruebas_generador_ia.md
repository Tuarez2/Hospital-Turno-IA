# Pruebas del Generador IA

Esta guia prepara y valida la demo academica de `/admin/generador-ia` usando el
flujo oficial:

```text
POST /api/ia/generar-horario
```

## Preparar datos demo

Ejecutar desde la raiz del proyecto:

Para limpiar completamente la base local y dejar solo el dataset oficial:

```bash
venv\Scripts\python.exe scripts\demo_ia.py reset-local-total --confirm LIMPIAR_BD_LOCAL
venv\Scripts\python.exe scripts\demo_ia.py seed
venv\Scripts\python.exe scripts\demo_ia.py status
```

Para preparar solo demo sin borrar toda la base:

```bash
venv\Scripts\python.exe scripts\demo_ia.py reset-demo
venv\Scripts\python.exe scripts\demo_ia.py seed
```

El script oficial consolidado es:

```text
scripts/demo_ia.py
```

No se deben usar ni restaurar scripts demo separados.

## Dataset esperado

- Semana demo sugerida solo para usuarios demo: `2026-W30`.
- Rango consultado por la UI: `2026-07-20` a `2026-07-26`.
- Empleados demo IA activos: 24.
- Turnos demo IA activos: 3.
- Requerimientos demo IA activos: 63, distribuidos en 21 por Emergencia, 21 por
  UCI y 21 por Hospitalizacion, con cobertura para Manana, Tarde y Noche.
- Horarios demo IA activos despues de `reset-seed`: 0.
- Permisos aprobados demo: 2.
- Disponibilidades administrativas negativas demo: 2.

Credencial demo:

```text
admin.demo@optishift.local / DemoIA12345!
ia.demo.planificador@optishift.local / DemoIA12345!
```

## Probar preview

1. Iniciar sesion como planificador demo.
2. Abrir `/admin/generador-ia`.
3. Confirmar que aparece la etiqueta `Modo demo` y que la semana sugerida es
   `2026-W30`.
4. Seleccionar un area demo activa, por ejemplo `IA Demo Emergencia`.
5. Confirmar en Network que `/api/ia/estado` consulta:

```text
fecha_inicio=2026-07-20&fecha_fin=2026-07-26&id_area=<ID_AREA>
```

6. Presionar `Generar propuesta`.
7. Confirmar que el payload usa `guardar_resultado: false`.
8. Confirmar que la respuesta no trae `id_horario` y que no se crea horario.
9. Confirmar que no aparece activo el boton `Ver horario`.

Payload de referencia:

```json
{
  "fecha_inicio": "2026-07-20",
  "fecha_fin": "2026-07-26",
  "id_area": 1,
  "guardar_resultado": false,
  "tamano_poblacion": 12,
  "generaciones": 15,
  "probabilidad_mutacion": 0.1,
  "elite_size": 2,
  "semilla_random": 42
}
```

## Probar guardado

1. Despues del preview, presionar `Guardar horario`.
2. Confirmar que el payload usa `guardar_resultado: true`.
3. Confirmar que la respuesta trae `guardado: true` e `id_horario`.
4. Confirmar que el horario queda en estado `GENERADO` y con `id_area`.
5. Presionar `Ver horario`.
6. Confirmar navegacion a:

```text
/admin/horarios?id_horario=<ID>
```

Si ya existe un horario activo para la misma area y semana, el guardado debe
fallar con `SCHEDULE_ALREADY_EXISTS_FOR_AREA_WEEK` y la UI debe ofrecer ver el
horario existente o eliminar/cancelar el horario. Para volver a generar,
cancelar/eliminar el horario desde `/admin/horarios` o desde el aviso del
Generador IA cuando este permitido.

## Probar usuario normal

1. Iniciar sesion con un usuario que no use correo demo `@optishift.local` ni
   prefijo `admin_demo`/`ia_demo_`.
2. Abrir `/admin/generador-ia`.
3. Confirmar que no aparece `Modo demo`.
4. Confirmar que la semana no queda forzada a `2026-W30`.
5. Seleccionar cualquier area real activa y una semana con requerimientos.
6. Generar y guardar; si no hay requerimientos, debe aparecer:

```text
No hay requerimientos activos para esta área y semana.
```

## Metricas mostradas

La UI debe mostrar, con fallback seguro si alguna metrica no viene en la
respuesta:

- `cobertura_porcentaje`.
- `cupos_cubiertos / cupos_requeridos`.
- Asignaciones generadas.
- `conflictos_total`.
- `restricciones_duras_cumplidas`.
- `permisos_respetados`.
- `preferencias_respetadas`.
- `fitness`.

El fitness se explica en pantalla como:

```text
Menor fitness indica menor penalizacion y mejor solucion.
```

## Reglas aplicadas

Las reglas visibles en la pantalla son indicadores, no parametros configurables.
No se envian al backend como controles.

- Horas maximas aplicadas.
- Permisos aprobados bloquean asignaciones.
- Descanso minimo evaluado.
- Requerimientos activos del rango.
- Preferencias como regla blanda.
- Disponibilidad como excepcion administrativa.

## Area hospitalaria

El area hospitalaria es un filtro obligatorio del generador. La IA usa los
requerimientos activos del rango seleccionado para esa area y empleados activos
compatibles con el area y cargo requeridos.

Por eso el payload oficial debe incluir `id_area`.

## Cancelar y volver a generar

1. Guardar un horario para Emergencia en `2026-W30`.
2. Intentar guardarlo otra vez y confirmar el bloqueo de duplicado.
3. Abrir `/admin/horarios?id_horario=<ID>`.
4. Presionar `Eliminar horario` y confirmar la baja logica.
5. Volver a `/admin/generador-ia` y confirmar que se permite generar otro
   horario para Emergencia en la misma semana.

## Resolver conflictos

Cuando el resultado muestre un requerimiento sin cubrir:

1. Abrir el horario guardado.
2. Presionar `Resolver` en el conflicto.
3. Revisar fecha, turno, area, cargo, cobertura y motivo.
4. Elegir un empleado elegible.
5. Presionar `Asignar`.
6. Confirmar que se agrega el detalle y que las metricas/conflictos se
   recalculan al recargar.

## Conflictos esperados

Los conflictos tecnicos se traducen a mensajes operativos. Para
`REQUIREMENT_UNCOVERED` o `turno_sin_cubrir`, la UI debe mostrar:

```text
Requerimiento sin cubrir: fecha, turno, cargo y area.
```

Tambien debe resumir:

- Permisos aprobados respetados.
- Disponibilidad administrativa respetada.
- Preferencias respetadas.
- Requerimientos no cubiertos.

## Pruebas automatizadas recomendadas

```bash
venv\Scripts\python.exe scripts\demo_ia.py reset-local-total --confirm LIMPIAR_BD_LOCAL
venv\Scripts\python.exe scripts\demo_ia.py seed
venv\Scripts\python.exe scripts\demo_ia.py status
venv\Scripts\python.exe -m pytest tests\test_ia_horarios.py tests\test_mvp_frontend_api.py -q --tb=short
```

Si hay tiempo:

```bash
venv\Scripts\python.exe -m pytest -q --tb=short
```
