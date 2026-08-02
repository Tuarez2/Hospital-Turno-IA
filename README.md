# OptiShift AI

**Sistema inteligente para la planificación y optimización de turnos hospitalarios 24/7.**

OptiShift AI automatiza la generación de horarios laborales mediante un **algoritmo genético**, una **heurística greedy** y un conjunto de restricciones configurables. El sistema busca garantizar cobertura operativa, descanso adecuado, compatibilidad de cargos y áreas, equidad de carga y cumplimiento de permisos y disponibilidades.

---

## Descripción

La planificación manual de turnos hospitalarios puede volverse compleja debido a la cantidad de empleados, áreas, cargos, horarios, permisos y restricciones laborales que deben considerarse simultáneamente.

OptiShift AI centraliza la administración del personal y utiliza optimización metaheurística para generar propuestas de horarios que:

- Cubren los requerimientos de cada turno.
- Respetan permisos y disponibilidades.
- Evitan solapamientos y dobles turnos.
- Controlan las horas máximas de trabajo.
- Aplican un descanso mínimo configurable.
- Consideran preferencias del personal.
- Favorecen la distribución equitativa de la carga.
- Detectan y presentan conflictos que requieren revisión manual.

El proyecto está orientado a un entorno hospitalario, pero su arquitectura puede adaptarse a otras organizaciones con operaciones continuas.

---

## Funcionalidades principales

### Administración

- Gestión de usuarios y roles.
- Gestión de empleados.
- Administración de áreas y cargos.
- Configuración de turnos.
- Registro de disponibilidades.
- Gestión de preferencias de turno.
- Solicitudes y aprobación de permisos.
- Definición de requerimientos de cobertura.
- Generación y administración de horarios.
- Resolución manual de conflictos.
- Visualización de métricas y cobertura.

### Generación inteligente de horarios

- Generación automática por área y rango de fechas.
- Población inicial apoyada en una heurística greedy.
- Optimización mediante algoritmo genético.
- Evaluación de restricciones duras y reglas blandas.
- Detección de conflictos de cobertura.
- Persistencia de métricas, parámetros y reglas utilizadas.
- Prevención de horarios superpuestos para una misma área.
- Configuración de reglas antes de cada generación.

### Portal del empleado

- Consulta del horario personal.
- Visualización de perfil.
- Gestión de solicitudes de permiso.
- Navegación adaptada a dispositivos móviles.

### Experiencia de usuario

- Modales propios sin diálogos nativos del navegador.
- Estados de carga y prevención de doble envío.
- Navegación responsive.
- Accesibilidad básica con ARIA y control de foco.
- Clasificación de horarios en:
  - Vigentes.
  - Historial.
  - Anulados.
  - Todos.
- Panel visual para la revisión de conflictos.
- Toasts para mensajes de éxito, advertencia y error.

---

## Arquitectura general

El proyecto utiliza una arquitectura Flask organizada por capas:

```mermaid
flowchart LR
    UI[Templates y JavaScript] --> R[Routes]
    R --> C[Controllers]
    C --> S[Services]
    S --> M[Models]
    M --> DB[(MySQL)]

    S --> IA[Motor de optimización]
    IA --> G[Heurística greedy]
    IA --> AG[Algoritmo genético]
    IA --> E[Evaluación y restricciones]
```

### Flujo principal de generación

```mermaid
flowchart TD
    A[Seleccionar área y fechas] --> B[Cargar empleados, turnos y requerimientos]
    B --> C[Normalizar reglas de generación]
    C --> D[Crear población inicial]
    D --> E[Evaluar candidatos]
    E --> F[Selección, cruce y mutación]
    F --> G{¿Criterio de parada?}
    G -- No --> E
    G -- Sí --> H[Seleccionar mejor horario]
    H --> I[Mostrar métricas y conflictos]
    I --> J[Guardar, revisar o descartar]
```

---

## Motor de optimización

OptiShift AI no utiliza un modelo predictivo que necesite entrenamiento previo. Utiliza un proceso de **optimización metaheurística** que construye y mejora propuestas de horarios a partir de los datos existentes.

### Heurística greedy

La heurística greedy ayuda a construir propuestas iniciales priorizando asignaciones viables. Su objetivo es reducir el espacio de búsqueda y proporcionar una población inicial de mejor calidad al algoritmo genético.

### Algoritmo genético

El ciclo evolutivo incluye:

1. Generación de la población inicial.
2. Evaluación del fitness.
3. Selección de candidatos.
4. Cruce de soluciones.
5. Mutación.
6. Elitismo.
7. Repetición hasta alcanzar el límite de generaciones, tiempo o ausencia de mejora.

### Restricciones obligatorias

Las siguientes reglas no pueden desactivarse:

- Empleado activo.
- Turno activo.
- Compatibilidad entre empleado, cargo y área.
- Respeto de permisos aprobados.
- Respeto de indisponibilidades administrativas.
- Ausencia de doble turno en el mismo día.
- Ausencia de solapamientos.
- Cumplimiento de horas máximas individuales.
- Cobertura de requerimientos.

