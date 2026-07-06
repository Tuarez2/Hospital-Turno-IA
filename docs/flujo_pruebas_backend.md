# Flujo de pruebas del backend

Esta guía valida el recorrido desde los catálogos base hasta la persistencia
del horario generado. No requiere ni modifica componentes del frontend.

## 1. Preparar la base de datos

Configure `.env`, active el entorno virtual y aplique primero las migraciones:

```bash
flask db --directory database/migrations upgrade
```

Luego cargue los scripts en este orden:

```bash
mysql -u <usuario> -p <base_datos> < database/seed.sql
mysql -u <usuario> -p <base_datos> < database/demo_data.sql
```

`seed.sql` crea o reactiva los roles, cargos, áreas y turnos base. `demo_data.sql`
depende de esos catálogos y agrega usuarios, empleados, disponibilidades,
requerimientos y preferencias. Ambos son idempotentes y pueden ejecutarse de
nuevo sin duplicar los registros demo.

El escenario usa el periodo `2026-07-01` a `2026-07-03` e incluye:

- Roles Administrador, Planificador y Empleado.
- Cargos Enfermero, Auxiliar y Médico.
- Turnos Mañana, Tarde y Noche; Noche cruza medianoche.
- Dos enfermeros, dos auxiliares y un médico, todos activos y con usuario.
- Una indisponibilidad explícita y una disponibilidad confirmada.
- 27 requerimientos: una persona por cada fecha, turno y cargo.
- Una preferencia `PREFERIDO` de peso 3 y una `EVITAR` de peso 2.

Las credenciales de demostración son `admin@optishift.edu.ec` / `Demo1234!`. Deben usarse
solo en un entorno local de demostración.

## 2. Probar primero la autenticación

El primer endpoint recomendado es `POST /api/auth/login`, porque las rutas de
planificación requieren una sesión activa:

```bash
curl -i -c cookies.txt \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@optishift.edu.ec","password":"Demo1234!"}' \
  http://127.0.0.1:5000/api/auth/login
```

Una respuesta correcta usa HTTP `200`, contiene `"success": true` y guarda la
cookie de sesión en `cookies.txt`. Como comprobación adicional puede ejecutar:

```bash
curl -b cookies.txt http://127.0.0.1:5000/api/auth/me
```

## 3. Generar y guardar la propuesta de horario

Con la misma cookie, ejecute el flujo oficial `POST /api/ia/generar-horario`
con `guardar_resultado: true`:

```bash
curl -i -b cookies.txt \
  -H "Content-Type: application/json" \
  -d '{
    "nombre": "Demostración backend 1 al 3 de julio de 2026",
    "fecha_inicio": "2026-07-01",
    "fecha_fin": "2026-07-03",
    "guardar_resultado": true,
    "tamano_poblacion": 30,
    "generaciones": 50,
    "probabilidad_mutacion": 0.1,
    "elite_size": 2
  }' \
  http://127.0.0.1:5000/api/ia/generar-horario
```

El resultado esperado usa HTTP `200`, `success: true` y entrega
`data.id_horario`. La cabecera queda con estado `GENERADO`, un `fitness_score`
no nulo y `penalizaciones`. `data.asignaciones` contiene las asignaciones que
el algoritmo pudo cubrir sin violar restricciones duras.

También pueden consultarse los datos persistidos:

```bash
curl -b cookies.txt http://127.0.0.1:5000/api/horarios/<id_horario>
curl -b cookies.txt http://127.0.0.1:5000/api/horarios/<id_horario>/detalles
```

Para publicar la propuesta y hacerla visible al portal empleado, cambie el
estado a `APROBADO`:

```bash
curl -i -b cookies.txt \
  -X PUT \
  -H "Content-Type: application/json" \
  -d '{"estado":"APROBADO"}' \
  http://127.0.0.1:5000/api/horarios/<id_horario>
```

## 4. Interpretar fitness y penalizaciones

`fitness_score` se encuentra entre 0 y 100; un valor mayor representa una
mejor solución. Parte de 100, resta penalizaciones y suma el bono de
preferencias respetadas, siempre limitado al rango 0..100.

`penalizaciones` se almacena como texto JSON con estas secciones:

- `total_penalizaciones`: suma de los castigos aplicados.
- `bono_preferencias`: beneficio por asignaciones en turnos preferidos.
- `componentes`: valores por cupos no cubiertos, asignaciones inválidas,
  sobrecobertura, preferencias a evitar, desbalance y noches excesivas.
- `metricas`: cantidades legibles de cobertura, asignaciones y preferencias.

Los cupos sin cubrir reducen el score, pero no hacen fallar la petición. Una
asignación dura inválida —empleado inactivo, cargo incompatible,
indisponibilidad o duplicidad en fecha y turno— no debe guardarse.

## 5. Ejecutar las pruebas

Desde la raíz del proyecto, con el entorno virtual activo:

```bash
python -m pytest
python tests/test_flujo_completo.py
flask routes
```

En Windows, si `python` o `flask` no están en `PATH`, use directamente el
entorno virtual:

```powershell
.\venv\Scripts\python.exe -m pytest
.\venv\Scripts\python.exe tests\test_flujo_completo.py
.\venv\Scripts\flask.exe routes
```

La prueba `tests/test_flujo_completo.py` usa SQLite en memoria: no lee ni
modifica la base indicada en `.env`. Crea los datos completos, autentica una
sesión de prueba, invoca el endpoint real y verifica cabecera, detalles,
fitness, JSON de penalizaciones, empleados activos, cargos compatibles,
indisponibilidad y ausencia de duplicados.

## 6. Criterio de aceptación

El backend está listo para demostración cuando la prueba completa pasa, la
respuesta HTTP retorna un identificador y las consultas posteriores muestran
la cabecera y al menos un detalle. Para este escenario, los 27 cupos son
cubribles; si se modifican los datos, la cobertura real debe revisarse en
`penalizaciones.metricas`.
