# Datos demo IA

Este documento describe el dataset oficial y reproducible para probar el flujo
de IA hospitalaria de OptiShift AI:

```text
POST /api/ia/generar-horario
```

El unico script oficial para preparar, limpiar y revisar datos demo IA es:

```text
scripts/demo_ia.py
```

## Comandos principales

Limpiar completamente la base local y dejar solo demo oficial:

```bash
venv\Scripts\python.exe scripts\demo_ia.py reset-local-total --confirm LIMPIAR_BD_LOCAL
venv\Scripts\python.exe scripts\demo_ia.py seed
venv\Scripts\python.exe scripts\demo_ia.py status
```

Preparar solo demo sin borrar toda la base:

```bash
venv\Scripts\python.exe scripts\demo_ia.py reset-demo
venv\Scripts\python.exe scripts\demo_ia.py seed
```

Revisar conteos actuales:

```bash
python scripts/demo_ia.py status
```

Comandos disponibles:

```text
python scripts/demo_ia.py status
python scripts/demo_ia.py reset-demo
python scripts/demo_ia.py seed
python scripts/demo_ia.py reset-seed
python scripts/demo_ia.py reset-local-total --confirm LIMPIAR_BD_LOCAL
```

`reset-local-total` es destructivo y solo se ejecuta con confirmacion exacta y
con validaciones de entorno local/desarrollo. No toca migraciones ni archivos.

## Que crea

La semilla usa registros identificables con prefijo `IA Demo`, usuarios
`admin_demo`/`ia_demo_*`, correos demo `*@optishift.local` y cedulas `880000*`.
Ese prefijo permite aislar datos demo sin agregar columnas nuevas al modelo.
En la UI demo pueden mostrarse como areas demo de Emergencia, UCI y
Hospitalizacion; en base de datos quedan como `IA Demo Emergencia`,
`IA Demo UCI` e `IA Demo Hospitalizacion`.

- 1 usuario administrador demo.
- 1 usuario planificador demo.
- Roles basicos: `Administrador`, `Planificador` y `Empleado`.
- 3 areas hospitalarias demo: Emergencia, UCI y Hospitalizacion.
- 5 cargos demo: Enfermeria, Medico, Auxiliar, Tecnico y Terapia Respiratoria.
- 3 turnos activos demo: Manana, Tarde y Noche.
- 24 empleados demo activos.
- 63 requerimientos activos en la semana oficial: 21 para Emergencia, 21 para
  UCI y 21 para Hospitalizacion, repartidos en Manana, Tarde y Noche.
- 2 permisos aprobados.
- 2 disponibilidades administrativas negativas.
- 5 preferencias `PREFERIDO`.
- 5 preferencias `EVITAR`.

Semana oficial:

```text
2026-W30
2026-07-20 a 2026-07-26
```

Credenciales demo:

```text
Admin: admin.demo@optishift.local / DemoIA12345!
Planificador: ia.demo.planificador@optishift.local / DemoIA12345!
Empleado portal: ia.demo.emp.01@optishift.local / DemoIA12345!
```

Con el administrador o planificador demo, `/api/auth/me` y `/api/ia/estado`
devuelven `modo_demo: true` y `semana_sugerida_demo`. La UI puede sugerir
`2026-W30`, pero el backend sigue aceptando cualquier rango enviado; si no hay
requerimientos activos para el area y semana, responde
`NO_ACTIVE_REQUIREMENTS_FOR_AREA`.

La cuenta `ia.demo.emp.01@optishift.local` esta asociada a un empleado demo
activo con cargo y area del dataset oficial. Es la credencial recomendada para
mostrar el Portal Empleado: Mi horario, Mi perfil y Mis permisos.

## Decisiones de limpieza

`reset-demo` elimina datos transaccionales demo cuando es seguro:

- detalles de horarios demo;
- horarios demo;
- disponibilidades demo;
- preferencias demo;
- permisos demo;
- requerimientos demo.

Para usuarios, empleados, cargos, areas y turnos demo se usa desactivacion en
vez de borrado. Esta decision evita romper claves foraneas historicas y permite
que `seed` reactive los mismos registros sin duplicar usuarios, empleados ni
catalogos.

## Escenarios que permite probar

- Generacion normal de horario por area en la semana `2026-W30`.
- Cobertura alta esperada para una demo normal.
- Bloqueo de duplicado para la misma area y semana.
- Generacion permitida en otra area durante la misma semana.
- Cancelacion logica de un horario para volver a generar en la misma
  area/semana.
- Resolucion manual de requerimientos sin cubrir con candidatos elegibles.
- Bloqueo por permisos aprobados.
- Bloqueo por disponibilidad administrativa negativa.
- Preferencias blandas `PREFERIDO` y `EVITAR`.
- Compatibilidad por cargo y area.
- Cobertura por turnos de manana, tarde y noche.
- Diferencia entre `guardar_resultado=false` y `guardar_resultado=true`.

## Endpoint sugerido

Para preview sin persistir:

```http
POST /api/ia/generar-horario
Content-Type: application/json
```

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

Para guardar una propuesta real como `GENERADO`:

```json
{
  "fecha_inicio": "2026-07-20",
  "fecha_fin": "2026-07-26",
  "id_area": 1,
  "guardar_resultado": true,
  "tamano_poblacion": 12,
  "generaciones": 15,
  "probabilidad_mutacion": 0.1,
  "elite_size": 2,
  "semilla_random": 42
}
```

Resultado esperado:

- preview retorna `guardado: false` y no crea `id_horario`;
- guardado retorna `guardado: true` e `id_horario`;
- el horario queda como `GENERADO` y asociado al area seleccionada;
- un segundo guardado de la misma area/semana se bloquea con
  `SCHEDULE_ALREADY_EXISTS_FOR_AREA_WEEK`;
- un horario `CANCELADO` no bloquea nueva generacion;
- la propuesta se puede abrir en `/admin/horarios?id_horario=<ID>`.

## Idempotencia

El script oficial puede ejecutarse varias veces. En cada ejecucion:

- reutiliza roles por `nombre`;
- reutiliza usuarios por `nombre_usuario` o `correo`;
- reutiliza areas, cargos y turnos por `nombre`;
- reutiliza empleados por `cedula`;
- reutiliza requerimientos por fecha, turno, cargo y area;
- reutiliza disponibilidades por empleado, fecha y turno;
- reutiliza preferencias por empleado y turno;
- reutiliza permisos por empleado, tipo y rango de fechas.

Si un dato demo existe desactivado por `reset-demo`, `seed` lo reactiva y lo
actualiza a los valores esperados.