### Reglas configurables

Cada generación puede definir:

| Regla | Valor predeterminado | Tipo |
|---|---:|---|
| Descanso mínimo | 12 horas | Restricción configurable |
| Considerar preferencias | Activado | Regla blanda |
| Priorizar equidad | Activado | Regla blanda |
| Máximo recomendado de noches | 2 | Penalización |
| Máximo recomendado de fines de semana | 1 | Penalización |

El descanso mínimo puede configurarse entre **8 y 24 horas**.

Las reglas utilizadas quedan almacenadas junto con los parámetros y resultados de la generación para mantener trazabilidad.

---

## Tecnologías utilizadas

### Backend

- Python 3.13
- Flask
- Flask-SQLAlchemy
- Flask-Migrate
- Flask-Login
- SQLAlchemy
- PyMySQL
- Werkzeug

### Base de datos

- MySQL
- Alembic para migraciones

### Frontend

- HTML5
- CSS3
- JavaScript
- Jinja2
- Diseño responsive sin frameworks frontend externos

### Pruebas

- pytest
- Pruebas unitarias
- Pruebas de integración
- Pruebas de seguridad
- Pruebas de servicios de IA
- Pruebas de comportamiento frontend

Estado actual de referencia:

```text
297 pruebas aprobadas
87 subtests aprobados
```

---

## Estructura del proyecto

```text
OptiShift_AI/
├── app.py
├── config.py
├── requirements.txt
├── controllers/
├── database/
│   ├── migrations/
│   ├── schema.sql
│   └── seed.sql
├── docs/
├── middleware/
├── models/
├── routes/
├── scripts/
│   ├── create_admin.py
│   ├── seed_initial_data.py
│   └── check_seed_coverage.py
├── services/
│   ├── ia/
│   │   ├── algoritmo_genetico.py
│   │   ├── data_loader.py
│   │   ├── evaluacion.py
│   │   ├── horario_ia_service.py
│   │   ├── reglas_generacion.py
│   │   ├── restricciones.py
│   │   └── result_serializer.py
│   └── ...
├── static/
│   ├── css/
│   └── js/
├── templates/
│   ├── admin/
│   ├── auth/
│   ├── empleado/
│   ├── layouts/
│   └── partials/
├── tests/
└── utils/
```

---

## Requisitos

Antes de instalar el proyecto, asegúrate de tener:

- Python 3.13 o una versión compatible.
- MySQL 8 o superior.
- Git.
- `pip`.
- PowerShell, CMD o una terminal equivalente.

---

## Instalación

### 1. Clonar el repositorio

```bash
git clone https://github.com/Tuarez2/Hospital-Turno-IA.git
cd Hospital-Turno-IA
```

### 2. Crear un entorno virtual

En PowerShell:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

En CMD:

```cmd
py -3.13 -m venv .venv
.venv\Scripts\activate
```

En Linux o macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Instalar dependencias

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

---

## Configuración

Crea un archivo `.env` en la raíz del proyecto:

```env
SECRET_KEY=CAMBIAR_POR_UNA_CLAVE_SEGURA

MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=usuario_mysql
MYSQL_PASSWORD=contraseña_mysql
MYSQL_DB=optishift_ai

FLASK_DEBUG=false
```

El archivo `.env` no debe incluirse en Git.

### Variables opcionales para scripts

```env
OPTISHIFT_ADMIN_USERNAME=admin
OPTISHIFT_ADMIN_EMAIL=admin@optishift.local
OPTISHIFT_ADMIN_PASSWORD=CAMBIAR_POR_UNA_CONTRASENA_SEGURA

OPTISHIFT_SEED_EMPLOYEE_PASSWORD=CAMBIAR_POR_UNA_CONTRASENA_SEGURA
```

OptiShift AI no incluye contraseñas predeterminadas dentro del código.

---

## Preparación de la base de datos

### 1. Crear la base

```sql
CREATE DATABASE optishift_ai
CHARACTER SET utf8mb4
COLLATE utf8mb4_unicode_ci;
```

### 2. Aplicar migraciones

En Windows:

```powershell
.\.venv\Scripts\python.exe -m flask --app app db --directory database/migrations upgrade
```

En Linux o macOS:

```bash
python -m flask --app app db --directory database/migrations upgrade
```

### 3. Cargar catálogos mínimos

Carga el contenido de:

```text
database/seed.sql
```

Este archivo contiene los catálogos base, como roles, cargos, áreas y turnos.

### 4. Crear el administrador

Configura `OPTISHIFT_ADMIN_PASSWORD` y ejecuta:

```powershell
.\.venv\Scripts\python.exe scripts\create_admin.py
```

El script también puede solicitar la contraseña de forma segura mediante la terminal.

---

## Datos académicos opcionales

Para cargar datos académicos de prueba:

```powershell
$env:OPTISHIFT_ADMIN_PASSWORD="CONTRASENA_SEGURA"
$env:OPTISHIFT_SEED_EMPLOYEE_PASSWORD="CONTRASENA_SEGURA"

.\.venv\Scripts\python.exe scripts\seed_initial_data.py
```

