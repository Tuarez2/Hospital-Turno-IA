# Datos demo IA

Este documento describe la semilla reproducible para probar el flujo oficial de
IA hospitalaria de OptiShift AI:

```text
POST /api/ia/generar-horario
```

El script vive en:

```text
scripts/seed_demo_ia.py
```

## Que crea

La semilla usa registros identificables con prefijo `IA Demo` o correos
`ia.demo.*@optishift.local`. No elimina datos reales ni datos de otras semillas.

- 1 usuario administrador demo.
- 1 usuario planificador demo.
- Roles basicos: `Administrador`, `Planificador` y `Empleado`.
- 3 areas hospitalarias demo: Emergencia, UCI y Hospitalizacion.
- 6 cargos demo: Enfermeria, Medico General, Auxiliar Enfermeria, Tecnico
  Imagen, Terapia Respiratoria y Administrativo.
- 3 turnos activos demo: Manana, Tarde y Noche.
- 1 turno inactivo demo para confirmar que la IA no lo usa.
- 44 empleados demo, con 42 activos y 2 inactivos.
- Requerimientos para 7 dias, del 2026-07-06 al 2026-07-12.
- 5 permisos aprobados.
- 5 disponibilidades administrativas negativas.
- 10 preferencias `PREFERIDO`.
- 10 preferencias `EVITAR`.

La distribucion prioriza enfermeria, luego medicos y auxiliares, con menor
cantidad de tecnicos, terapia respiratoria y administrativos.

## Escenarios que permite probar

- Generacion normal de horario en un rango corto.
- Bloqueo por permisos aprobados.
- Bloqueo por disponibilidad administrativa negativa.
- Preferencias blandas `PREFERIDO` y `EVITAR`.
- Empleados con horas maximas semanales bajas.
- Requerimientos sin cobertura suficiente.
- Empleados inactivos que no deben ser asignados.
- Turno inactivo que no debe ser cargado por la IA.
- Compatibilidad por cargo y area.
- Cobertura por turnos de manana, tarde y noche.
- Diferencia entre `guardar_resultado=false` y `guardar_resultado=true`.

## Como ejecutar

Desde la raiz del proyecto, con la base configurada en `.env`:

```bash
python scripts/seed_demo_ia.py
```

El script usa la configuracion actual de Flask/SQLAlchemy. Antes de ejecutarlo,
la base debe tener las migraciones aplicadas:

```bash
flask db upgrade
```

Credenciales creadas o actualizadas:

```text
Admin: ia.demo.admin@optishift.local / DemoIA12345!
Planificador: ia.demo.planificador@optishift.local / DemoIA12345!
```

## Endpoint sugerido

Para preview sin persistir:

```http
POST /api/ia/generar-horario
Content-Type: application/json
```

```json
{
  "fecha_inicio": "2026-07-06",
  "fecha_fin": "2026-07-12",
  "guardar_resultado": false,
  "tamano_poblacion": 30,
  "generaciones": 50,
  "probabilidad_mutacion": 0.1,
  "elite_size": 2,
  "semilla_random": 42
}
```

Para guardar una propuesta real como `GENERADO`:

```json
{
  "fecha_inicio": "2026-07-06",
  "fecha_fin": "2026-07-12",
  "guardar_resultado": true,
  "nombre": "IA Demo semana hospitalaria",
  "tamano_poblacion": 30,
  "generaciones": 50,
  "probabilidad_mutacion": 0.1,
  "elite_size": 2,
  "semilla_random": 42
}
```

Un rango corto como `2026-07-06` a `2026-07-08` sirve para una generacion mas
normal. El rango completo incluye casos dificiles para observar conflictos de
cobertura.

## Idempotencia

El script puede ejecutarse varias veces. En cada ejecucion:

- reutiliza roles por `nombre`;
- reutiliza usuarios por `nombre_usuario`;
- reutiliza areas, cargos y turnos por `nombre`;
- reutiliza empleados por `cedula`;
- reutiliza requerimientos activos por fecha, turno, cargo y area;
- reutiliza disponibilidades por empleado, fecha y turno;
- reutiliza preferencias activas por empleado y turno;
- reutiliza permisos por empleado, tipo y rango de fechas.

Si un dato demo ya existe, se actualiza a los valores esperados del escenario.
No se borran datos reales.

## Limpieza manual

No hay limpieza automatica para evitar borrados accidentales. Si se necesita
limpiar, hacerlo manualmente filtrando por:

- usuarios `ia_demo_*` o correos `ia.demo.*@optishift.local`;
- cedulas `8800000001` a `8800000044`;
- nombres que comienzan por `IA Demo`;
- fechas entre `2026-07-06` y `2026-07-12`.

Antes de borrar en una base compartida, hacer respaldo o usar una base local de
demostracion.
