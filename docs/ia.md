# IA de generación de horarios

El flujo vigente usa datos reales de base de datos. No existe tratamiento
especial por credenciales, correo, nombre de usuario ni prefijos de registros.

## Endpoint principal

```text
POST /api/ia/generar-horario
```

Body mínimo:

```json
{
  "fecha_inicio": "2026-07-01",
  "fecha_fin": "2026-07-07",
  "id_area": 1,
  "guardar_resultado": false
}
```

Datos usados:

- Empleados activos del área.
- Turnos activos.
- Requerimientos activos del rango, área, cargo y turno.
- Disponibilidades administrativas.
- Permisos aprobados.
- Preferencias de turno activas.

## Validaciones

La API responde con error controlado si faltan datos mínimos:

- `NO_ACTIVE_EMPLOYEES`
- `NO_ACTIVE_SHIFTS`
- `NO_ACTIVE_REQUIREMENTS_FOR_AREA`
- `AREA_NOT_FOUND`
- `AREA_INACTIVE`

Si `guardar_resultado=true` y ya existe un horario activo para la misma área y
semana, responde `SCHEDULE_ALREADY_EXISTS_FOR_AREA_WEEK`.

## Estado

```text
GET /api/ia/estado?fecha_inicio=YYYY-MM-DD&fecha_fin=YYYY-MM-DD&id_area=1
```

Devuelve totales reales de empleados, turnos, requerimientos y empleados
compatibles, además de recomendaciones para completar datos faltantes.