Este paso es opcional y no debe ejecutarse sobre una base de datos con información real sin una revisión previa.

---

## Ejecución

En Windows:

```powershell
.\.venv\Scripts\python.exe -m flask --app app run `
  --host 127.0.0.1 `
  --port 5000 `
  --no-debugger `
  --no-reload
```

Luego abre:

```text
http://127.0.0.1:5000
```

Para desarrollo controlado, `FLASK_DEBUG` puede configurarse explícitamente. En ausencia de esta variable, el modo debug permanece desactivado.

---

## Ejecución de pruebas

### Suite completa

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

### Pruebas de horarios e IA

```powershell
.\.venv\Scripts\python.exe -m pytest `
  tests/test_horarios.py `
  tests/test_ia_horarios.py `
  tests/test_ia_scheduler.py -q
```

### Pruebas frontend

```powershell
.\.venv\Scripts\python.exe -m pytest `
  tests/test_frontend_dialogs.py `
  tests/test_frontend_visual_audit.py `
  tests/test_mvp_frontend_api.py -q
```

### Comprobar JavaScript

```powershell
node --check static/js/main.js
```

---

## Flujo de uso

1. Iniciar sesión como administrador.
2. Registrar áreas, cargos y turnos.
3. Registrar empleados.
4. Configurar disponibilidades y preferencias.
5. Registrar permisos.
6. Definir requerimientos de cobertura.
7. Abrir el generador de horarios.
8. Seleccionar área y rango de fechas.
9. Configurar las reglas de generación.
10. Ejecutar la optimización.
11. Revisar métricas y conflictos.
12. Guardar, modificar, aprobar o descartar el horario.

---

## Gestión de horarios

La pantalla de horarios organiza los registros en:

### Vigentes

Horarios activos cuya fecha final es igual o posterior a la fecha actual.

### Historial

Horarios no cancelados cuya fecha final ya pasó.

### Anulados

Horarios cancelados o inactivos.

### Todos

Vista completa de los horarios disponibles en el rango consultado.

Los horarios históricos o anulados no se eliminan físicamente, ya que forman parte de la trazabilidad del sistema.

---

## Seguridad

El proyecto incorpora:

- Contraseñas almacenadas mediante hash.
- Protección de rutas por autenticación y rol.
- Validación de variables de entorno obligatorias.
- Debug desactivado por defecto.
- Ausencia de credenciales predeterminadas en el código.
- Validación centralizada de asignaciones.
- Prevención de horarios superpuestos.
- Control de transiciones de estado.
- Manejo de errores mediante respuestas estructuradas.
- Limpieza de datos sensibles en modales.
- Prevención de doble envío en formularios.

No publiques:

- Archivos `.env`.
- Contraseñas.
- Claves secretas.
- Exportaciones reales de la base de datos.
- Información personal de empleados.

---

## Documentación adicional

La carpeta `docs/` contiene documentación complementaria:

```text
docs/
├── api_endpoints.md
└── guia_demo.md
```

También pueden consultarse:

- Migraciones en `database/migrations/`.
- Esquema inicial en `database/schema.sql`.
- Pruebas en `tests/`.
- Implementación del motor en `services/ia/`.

---

## Estado del proyecto

El proyecto cuenta actualmente con:

- Arquitectura modular por capas.
- Motor de generación de horarios operativo.
- Reglas configurables por generación.
- Validación de restricciones duras.
- Métricas y conflictos persistidos.
- Gestión manual de asignaciones.
- Prevención de solapamientos.
- Interfaz administrativa responsive.
- Portal del empleado.
- Suite automatizada de pruebas.
- Controles básicos de seguridad y accesibilidad.

---

## Posibles mejoras futuras

- Pruebas de integración adicionales sobre MySQL.
- Panel de indicadores históricos.
- Exportación de horarios a PDF o Excel.
- Notificaciones a empleados.
- Integración con correo institucional.
- Control de versiones de horarios.
- Auditoría detallada de cambios.
- Optimización de consultas para grandes volúmenes.
- Despliegue mediante contenedores.
- Integración continua con GitHub Actions.

---

## Equipo

Proyecto desarrollado como parte de un trabajo académico de Inteligencia Artificial y Desarrollo de Software.

### Integrantes

- Cristhian Tuarez
- María Intriago

### Institución

- Escuela Superior Politécnica de Manabí "Manuel Félix Lopez" - ESPAM MFL
- Ingeniería en Ciencias de la Computación
- Inteligencia Artificial - Ing. Enrique Macías Arias, Mgtr.

---

## Licencia

Este proyecto fue desarrollado con fines académicos.

Antes de utilizarlo en un entorno productivo, debe realizarse una revisión adicional de seguridad, cumplimiento legal, protección de datos y normativas laborales aplicables.

---

## Aviso

OptiShift AI genera propuestas de planificación basadas en los datos y reglas configuradas. La aprobación final de un horario debe ser realizada por personal autorizado.

El sistema no sustituye la supervisión administrativa ni el cumplimiento de las políticas laborales de la organización.
