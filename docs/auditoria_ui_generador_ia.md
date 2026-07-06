# Auditoria UI Generador IA

## Resumen

- Fecha de auditoria: 2026-07-03.
- Rama revisada: `desarrollo`.
- Pantalla principal: `/admin/generador-ia`.
- Flujo oficial auditado: `POST /api/ia/generar-horario`.
- Dataset usado en la auditoria original: seed ligero anterior. El script oficial actual consolidado es `scripts/demo_ia.py`.
- Credencial usada: `ia.ligero.planificador@optishift.local / DemoIA12345!`.
- Resultado general: el flujo preview -> guardar -> ver horario funciona, pero hay inconsistencias relevantes entre la UI y el backend, principalmente el selector de area hospitalaria, la semana por defecto y la calidad de cobertura del dataset ligero.

## Comandos ejecutados

```powershell
python scripts\demo_ia.py reset-seed
```

En esta terminal `python` no estaba disponible en PATH, por lo que se uso:

```powershell
venv\Scripts\python.exe scripts\demo_ia.py reset-seed
venv\Scripts\python.exe -m pytest tests\test_ia_horarios.py tests\test_mvp_frontend_api.py
```

Tambien se levanto Flask localmente en `http://127.0.0.1:5000` para probar login, paginas, APIs, preview y guardado por HTTP real.

## Preparacion de datos

Resultado del reset:

- Disponibilidades demo eliminadas: 3.
- Preferencias demo eliminadas: 10.
- Permisos demo eliminados: 3.
- Requerimientos demo desactivados: 21.
- Horarios demo cancelados/desactivados: 1.
- Empleados demo desactivados: 68.
- Usuarios demo desactivados: 22.
- Cargos demo desactivados: 4.
- Areas demo desactivadas: 3.
- Turnos demo desactivados: 3.

Esto confirma que habia historial demo acumulado antes del reset, pero el script lo limpio/desactivo dentro de su alcance.

Resultado del seed ligero:

- Empleados activos: 20.
- Turnos activos: 3.
- Requerimientos activos semana `2026-W30`: 21.
- Permisos demo: 3.
- Disponibilidades administrativas negativas demo: 3.
- Preferencias activas demo: 10.
- Duplicados activos de empleados demo: ninguno.
- Duplicados activos de requerimientos demo por fecha/turno/cargo/area: ninguno.

Nota: habia 4 horarios activos previos no necesariamente pertenecientes al dataset demo ligero. No afectaron la generacion IA. La prueba de guardado creo un nuevo horario activo, `id_horario=10`.

## Flujo UI/API probado

Paginas autenticadas con status 200:

| Pantalla | Resultado |
| --- | --- |
| `/admin/generador-ia` | 200 |
| `/admin/horarios` | 200 |
| `/admin/horarios?id_horario=10` | 200 |
| `/admin/requerimientos` | 200 |
| `/admin/permisos` | 200 |
| `/admin/disponibilidad` | 200 |
| `/admin/preferencias` | 200 |

Endpoints relacionados:

| Endpoint | Resultado |
| --- | --- |
| `POST /api/auth/login` | 200, rol `Planificador` |
| `GET /api/ia/estado?fecha_inicio=2026-07-20&fecha_fin=2026-07-26` | 200 |
| `POST /api/ia/generar-horario` con `guardar_resultado=false` | 200 |
| `POST /api/ia/generar-horario` con `guardar_resultado=true` | 200 |
| `GET /api/horarios/10` | 200 |
| `GET /api/horarios/10/detalles` | 200, 17 detalles |

## Network y payloads

Preview enviado:

```json
{
  "fecha_inicio": "2026-07-20",
  "fecha_fin": "2026-07-26",
  "guardar_resultado": false,
  "tamano_poblacion": 12,
  "generaciones": 15,
  "probabilidad_mutacion": 0.1,
  "elite_size": 2,
  "semilla_random": 123456
}
```

Resultado preview:

- Status: 200.
- Tiempo aproximado: 10.602 s.
- `guardado`: `false`.
- No retorno `id_horario`.
- Asignaciones generadas: 17.
- Cobertura: 62.96%.
- Conflictos: 8.
- Fitness: 8201.6.
- El conteo de horarios activos no cambio despues del preview.

