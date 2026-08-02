# OptiShift AI

Sistema web inteligente para la gestión y optimización de turnos hospitalarios
24/7 mediante reglas de negocio y algoritmo genético.

OptiShift AI es un MVP académico desarrollado con Flask, SQLAlchemy,
Flask-Migrate, Flask-Login y MySQL. Permite administrar personal hospitalario,
requerimientos de cobertura, permisos y horarios, con apoyo de una propuesta
automática de planificación basada en restricciones.

---

## Descripción del proyecto

OptiShift AI permite gestionar empleados, cargos, áreas hospitalarias, turnos,
requerimientos, permisos y horarios. El sistema considera cobertura mínima por
plantilla global de área, cargo y turno, además de restricciones laborales como permisos
aprobados, disponibilidad administrativa, compatibilidad de cargo/área,
descanso mínimo, horas máximas semanales y preferencias de turno.

El módulo principal de IA genera propuestas de horario mediante un algoritmo
genético desde `services/ia/horario_ia_service.py` y el endpoint
`POST /api/ia/generar-horario`. Reporta conflictos cuando no es posible cubrir
todos los requerimientos.

---

## Problema que resuelve

En hospitales con operación continua 24/7, la asignación manual de turnos puede
generar:

- Sobrecarga de trabajo en ciertos empleados.
- Errores al asignar personal sin cargo o área compatible.
- Incumplimiento de descansos y horas máximas.
- Conflictos con permisos o restricciones de disponibilidad.
- Cobertura insuficiente en áreas críticas.
- Distribución desigual de horas y turnos nocturnos.

OptiShift AI apoya la planificación con reglas claras, validaciones y una
propuesta automática que ayuda a detectar conflictos antes de publicar horarios.

---

## Objetivo general

Desarrollar un sistema web que permita gestionar y optimizar la asignación de
turnos hospitalarios mediante criterios de cobertura, restricciones laborales y
apoyo de IA/algoritmo genético.

---

## Objetivos específicos

- Gestionar empleados, cargos, áreas y turnos.
- Registrar requerimientos de cobertura globales por área, cargo y turno.
- Considerar permisos, disponibilidad, preferencias y restricciones laborales.
- Generar horarios hospitalarios de forma automática.
- Detectar conflictos o requerimientos no cubiertos.
- Visualizar indicadores de cobertura y turnos desde el dashboard.
- Publicar horarios aprobados para consulta de empleados.

---

## Funcionalidades principales

- Autenticación por correo electrónico y contraseña.
- Autenticación con roles base del sistema.
- Gestión de acceso principalmente desde la ficha del empleado.
- Roles base como catálogo protegido.
- CRUD de empleados.
- CRUD de cargos y áreas.
- Gestión de turnos.
- Gestión de permisos.
- Gestión de disponibilidades y preferencias.
- Gestión de requerimientos como plantillas globales de cobertura.
- Generación automática de horarios.
- Registro de ejecuciones IA e historial técnico de generaciones.
- Detección de conflictos y cupos no cubiertos.
- Dashboard administrativo con indicadores reales.
- Listado y detalle de horarios.
- Portal de empleado con perfil, horario publicado y solicitudes de permiso.

---

## Módulos del sistema

- **Autenticación:** login por correo electrónico, sesión con Flask-Login y
  validación de usuario activo. El registro público está deshabilitado para
  evitar cuentas sin ficha laboral.
- **Administración:** panel para gestionar catálogos, empleados, permisos,
  usuarios, requerimientos y horarios.
- **Empleados:** registro de datos laborales, cargo, área, horas contratadas,
  horas máximas semanales y gestión del usuario asociado. La gestión de acceso
  se realiza principalmente desde la ficha del empleado.
- **Turnos:** administración de bloques horarios, incluidos turnos que cruzan
  medianoche.
- **Requerimientos:** definición de plantillas globales de cobertura por turno,
  cargo y área. La IA aplica estas plantillas al rango de fechas seleccionado
  al generar horarios. Los requerimientos con fecha se conservan como
  compatibilidad.
- **Permisos:** registro, aprobación y rechazo de solicitudes.
- **Horarios:** creación, consulta, cancelación y publicación de propuestas.
- **Generar horarios / algoritmo genético principal:** optimización de asignaciones mediante
  reglas, restricciones duras/blandas y registro de ejecuciones en historial
  IA. El flujo oficial del MVP usa `POST /api/ia/generar-horario`.
