# Pruebas rapidas del Generador IA

Esta guia sirve para preparar una demo academica rapida del modulo
`/admin/generador-ia` sin cambiar el flujo oficial:

```text
POST /api/ia/generar-horario
```

## Semilla ligera

Ejecutar desde la raiz del proyecto:

```bash
python scripts/reset_demo_ia.py
python scripts/seed_demo_ia_ligero.py
```

Si `python` no esta disponible en PATH, usar:

```bash
venv\Scripts\python.exe scripts\reset_demo_ia.py
venv\Scripts\python.exe scripts\seed_demo_ia_ligero.py
```

El reset solo desactiva o limpia registros marcados como demo IA
(`IA Demo`, `ia_demo`, `ia_ligero`, cedulas demo `880000`/`881000`). No toca
datos reales sin esas marcas. La semilla ligera es idempotente: si se ejecuta
varias veces, reutiliza o actualiza los registros demo sin duplicarlos.

## Datos que crea

- 20 empleados demo activos.
- 3 turnos activos reutilizados si ya existen.
- 21 requerimientos activos en la semana `2026-W30`.
- 3 permisos aprobados.
- 3 bloqueos por disponibilidad administrativa negativa.
- 5 preferencias `PREFERIDO`.
- 5 preferencias `EVITAR`.
- 1 grupo de requerimientos de tecnicos dificil pero cubrible.

Periodo de prueba:

```text
2026-07-20 a 2026-07-26
Semana ISO: 2026-W30
```

Si tambien se ejecuto la semilla demo completa, ejecutar primero
`scripts/reset_demo_ia.py`. El contador de la pantalla muestra los
requerimientos activos de la semana seleccionada, no todos los requerimientos
activos historicos de la base.

## Probar desde la UI

1. Iniciar sesion como administrador o planificador.
2. Abrir `/admin/generador-ia`.
3. Seleccionar la semana `2026-W30`.
4. Presionar `Generar propuesta`.
5. Verificar que aparezcan cobertura, conflictos, fitness y cantidad de
   asignaciones.
6. Si hay error o timeout, la pantalla debe mostrar un mensaje visible y el
   boton debe volver a su estado normal.

## Probar `guardar_resultado=false`

Desde Network o un cliente HTTP:

```http
POST /api/ia/generar-horario
Content-Type: application/json
```

```json
{
  "fecha_inicio": "2026-07-20",
  "fecha_fin": "2026-07-26",
  "guardar_resultado": false,
  "tamano_poblacion": 12,
  "generaciones": 15,
  "probabilidad_mutacion": 0.1,
  "elite_size": 2,
  "semilla_random": 42
}
```

Resultado esperado:

- `guardado: false`.
- No debe retornar `id_horario`.
- Debe retornar `metricas`, `asignaciones` y `conflictos`.

## Probar `guardar_resultado=true`

```json
{
  "fecha_inicio": "2026-07-20",
  "fecha_fin": "2026-07-26",
  "guardar_resultado": true,
  "nombre": "IA Demo ligera W30",
  "tamano_poblacion": 12,
  "generaciones": 15,
  "probabilidad_mutacion": 0.1,
  "elite_size": 2,
  "semilla_random": 42
}
```

Resultado esperado:

- `guardado: true`.
- Debe retornar `id_horario`.
- El horario queda como `GENERADO`.
- La UI debe permitir abrir `/admin/horarios?id_horario=<ID>`.

## Revisar Network si tarda demasiado

En DevTools > Network:

- Confirmar que la solicitud sea `POST /api/ia/generar-horario`.
- Revisar el body enviado:
  - `fecha_inicio`
  - `fecha_fin`
  - `guardar_resultado`
  - `tamano_poblacion`
  - `generaciones`
- Confirmar que la semana seleccionada sea `2026-W30` para la demo ligera.
- Si la respuesta es `400`, leer `message` y `error_code`.
- Si la respuesta es `500`, revisar logs del servidor.
- Si la solicitud supera el timeout del frontend, la UI mostrara un mensaje
  claro y liberara el boton.

Para una demo mas pesada se puede usar `scripts/seed_demo_ia.py`, pero esa
semilla crea muchos mas requerimientos y puede tardar mas.