Guardado enviado:

```json
{
  "fecha_inicio": "2026-07-20",
  "fecha_fin": "2026-07-26",
  "guardar_resultado": true,
  "tamano_poblacion": 12,
  "generaciones": 15,
  "probabilidad_mutacion": 0.1,
  "elite_size": 2,
  "semilla_random": 123456
}
```

Resultado guardado:

- Status: 200.
- Tiempo aproximado: 10.455 s.
- `guardado`: `true`.
- `id_horario`: 10.
- Estado en base: `GENERADO`.
- Detalles guardados: 17.
- Los detalles guardados coinciden con la propuesta generada.
- Navegacion esperada: `/admin/horarios?id_horario=10`.

Errores probados:

- Semana por defecto de la UI `2026-W27` -> `NO_ACTIVE_REQUIREMENTS`, status 400.
- Fecha fin menor que fecha inicio -> `INVALID_DATE_RANGE`, status 400.
- Enviar `id_area` al endpoint oficial -> `INVALID_FIELDS`, status 400.

## Cumplimiento UI vs backend

| Item | Cumple | Evidencia | Clasificacion |
| --- | --- | --- | --- |
| Semana de planificacion filtra requerimientos | Si | `2026-W27` devuelve 0 requerimientos; el dataset actual de `2026-W30` devuelve 63. La respuesta usa `2026-07-20` a `2026-07-26`. | OK |
| Contador de requerimientos por semana | Si, como mensaje de estado | El placeholder muestra totales desde `/api/ia/estado`. No hay tarjetas KPI dedicadas. | P3 |
| Semana por defecto adecuada para demo ligera | No | La UI abre en `2026-W27`, pero el seed ligero esta en `2026-W30`. | P1 |
| Area hospitalaria filtra generacion | No | El selector existe, pero `buildAiParams()` no lee `data-ai-area` y el backend rechaza `id_area`. | P1 |
| Checkboxes de reglas configurables | No, son informativos | Estan `disabled` y no se envian. Esto es defendible para MVP, pero visualmente parecen controles. | P2 |
| Horas maximas | Si en resultado probado | No hubo violaciones de horas maximas en detalles guardados. | OK |
| Permisos aprobados | Si en resultado probado | No hubo asignaciones a empleados con permiso aprobado. | OK |
| Descanso minimo | Si como restriccion backend | No aparecieron conflictos de descanso en la respuesta guardada. La UI no lo desglosa. | P2 |
| Requerimientos activos del rango | Si | El dataset actual usa 63 requerimientos activos de `2026-W30`, repartidos por area y por turnos Manana, Tarde y Noche. | OK |
| Preferencias `PREFERIDO` y `EVITAR` | Parcial | El backend calcula preferencias y reporta `preferencias_respetadas`; la UI no explica respetadas/incumplidas salvo conflictos. | P2 |
| Disponibilidad administrativa `disponible=false` | Si | No hubo asignaciones que violen los 3 bloqueos demo. La UI no la diferencia en resultados. | P2 |
| Preview no guarda | Si | Conteo de horarios activos no cambio despues de `guardar_resultado=false`. | OK |
| Guardar crea horario `GENERADO` | Si | `id_horario=10`, estado `GENERADO`, 17 detalles. | OK |
| Ver horario guardado | Si | `/admin/horarios?id_horario=10` carga y `/api/horarios/10/detalles` devuelve 17. | OK |

## Hallazgos principales

### P1 - Debe corregirse antes de presentar

1. El selector de area hospitalaria no tiene efecto real.
   - La UI lo muestra como parametro, pero el payload no incluye area.
   - El backend oficial no acepta `id_area`; responde `INVALID_FIELDS`.
   - Recomendacion MVP: quitar el selector o convertirlo en texto informativo. Implementarlo de verdad requiere ampliar contrato y backend, por lo que es mas riesgoso antes de demo.

