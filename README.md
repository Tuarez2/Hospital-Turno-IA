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
área, cargo, fecha y turno, además de restricciones laborales como permisos
aprobados, disponibilidad administrativa, compatibilidad de cargo/área,
descanso mínimo, horas máximas semanales y preferencias de turno.

El módulo de IA genera propuestas de horario mediante un algoritmo genético y
reporta conflictos cuando no es posible cubrir todos los requerimientos.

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
- Registrar requerimientos de cobertura por área, cargo, fecha y turno.
- Considerar permisos, disponibilidad, preferencias y restricciones laborales.
- Generar horarios hospitalarios de forma automática.
- Detectar conflictos o requerimientos no cubiertos.
- Visualizar indicadores de cobertura y turnos desde el dashboard.
- Publicar horarios aprobados para consulta de empleados.

---

## Funcionalidades principales

- Autenticación por correo electrónico y contraseña.
- Autenticación con roles base del sistema.
- Administración básica de usuarios para Administrador.
- Roles base como catálogo protegido.
- CRUD de empleados.
- CRUD de cargos y áreas.
- Gestión de turnos.
- Gestión de permisos.
- Gestión de disponibilidades y preferencias.
- Gestión de requerimientos de turno.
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
- **Empleados:** registro de datos laborales, cargo, área, horas contratadas y
  horas máximas semanales.
- **Turnos:** administración de bloques horarios, incluidos turnos que cruzan
  medianoche.
- **Requerimientos:** definición de cobertura mínima por fecha, turno, cargo y
  área.
- **Permisos:** registro, aprobación y rechazo de solicitudes.
- **Horarios:** creación, consulta, cancelación y publicación de propuestas.
- **IA / algoritmo genético:** optimización de asignaciones mediante reglas,
  restricciones duras/blandas y registro de ejecuciones en historial IA.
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

- Python 3.x
- MySQL
- pip
- Entorno virtual de Python

---

## Instalación

```bash
git clone <url-del-repositorio>
cd OptiShift_AI
python -m venv venv
```

Activar entorno virtual en Windows:

```bash
venv\Scripts\activate
```

Activar entorno virtual en Linux/macOS:

```bash
source venv/bin/activate
```

Instalar dependencias:

```bash
pip install -r requirements.txt
```

---

## Configuración del entorno

Crear un archivo `.env` en la raíz del proyecto. Las variables usadas por
`config.py` son:

```env
SECRET_KEY=clave-secreta-local
MYSQL_HOST=localhost
MYSQL_USER=root
MYSQL_PASSWORD=tu_password
MYSQL_DB=optishift_ai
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
flask db upgrade
```

Cargar datos iniciales mínimos:

```bash
mysql -u <usuario> -p <base_datos> < database/seed.sql
```

Crear o actualizar el administrador inicial:

```bash
python scripts/create_admin.py
```

Cargar datos iniciales realistas para desarrollo académico:

```bash
python scripts/seed_initial_data.py
```

Si existe una base local con registros simulados antiguos, limpiarlos antes de
cargar los datos iniciales:

```bash
python scripts/clean_demo_data.py
python scripts/seed_initial_data.py
```

`database/schema.sql` queda como referencia SQL del esquema vigente. Para la
aplicación Flask, el flujo recomendado para crear o actualizar la estructura es
`flask db upgrade`.

`database/seed.sql` crea, reactiva o normaliza catálogos mínimos:

- Roles: Administrador, Planificador, Empleado.
- Cargos base: Médico General, Médico Intensivista, Enfermero/a, Auxiliar de
  Enfermería, Técnico de Laboratorio, Camillero.
- Áreas base: Emergencia, UCI, Hospitalización, Pediatría, Cirugía,
  Laboratorio.
- Turnos base: Mañana, Tarde, Noche.

`scripts/seed_initial_data.py` crea datos ficticios y realistas para entorno
local/académico: empleados, usuarios asociados, requerimientos,
disponibilidades, preferencias y permisos. Estos datos no son un modo demo y no
se cargan automáticamente; sólo se insertan al ejecutar el script.

La documentación técnica del algoritmo principal está en
`docs/ia_algoritmo_genetico.md`. El sistema usa optimización mediante algoritmo
genético y reglas; no realiza entrenamiento automático de machine learning.

---

## Credenciales de desarrollo

Después de ejecutar `python scripts/create_admin.py`, se puede ingresar con:

```text
Correo: admin@optishift.local
Contraseña: Admin123!
```

Estas credenciales son solo para entorno local/académico y deben cambiarse en
producción. La contraseña se guarda hasheada en la tabla `usuarios`.

---

## Ejecución del proyecto

Con el entorno virtual activo:

```bash
python app.py
```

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
pytest
```

Ejecutar pruebas puntuales:

```bash
pytest tests/test_auth.py
pytest tests/test_ia_horarios.py
pytest tests/test_mvp_frontend_api.py
```

---

## Estado actual del proyecto

OptiShift AI es un MVP académico funcional en desarrollo. Los módulos
principales de autenticación, catálogos, empleados, turnos, requerimientos,
permisos, horarios, dashboard e IA están implementados y cubiertos por pruebas
automatizadas. El sistema aún puede mejorar en reportes, visualización avanzada
de conflictos, exportaciones y notificaciones.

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