- **Dashboard:** resumen de empleados activos, turnos del día, cobertura y
  conflictos calculados desde datos reales.

---

## Tecnologías utilizadas

Según `requirements.txt` y la estructura actual del proyecto:

- Python
- Flask
- Flask-SQLAlchemy
- SQLAlchemy
- Flask-Migrate
- Alembic
- Flask-Login
- MySQL
- PyMySQL
- python-dotenv
- Werkzeug
- Pytest
- HTML
- CSS / estilos actuales con Tailwind en templates
- JavaScript

---

## Estructura del proyecto

```text
OptiShift_AI/
├── app.py
├── config.py
├── requirements.txt
├── controllers/
├── database/
│   ├── connection.py
│   ├── schema.sql
│   ├── seed.sql
│   └── migrations/
├── docs/
├── middleware/
├── models/
├── routes/
├── scripts/
│   ├── clean_demo_data.py
│   ├── create_admin.py
│   └── seed_initial_data.py
├── services/
│   └── ia/
├── static/
│   ├── css/
│   ├── img/
│   └── js/
├── templates/
└── tests/
```

Carpetas principales:

- `models/`: modelos SQLAlchemy.
- `routes/`: blueprints y definición de endpoints.
- `controllers/`: capa de coordinación HTTP.
- `services/`: reglas de negocio.
- `services/ia/`: generación y evaluación de horarios.
- `templates/`: vistas Jinja del frontend.
- `static/`: JavaScript, estilos e imágenes.
- `database/`: conexión, migraciones, schema y seeds.
- `scripts/`: utilidades operativas.
- `tests/`: pruebas automatizadas.
- `docs/`: documentación técnica complementaria.

---

## Requisitos previos

- Python 3.12 recomendado
- MySQL
- pip
- Entorno virtual de Python

---

## Instalación

Crear o reparar entorno virtual en Windows PowerShell:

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

Crear entorno virtual en Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pytest -p no:cacheprovider
```

---

## Configuración del entorno

Crear un archivo `.env` en la raíz del proyecto. Las variables usadas por
`config.py` son:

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

`MYSQL_ALLOW_EMPTY_PASSWORD=true` sólo debe usarse en entorno local cuando el
usuario MySQL fue creado explícitamente sin contraseña. Si faltan variables
críticas, la aplicación falla con un mensaje claro como:

```text
Faltan variables de entorno requeridas: MYSQL_USER, MYSQL_DB
```

No se debe versionar `.env`.

---

## Base de datos

Crear la base de datos en MySQL:

```sql
CREATE DATABASE optishift_ai CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

Ejecutar migraciones:

```bash
flask db --directory database/migrations upgrade
```

Cargar datos iniciales mínimos:

```bash
mysql -u <usuario> -p <base_datos> < database/seed.sql
```

Crear o actualizar el administrador inicial:

```bash
python scripts/create_admin.py
```

La contraseña del administrador debe configurarse de forma segura mediante la
variable `OPTISHIFT_ADMIN_PASSWORD` o ingresarse en la terminal al ejecutar el
script. No se debe versionar ni reutilizar una contraseña temporal en entornos
distintos.

Cargar datos iniciales realistas para desarrollo académico:

```bash
python scripts/seed_initial_data.py --fecha-inicio 2026-07-07
python scripts/check_seed_coverage.py --fecha-inicio 2026-07-07
```

Por defecto, `scripts/seed_initial_data.py` carga requerimientos académicos
ficticios para la semana base `2026-07-07`. Puede usarse otra semana con:

```bash
python scripts/seed_initial_data.py --fecha-inicio 2026-07-13
```

También puede definirse con la variable de entorno
`OPTISHIFT_SEED_FECHA_INICIO`.

Si existe una base local con registros simulados antiguos, limpiarlos antes de
cargar los datos iniciales:

```bash
python scripts/create_admin.py
python scripts/clean_demo_data.py
python scripts/seed_initial_data.py --fecha-inicio 2026-07-07
python scripts/check_seed_coverage.py --fecha-inicio 2026-07-07
python app.py
```

