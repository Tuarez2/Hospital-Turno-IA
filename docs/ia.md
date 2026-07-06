# IA de generacion de horarios

## Que hace

El modulo IA propone horarios hospitalarios 24/7 por area y semana usando una
aproximacion evolutiva simple en Python puro. Planifica desde la necesidad
operativa: requerimientos, cargos, areas, permisos aprobados, reglas laborales
y equidad. No usa TensorFlow, PyTorch, scikit-learn ni dependencias pesadas.

La demo oficial usa datos preparados en `2026-W30`, pero esa semana no es una
regla del sistema. Usuarios demo reciben esa semana como sugerencia y trabajan
contra el dataset demo; usuarios normales trabajan con datos reales y pueden
elegir cualquier semana con requerimientos activos.

El flujo principal esta en:

- `services/ia/horario_ia_service.py`: servicio de aplicacion y algoritmo.
- `services/ia/fitness.py`: funcion objetivo y pesos.
- `services/ia/constraints.py`: restricciones testeables.
- `controllers/ia_controller.py`: controlador HTTP.
- `routes/ia_routes.py`: rutas `/api/ia`.

## Que no hace todavia

- No aprende automaticamente de historiales reales.
- No optimiza con modelos predictivos.
- No modela reemplazos entre cargos equivalentes.
- No garantiza una solucion perfecta si los datos disponibles no alcanzan para
  cubrir todos los requerimientos.

## Endpoints

### `POST /api/ia/generar-horario`

Genera una propuesta para un area hospitalaria. Si `guardar_resultado` es
`false`, no persiste nada. Si `guardar_resultado` es `true`, guarda una
cabecera `Horario` en estado `GENERADO` y sus `HorarioDetalle` propuestos
usando los modelos existentes.

`id_area` es obligatorio. El area debe existir y estar activa. La generacion
usa solo requerimientos activos del area seleccionada dentro del rango y solo
empleados compatibles con esa area y cargo.

Los permisos con estado `APROBADO` son restriccion dura: la IA no debe asignar
al empleado dentro del rango aprobado del permiso. Los permisos `PENDIENTE` y
`RECHAZADO` no bloquean la generacion. Si todos los empleados elegibles para un
requerimiento tienen permiso aprobado, la propuesta reporta un conflicto
`PERMISO_APROBADO_CONFLICT` de severidad `CRITICA`.

Las disponibilidades no se interpretan como autogestion diaria del empleado.
La ausencia de registros no bloquea al empleado; `disponible=false` representa
una excepcion administrativa dura y `disponible=true` solo confirma que no hay
bloqueo puntual. Las preferencias de turno son blandas: penalizan, pero no
invalidan una asignacion necesaria para cubrir el hospital.

Request:

```json
{
  "fecha_inicio": "2026-07-20",
  "fecha_fin": "2026-07-26",
  "id_area": 1,
  "guardar_resultado": false
}
```

Parametros opcionales:

- `nombre`: nombre del horario si se guarda.
- `tamano_poblacion`: entero positivo, por defecto `30`.
- `generaciones`: entero positivo, por defecto `50`.
- `probabilidad_mutacion`: numero entre `0` y `1`, por defecto `0.1`.
- `elite_size`: entero positivo, por defecto `2`.
- `semilla_random`: valor opcional para escenarios reproducibles.

Si ya existe un horario activo `GENERADO`, `APROBADO` o `PUBLICADO` para la
misma area y semana, el preview puede mostrarse con advertencia, pero el
guardado se bloquea con `SCHEDULE_ALREADY_EXISTS_FOR_AREA_WEEK`. Los horarios
`CANCELADO`, `ELIMINADO` o inactivos no bloquean una nueva generacion.

Response:

```json
{
  "success": true,
  "message": "Horario generado correctamente",
  "data": {
    "periodo": {
      "fecha_inicio": "2026-07-20",
      "fecha_fin": "2026-07-26"
    },
    "id_area": 1,
    "area_nombre": "Emergencia",
    "semana": "2026-W30",
    "modo_demo": false,
    "metricas": {
      "fitness": 0,
      "cobertura_porcentaje": 100,
      "conflictos_total": 0,
      "horas_promedio": 40,
      "restricciones_duras_cumplidas": true,
      "restricciones_blandas_score": 100,
      "balance_carga": 0,
      "desviacion_horas": 0,
      "distribucion_noches": {},
      "empleados_sobrecargados": [],
      "permisos_respetados": true,
      "preferencias_respetadas": 0
    },
    "asignaciones": [
      {
        "id_empleado": 1,
        "empleado": "Ana Torres",
        "id_turno": 1,
        "turno": "Manana",
        "fecha": "2026-07-01",
        "hora_inicio": "07:00",
        "hora_fin": "15:00",
        "estado": "propuesto"
      }
    ],
    "conflictos": [],
    "guardado": false
  }
}
```