2. La semana por defecto no coincide con el seed ligero.
   - La pantalla abre con `2026-W27`.
   - El dataset ligero esta en `2026-W30`.
   - Primer intento sin cambiar semana falla con `NO_ACTIVE_REQUIREMENTS`.
   - Recomendacion MVP: cambiar el valor por defecto a `2026-W30` para la demo o calcular la primera semana con requerimientos activos.

3. El dataset ligero genera cobertura baja en la prueba auditada.
   - Cobertura: 62.96%.
   - Cupos requeridos: 27.
   - Cupos cubiertos: 17.
   - Conflictos: 8, todos de requerimientos no cubiertos.
   - Recomendacion MVP: decidir si la demo quiere mostrar conflictos o una propuesta casi completa. Si el objetivo es "flujo al 100%", ajustar datos/parametros de demo antes que tocar la logica central de IA.

### P2 - Mejora importante no bloqueante

1. Los checkboxes deshabilitados se entienden a medias.
   - Son indicadores, no parametros.
   - Recomendacion MVP: reemplazarlos por indicadores no editables tipo lista de reglas aplicadas. Es mas simple y defendible que parametrizar pesos/reglas ahora.

2. La UI no desglosa metricas operativas importantes.
   - El backend devuelve `cupos_requeridos`, `cupos_cubiertos`, `permisos_respetados`, `preferencias_respetadas`, `restricciones_duras_cumplidas`, etc.
   - La UI solo muestra cobertura, conflictos, fitness y asignaciones.
   - Recomendacion: mostrar al menos cupos cubiertos/requeridos y un resumen de reglas duras/blandas.

3. El boton "Ver horario" aparece despues del preview aunque todavia no existe horario guardado.
   - Si se hace clic antes de guardar, solo muestra toast.
   - Recomendacion: deshabilitarlo u ocultarlo hasta que exista `id_horario`.

4. El selector de area se llena con `/api/areas?incluir_inactivos=true`.
   - Si se implementa el filtro de area, no deberia ofrecer areas inactivas para generacion.

5. Las preferencias y disponibilidad no se explican claramente en el resultado.
   - La UI no diferencia preferencia blanda, bloqueo administrativo y permiso aprobado en una lectura resumida.

### P3 - Opcional o mejora futura

1. No se crearon pruebas E2E nuevas.
   - No habia Playwright ni Selenium instalado.
   - Se uso HTTP real, Flask local, Edge headless para DOM basico y pruebas automatizadas existentes.
   - Crear E2E real con Playwright seria util, pero implica agregar infraestructura.

2. Agregar evidencia visual persistente.
   - No se dejaron capturas en el repo.
   - Para una auditoria formal posterior conviene guardar screenshots de pantalla inicial, resultado IA y detalle de horario.

## Cosas que funcionan bien

- El endpoint oficial se mantiene: `POST /api/ia/generar-horario`.
- Preview usa `guardar_resultado=false` y no persiste.
- Guardado usa `guardar_resultado=true` y crea horario en estado `GENERADO`.
- La vista `/admin/horarios?id_horario=<ID>` carga el detalle guardado.
- El payload de semana se calcula correctamente desde el input `type=week`.
- El timeout frontend esta configurado en 120 s.
- Los botones usan estado de carga y se deshabilitan durante generacion/guardado.
- Los errores 400 devuelven mensajes claros.
- Las paginas relacionadas cargan autenticadas.
- Las pruebas existentes de IA/frontend pasan.

## Cosas incompletas o que la UI promete de mas

- "Area hospitalaria" parece parametro de generacion, pero no lo es.
- Las reglas aparecen como checkboxes, aunque no se pueden configurar.
- La UI dice que considera permisos, descansos, preferencias y disponibilidad, pero el resultado no explica claramente cuales se respetaron o bloquearon.
- El fitness se muestra sin contexto; para usuarios no tecnicos no explica si el resultado es bueno o malo.
- La cobertura baja del dataset ligero puede dar la impresion de que la IA falla, aunque el backend esta reportando conflictos correctamente.

## Riesgos para la demo