`database/schema.sql` queda como referencia SQL del esquema vigente. Para la
aplicación Flask, el flujo recomendado para crear o actualizar la estructura es
`flask db --directory database/migrations upgrade`.

`database/seed.sql` crea, reactiva o normaliza catálogos mínimos:

- Roles: Administrador, Planificador, Empleado.
- Cargos base: Médico General, Médico Intensivista, Enfermero/a, Auxiliar de
  Enfermería, Técnico de Laboratorio, Camillero.
- Áreas base: Emergencia, UCI, Hospitalización, Pediatría, Cirugía,
  Laboratorio.
- Turnos base: Mañana, Tarde, Noche.

`scripts/seed_initial_data.py` crea datos ficticios y realistas para entorno
local/académico: 100 empleados con usuario asociado, plantillas globales de
requerimientos, pocas disponibilidades/preferencias y 2 permisos aprobados
intencionales para validar restricciones. Estos datos no son un modo demo y no
se cargan automáticamente; sólo se insertan al ejecutar el script. El script es
idempotente: usa correo, cédula, nombres de catálogo y la combinación área +
turno + cargo para actualizar sin duplicar. Antes de ejecutarlo deben estar
definidas `OPTISHIFT_ADMIN_PASSWORD` y `OPTISHIFT_SEED_EMPLOYEE_PASSWORD`.

`scripts/check_seed_coverage.py` revisa el escenario sin modificar datos y
clasifica la semana como `APTO PARA GENERACIÓN`,
`RIESGO DE COBERTURA PARCIAL` o `INSUFICIENTE`.

La documentación técnica del algoritmo principal está en
`docs/algoritmo_generacion.md`. El flujo principal de exposición usa
`services/ia/horario_ia_service.py` y `POST /api/ia/generar-horario`.
La generación de horarios queda centralizada en `services/ia/` y `POST /api/ia/generar-horario` es el único flujo público. El sistema usa optimización mediante algoritmo genético y reglas; no
realiza entrenamiento automático de machine learning.

El recorrido recomendado para exposición académica está en
`docs/guia_demo.md`.

---

## Credenciales locales

La cuenta administradora inicial debe configurarse localmente mediante
`OPTISHIFT_ADMIN_PASSWORD` o mediante ingreso interactivo en terminal al
ejecutar `python scripts/create_admin.py`. No se incluyen credenciales reales ni
predeterminadas en el repositorio. La contraseña se guarda hasheada en la tabla
`usuarios`.

---

## Ejecución del proyecto

Con el entorno virtual activo:

```bash
python app.py
```

`python app.py` inicia con debug desactivado por defecto. Para activarlo de
forma explícita en desarrollo local, definir `FLASK_DEBUG=true` antes de
ejecutar el comando.

También puede ejecutarse con Flask CLI:

```bash
flask run
```

Por defecto estará disponible en:

```text
http://127.0.0.1:5000
```

---

## Pruebas

Ejecutar toda la suite:

```bash
pytest -p no:cacheprovider
```

Ejecutar pruebas puntuales:

```bash
pytest tests/test_auth.py
pytest tests/test_ia_horarios.py
pytest tests/test_mvp_frontend_api.py
```

El proyecto incluye pruebas para autenticación, catálogos, empleados, turnos,
requerimientos, permisos, horarios, dashboard, frontend conectado e IA. No se
debe afirmar que la suite pasa correctamente sin ejecutar estos comandos en el
entorno local correspondiente.

---

## Estado actual del proyecto

OptiShift AI es un MVP académico funcional en desarrollo. El proyecto incluye
pruebas automatizadas para los módulos principales de autenticación, catálogos,
empleados, turnos, requerimientos, permisos, horarios, dashboard e IA. El
sistema aún puede mejorar en reportes, visualización avanzada de conflictos,
exportaciones y notificaciones.

---

## Próximas mejoras

- Mejorar reportes administrativos.
- Mejorar visualización de conflictos y cobertura por área.
- Exportar horarios a PDF o Excel.
- Ajustar y comparar parámetros del algoritmo de optimización.
- Agregar notificaciones a empleados.
- Registrar historial de cambios en horarios.
- Mejorar auditoría de acciones administrativas.

---

## Autores

- Cristhian Tuarez
- María Intriago

---

## Licencia

Proyecto desarrollado con fines académicos.
