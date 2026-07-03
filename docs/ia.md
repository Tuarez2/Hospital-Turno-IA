# IA de generacion de horarios

## Que hace

El modulo IA propone horarios hospitalarios 24/7 para un rango de fechas usando
una aproximacion evolutiva simple en Python puro. No usa TensorFlow, PyTorch,
scikit-learn ni dependencias pesadas.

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

Genera una propuesta. Si `guardar_resultado` es `false`, no persiste nada. Si
`guardar_resultado` es `true`, guarda una cabecera `Horario` y sus
`HorarioDetalle` propuestos usando los modelos existentes.

Los permisos con estado `APROBADO` son restriccion dura: la IA no debe asignar
al empleado dentro del rango aprobado del permiso. Los permisos `PENDIENTE` y
`RECHAZADO` no bloquean la generacion. Si todos los empleados elegibles para un
requerimiento tienen permiso aprobado, la propuesta reporta un conflicto
`PERMISO_APROBADO_CONFLICT` de severidad `CRITICA`.

Request:

```json
{
  "fecha_inicio": "2026-07-01",
  "fecha_fin": "2026-07-07",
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

Response:

```json
{
  "success": true,
  "message": "Horario generado correctamente",
  "data": {
    "periodo": {
      "fecha_inicio": "2026-07-01",
      "fecha_fin": "2026-07-07"
    },
    "metricas": {
      "fitness": 0,
      "cobertura_porcentaje": 100,
      "conflictos_total": 0,
      "horas_promedio": 40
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

Indica si el modulo tiene datos minimos para generar una propuesta.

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
      "requerimientos_activos": 0
    },
    "recomendaciones": [
      "Cargar requerimientos activos por fecha, turno y cargo."
    ]
  }
}
```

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
- Cubrir la mayor cantidad posible de cupos requeridos.

## Restricciones suaves

- Evitar turnos marcados como `EVITAR` en preferencias.
- Balancear carga horaria entre empleados activos.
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