| Riesgo | Impacto | Prioridad |
| --- | --- | --- |
| Abrir con `2026-W27` y generar sin cambiar semana | Error visible `NO_ACTIVE_REQUIREMENTS` | P1 |
| Seleccionar area y esperar filtro real | Inconsistencia funcional evidente | P1 |
| Cobertura 62.96% en dataset ligero | Puede percibirse como demo incompleta | P1 |
| Resultados no explican reglas respetadas | Dificulta defensa academica | P2 |
| "Ver horario" antes de guardar | Friccion UX menor | P2 |

## Recomendaciones priorizadas

1. P1: Para MVP academico, convertir "Area hospitalaria" en informativo o quitarlo de la pantalla hasta que el backend soporte filtro real.
2. P1: Cambiar semana por defecto a `2026-W30` o autoseleccionar una semana con requerimientos activos.
3. P1: Ajustar el dataset/parametros de demo para obtener una propuesta con mejor cobertura, o preparar la narrativa de conflictos si se quiere demostrar deteccion de problemas.
4. P2: Reemplazar checkboxes disabled por indicadores de reglas aplicadas.
5. P2: Mostrar `cupos_cubiertos/cupos_requeridos`, `permisos_respetados`, `preferencias_respetadas` y `restricciones_duras_cumplidas`.
6. P2: Deshabilitar "Ver horario" hasta que `apiState.aiHorarioId` exista.
7. P3: Agregar E2E con Playwright cuando se decida incorporar esa dependencia.

## Pruebas automatizadas ejecutadas

```text
tests\test_ia_horarios.py ..................
tests\test_mvp_frontend_api.py ....
22 passed in 32.50s
```

## Estado final de la auditoria

- No se modifico logica de aplicacion.
- No se cambio el endpoint oficial.
- Se creo un horario real durante la prueba de guardado: `id_horario=10`.
- No se hizo commit.

## Correcciones aplicadas despues de la auditoria

- La pantalla `/admin/generador-ia` abre por defecto en `2026-W30`, semana demo
  oficial con requerimientos activos (`2026-07-20` a `2026-07-26`).
- El selector de area hospitalaria ahora es funcional y obligatorio. La UI carga
  solo areas activas y envia `id_area` al endpoint oficial.
- `POST /api/ia/generar-horario` genera por area y semana. El preview mantiene
  `guardar_resultado=false`; el guardado mantiene `guardar_resultado=true` y
  crea horarios en estado `GENERADO`.
- `GET /api/ia/estado` acepta `id_area`, filtra conteos por area/semana e
  informa si ya existe un horario activo para esa combinacion.
- El guardado bloquea duplicados activos por area y semana con
  `SCHEDULE_ALREADY_EXISTS_FOR_AREA_WEEK`. El preview puede mostrar advertencia
  y enlace al horario existente.
- El modelo `Horario` ahora conserva `id_area` para asociar cada cabecera con
  el area planificada.
- La pantalla `/admin/horarios` permite cancelar/eliminar logicamente horarios
  `GENERADO` y `APROBADO`. Los horarios cancelados no bloquean una nueva
  generacion para la misma area/semana.
- Se agrego un flujo MVP para resolver conflictos de requerimientos sin cubrir:
  la UI muestra un modal con fecha, turno, area, cargo, cupos y motivo; el
  backend lista candidatos elegibles/bloqueados y valida la asignacion manual.
- Los checkboxes deshabilitados fueron reemplazados por indicadores visuales de
  reglas aplicadas por la IA.
- La UI muestra metricas operativas ampliadas: cobertura, cupos cubiertos y
  requeridos, asignaciones, conflictos, restricciones duras, permisos,
  preferencias y fitness.
- El fitness se explica como penalizacion: menor fitness indica mejor solucion.
- Los conflictos de requerimientos no cubiertos se traducen a mensajes
  operativos con fecha, turno, cargo y area.
- El boton `Ver horario` queda oculto durante preview y solo aparece cuando la
  respuesta guardada incluye `id_horario`.
- El dataset oficial quedo distribuido por areas: 7 requerimientos para
  Emergencia, 7 para UCI y 7 para Hospitalizacion en `2026-W30`.
- Se mantuvieron parametros frontend ligeros (`tamano_poblacion=12` y
  `generaciones=15`) porque el dataset demo por area alcanza cobertura alta con
  tiempos de generacion adecuados para una demo en vivo.
