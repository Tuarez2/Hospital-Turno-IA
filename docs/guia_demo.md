# Flujo oficial de demo académica

Este flujo está pensado para exposición local/académica. Los datos cargados por
`scripts/seed_initial_data.py` son ficticios y no representan información real
de pacientes, empleados ni instituciones.

## 1. Preparar entorno

Windows PowerShell:

```bash
Remove-Item -Recurse -Force .venv -ErrorAction SilentlyContinue
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
pytest -p no:cacheprovider
```

Alternativa si `py -3.12` no está disponible:

```bash
python -m venv .venv
```

Linux/Mac:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest -p no:cacheprovider
```

## 2. Configurar `.env`

Crear `.env` en la raíz:

```env
SECRET_KEY=CAMBIAR_POR_UNA_CLAVE_SEGURA
MYSQL_HOST=localhost
MYSQL_USER=tu_usuario_mysql
MYSQL_PASSWORD=CAMBIAR_POR_UNA_CONTRASENA_SEGURA
MYSQL_DB=optishift_ai
MYSQL_ALLOW_EMPTY_PASSWORD=false
FLASK_DEBUG=false
OPTISHIFT_ADMIN_PASSWORD=CAMBIAR_POR_UNA_CONTRASENA_SEGURA
OPTISHIFT_SEED_EMPLOYEE_PASSWORD=CAMBIAR_POR_UNA_CONTRASENA_SEGURA
```

Usar `MYSQL_ALLOW_EMPTY_PASSWORD=true` solo en entorno local si el usuario MySQL
fue creado explícitamente sin contraseña.

## 3. Preparar base de datos

```bash
flask db --directory database/migrations upgrade
python scripts/create_admin.py
```

La cuenta administradora inicial debe configurarse localmente mediante
`OPTISHIFT_ADMIN_PASSWORD` o mediante ingreso interactivo en terminal. El
repositorio no incluye credenciales reales ni predeterminadas.

Si existen datos antiguos de prueba, limpiar y volver a cargar:

```bash
python scripts/clean_demo_data.py
python scripts/seed_initial_data.py --fecha-inicio 2026-07-07
python scripts/check_seed_coverage.py --fecha-inicio 2026-07-07
```

Por defecto, el seed académico carga plantillas globales de requerimientos.
La fecha base se usa para disponibilidades, permisos y para diagnosticar la
semana que se mostrará en la demo. Para usar otra semana:

```bash
python scripts/seed_initial_data.py --fecha-inicio 2026-07-13
python scripts/check_seed_coverage.py --fecha-inicio 2026-07-13
```

También puede definirse con:

```bash
set OPTISHIFT_SEED_FECHA_INICIO=2026-07-13
python scripts/seed_initial_data.py
```

El escenario académico crea 100 empleados ficticios con correos
`@optishift.local`, jornada contratada de 48h semanales y rol Empleado. Los
requerimientos se cargan como plantillas globales distribuidas por área, turno
y cargo. La IA las expande para cualquier semana seleccionada sin crear
registros fechados duplicados. Los datos son
ficticios y sólo deben usarse en entorno académico/local. Antes de ejecutar el
seed deben estar definidas `OPTISHIFT_ADMIN_PASSWORD` y
`OPTISHIFT_SEED_EMPLOYEE_PASSWORD`.

Antes de generar horarios con IA, revisar cobertura:

```bash
python scripts/check_seed_coverage.py --fecha-inicio 2026-07-07
```

El diagnóstico esperado para el seed balanceado es:

```text
APTO PARA GENERACIÓN
```

## 4. Ejecutar servidor

```bash
python app.py
```

`python app.py` inicia con debug desactivado por defecto. Solo debe activarse
de forma explícita en desarrollo local mediante `FLASK_DEBUG=true`.

Abrir:

```text
http://127.0.0.1:5000
```

## 5. Recorrido recomendado

1. Iniciar sesión como administrador.
2. Mostrar dashboard administrativo y KPIs.
3. Mostrar empleados, cargos, áreas y turnos.
4. Mostrar requerimientos globales y crear una plantilla sin fecha.
5. Aprobar o crear una solicitud de permiso.
6. Ir a Generar horarios.
7. Seleccionar área y una semana futura.
   Ejemplo: `2026-07-07` a `2026-07-13`.
8. Generar horario con IA desde `/api/ia/generar-horario`.
9. Revisar métricas, cobertura y conflictos.
10. Guardar borrador y revisarlo en Horarios.
11. Aprobar/publicar horario desde el módulo de horarios.
12. Entrar como empleado y verificar el horario publicado.

Si la IA no encuentra datos para el área y rango seleccionados, el sistema debe
mostrar:

```text
No existen requerimientos globales activos para el área seleccionada.
```

## 6. IA principal

El flujo principal del MVP es:

```text
services/ia/horario_ia_service.py
POST /api/ia/generar-horario
```

La generación de horarios está centralizada en `services/ia/` y no hay endpoint histórico alternativo. Debe presentarse
como el flujo principal de la exposición.