### `GET /api/ia/estado`

Indica si el modulo tiene datos minimos para generar una propuesta. Acepta
`fecha_inicio`, `fecha_fin` e `id_area` para devolver conteos filtrados por
area y semana, junto con el horario existente si ya hay uno activo.

```json
{
  "success": true,
  "message": "Estado del modulo IA obtenido correctamente",
  "data": {
    "ia_activa": true,
    "empleados_suficientes": true,
    "turnos_cargados": true,
    "requerimientos_cargados": false,
    "totales": {
      "empleados_activos": 12,
      "turnos_activos": 3,
      "requerimientos_activos": 0,
      "empleados_compatibles": 0
    },
    "modo_demo": false,
    "semana_sugerida_demo": null,
    "id_area": 1,
    "area_nombre": "Emergencia",
    "requerimientos": [],
    "turnos": [],
    "empleados_compatibles": [],
    "horario_existente": null,
    "horario_existente_activo": false,
    "id_horario_existente": null,
    "recomendaciones": [
      "Cargar requerimientos activos por fecha, turno y cargo."
    ]
  }
}
```

Si no hay requerimientos activos para el area y semana seleccionadas,
`POST /api/ia/generar-horario` responde con
`NO_ACTIVE_REQUIREMENTS_FOR_AREA` y el mensaje:

```text
No hay requerimientos activos para esta área y semana.
```

## Cancelacion y resolucion de conflictos

Los horarios guardados se cancelan por baja logica con:

```text
PATCH /api/horarios/<id_horario>/cancelar
```

La cancelacion cambia el estado a `CANCELADO`, marca el horario como inactivo y
permite generar nuevamente para la misma area y semana.

Para requerimientos sin cubrir, el MVP permite revisar candidatos:

```text
GET /api/horarios/<id_horario>/conflictos/candidatos
```

y asignar manualmente un empleado elegible:

```text
POST /api/horarios/<id_horario>/resolver-conflicto
```

La asignacion manual valida restricciones duras: empleado activo, cargo y area
compatibles, permiso aprobado, disponibilidad administrativa negativa,
solapamiento, descanso minimo y horas maximas. Devuelve el horario y cobertura
actualizados para que la UI recargue el panel.

## Funcion fitness

El fitness se interpreta como penalizacion: menor es mejor. La formula suma
componentes ponderados:

```text
fitness =
    conflictos_duros * 1000
  + cobertura_incumplida * 800
  + exceso_horas * 500
  + descanso_incumplido * 400
  + preferencias_incumplidas * 50
  + desequilibrio_carga * 20
  + desviacion_horas_contratadas * 8
  + noches_excesivas * 30
  + fines_semana_excesivos * 25
```

Los pesos altos protegen seguridad y cobertura. Las preferencias tienen menor
peso porque ayudan a aceptacion del horario, pero no deben dominar requisitos
operativos.

## Restricciones duras

- No asignar empleados inactivos.
- No asignar turnos inactivos.
- Respetar cargo y area del requerimiento.
- No asignar dos turnos al mismo empleado en la misma fecha.
- Respetar disponibilidades explicitas marcadas como no disponibles.
- Respetar permisos aprobados como fechas no disponibles.
- No superar horas maximas semanales cuando sea posible.
- Respetar descanso minimo entre turnos cuando sea posible.
- Reportar como criticos los requerimientos que no logren cobertura minima.

## Restricciones suaves

- Evitar turnos marcados como `EVITAR` en preferencias.
- Contabilizar turnos `PREFERIDO` respetados.
- Balancear carga horaria entre empleados del mismo cargo y area.
- Penalizar desviacion frente a horas contratadas cuando hay necesidad.
- Penalizar exceso de noches y fines de semana.
- Minimizar conflictos.

Las restricciones suaves no bloquean la propuesta; aparecen como penalizacion
y, si aplica, como conflicto de gravedad baja.

## Pruebas

Comandos recomendados:

```bash
python -m unittest tests.test_ia_horarios
python -m unittest tests.test_ia_scheduler
python -m unittest tests.test_algoritmo
```
