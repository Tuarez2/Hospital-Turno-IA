# OptiShift AI

**OptiShift AI** es un sistema web inteligente para la asignación automática de turnos de personal en entornos 24/7, desarrollado como proyecto académico de Inteligencia Artificial. El sistema utiliza una metaheurística basada en **algoritmo genético** para generar horarios considerando cobertura hospitalaria, cargos, áreas, permisos aprobados, descanso mínimo, disponibilidad administrativa, horas máximas semanales, preferencias blandas y equidad de carga.

El proyecto está orientado a escenarios donde la planificación manual de turnos puede generar sobrecarga laboral, errores de asignación o incumplimiento de restricciones operativas.

---

## Objetivo del proyecto

Desarrollar una aplicación web que permita registrar empleados, áreas hospitalarias, cargos, turnos, disponibilidades y requerimientos de cobertura, para luego generar una propuesta de horario mediante un algoritmo genético que busque una asignación óptima o cercana a óptima.

---

## Problema que resuelve

En organizaciones con operación continua, como hospitales, clínicas o centros de atención 24/7, la asignación manual de turnos puede presentar problemas como:

* Sobrecarga de trabajo para ciertos empleados.
* Falta de descanso adecuado entre turnos.
* Asignación de personal sin el cargo o habilidad requerida.
* Incumplimiento de horas máximas semanales.
* Errores humanos en la planificación.
* Dificultad para cubrir todos los turnos necesarios.

OptiShift AI busca apoyar este proceso mediante una solución automatizada basada en inteligencia artificial.

---

## Alcance del MVP

El alcance del proyecto se limita a un producto mínimo viable enfocado en la generación inteligente de horarios.

### Estado de integración frontend/backend

El frontend vigente en templates Jinja ya consume APIs reales para login por
correo, dashboard, cargos, áreas dentro de Cargos, turnos, empleados,
disponibilidad, preferencias, requerimientos, permisos, generador IA mediante
`/api/ia/generar-horario`, horarios por ID y portal empleado. El generador IA
planifica por área hospitalaria y semana: no permite guardar dos horarios
activos para la misma área y el mismo rango. El estado `GENERADO` representa
una propuesta guardada para revisión; `APROBADO` representa un horario
publicado y visible para empleados. Los horarios `GENERADO` y `APROBADO`
pueden cancelarse por baja lógica desde la UI para permitir una nueva
generación de la misma área/semana.

### Funcionalidades principales

* Autenticación de usuarios.
* Gestión de roles básicos.
* Gestión de áreas hospitalarias dentro de la pantalla de Cargos.
* Gestión de cargos o habilidades principales.
* Gestión de empleados.
* Gestión de turnos.
* Registro de disponibilidades como restricciones o excepciones administrativas.
* Registro y aprobación/rechazo de permisos.
* Registro de requerimientos de personal por fecha, turno, cargo y área.
* Generación automática de horarios por área y semana mediante algoritmo
  genético, bloqueando asignaciones en fechas con permisos aprobados.
* Listado real de horarios guardados y visualización del horario generado por ID.
* Almacenamiento del resultado en base de datos.
* Aprobación/publicación de propuestas para consulta del empleado.
* Cancelación lógica de horarios generados o aprobados.
* Resolución manual de requerimientos sin cubrir con candidatos validados por
  restricciones duras.

### Funcionalidades fuera del alcance inicial

* Nómina.
* Control de asistencia.
* Reportes avanzados.
* Notificaciones automáticas.
* Aplicación móvil.
* Multiempresa o multihospital.
* Gestión avanzada de permisos.
* Control biométrico.
* Exportación avanzada de reportes.
* Optimización perfecta garantizada.

---

## Tecnologías utilizadas

### Backend

* Python
* Flask
* Flask-SQLAlchemy
* Flask-Migrate
* PyMySQL
* MySQL

### Frontend

* Stitch
* Tailwind CSS
* HTML
* JavaScript

Las interfaces serán diseñadas en Stitch y exportadas con Tailwind CSS para integrarlas progresivamente con el backend.

### Inteligencia Artificial

* Algoritmo genético implementado en Python.
* Función fitness personalizada.
* Restricciones duras y blandas para evaluar la calidad del horario generado.

### Control de versiones

* Git
* GitHub

---

## Metaheurística utilizada

El proyecto utiliza un **algoritmo genético** para resolver el problema de asignación de turnos.

Una posible solución representa un horario completo. Cada asignación de empleado a una fecha y turno puede interpretarse como un gen, mientras que el conjunto completo de asignaciones representa un cromosoma.

El algoritmo evalúa cada solución mediante una función fitness, penalizando incumplimientos de restricciones.

### Restricciones consideradas

#### Restricciones duras

* No asignar empleados inactivos.
* No asignar empleados a cargos incompatibles.
* No asignar turnos inactivos.
* No asignar un empleado a dos turnos solapados.
* Respetar el descanso mínimo entre turnos.
* No superar las horas máximas semanales.
* Cubrir la cantidad mínima requerida por turno y cargo.
* Respetar permisos aprobados y restricciones administrativas de disponibilidad.

#### Restricciones blandas

* Considerar preferencias de turno sin bloquear la cobertura.
* Balancear la carga laboral entre empleados del mismo cargo y área.
* Reducir exceso de turnos nocturnos.
* Reducir exceso de fines de semana.
* Evitar asignaciones poco convenientes cuando existan mejores alternativas.

---

## Modelo de base de datos

El sistema utiliza una base de datos relacional en MySQL. Las principales entidades del modelo son:

### Roles

Define los tipos de usuario del sistema.

Ejemplos:

* Administrador
* Planificador
* Empleado

### Usuarios

Representa las credenciales de acceso al sistema.

Cada empleado tendrá un usuario asociado para poder iniciar sesión con correo
electrónico y consultar su horario.

### Cargos

Representa el cargo o habilidad principal del empleado.

Ejemplos:

* Enfermero
* Auxiliar
* Médico
* Supervisor

Para el MVP, el cargo funciona como la habilidad principal usada por el algoritmo.

### Áreas

Representa la unidad hospitalaria donde trabaja el empleado o donde se requiere cobertura.

Ejemplos:

* Emergencia
* UCI
* Pediatría
* Hospitalización

El cargo describe la función o habilidad; el área describe el servicio o lugar operativo.

### Empleados

Representa al personal que puede ser asignado a los turnos.

Contiene información como cédula, nombres, apellidos, teléfono, cargo, área principal, horas contratadas y horas máximas semanales.

### Turnos

Define los bloques horarios disponibles.

Ejemplos:

* Mañana
* Tarde
* Noche

También permite manejar turnos que cruzan la medianoche.

### Disponibilidades

Representa restricciones o excepciones administrativas para una fecha y turno
específicos. La ausencia de una disponibilidad registrada no impide asignar a
un empleado activo y compatible; un registro explícito con `disponible=false`
sí bloquea esa asignación para la IA.

### Preferencias de turno

Permite registrar preferencias del empleado respecto a determinados turnos.

Estas preferencias se consideran restricciones blandas dentro del algoritmo.
Si una preferencia entra en conflicto con la cobertura hospitalaria y las
restricciones duras, prevalece la cobertura.

### Requerimientos de turno

Define cuántos empleados de cada cargo y área se necesitan para una fecha y turno determinados.

Esta tabla es fundamental para que el algoritmo sepa qué debe cubrir. En el
MVP los requerimientos mínimos por área, cargo y turno son restricciones duras.

### Horarios

Representa la cabecera de un horario generado por el algoritmo.

Incluye el rango de fechas, estado, puntaje fitness y penalizaciones.

### Horario detalles

Representa cada asignación específica dentro de un horario generado.

Ejemplo:

* Fecha
* Turno
* Empleado
* Cargo
* Área

---

## Estructura del proyecto

```text
OptiShift_AI/
│
├── app.py
├── config.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
│
├── database/
│   ├── connection.py
│   ├── schema.sql
│   ├── seed.sql
│   ├── demo_data.sql
│   └── migrations/
│
├── models/
│   ├── __init__.py
│   ├── rol.py
│   ├── usuario.py
│   ├── area.py
│   ├── cargo.py
│   ├── empleado.py
│   ├── turno.py
│   ├── disponibilidad.py
│   ├── preferencia_turno.py
│   ├── requerimiento_turno.py
│   ├── horario.py
│   └── horario_detalle.py
│
├── routes/
│   ├── auth_routes.py
│   ├── areas_routes.py
│   ├── cargos_routes.py
│   ├── empleados_routes.py
│   ├── turnos_routes.py
│   ├── disponibilidades_routes.py
│   ├── requerimientos_routes.py
│   ├── preferencias_routes.py
│   └── horarios_routes.py
│
├── controllers/
│   ├── auth_controller.py
│   ├── areas_controller.py
│   ├── cargos_controller.py
│   ├── empleados_controller.py
│   ├── turnos_controller.py
│   ├── disponibilidades_controller.py
│   ├── requerimientos_controller.py
│   ├── preferencias_controller.py
│   └── horarios_controller.py
│
├── services/
│   ├── auth_service.py
│   ├── area_service.py
│   ├── cargo_service.py
│   ├── empleado_service.py
│   ├── turno_service.py
│   ├── disponibilidad_service.py
│   ├── requerimiento_service.py
│   ├── preferencia_service.py
│   ├── horario_service.py
│   └── algoritmo_service.py
│
├── algorithms/
│   ├── __init__.py
│   ├── genetic_scheduler.py
│   ├── fitness.py
│   ├── chromosome.py
│   └── constraints.py
│
├── utils/
│   ├── response.py
│   ├── request_helpers.py
│   ├── security.py
│   ├── validators.py
│   └── __init__.py
│
├── tests/
│   ├── test_auth.py
│   ├── test_areas.py
│   ├── test_cargos.py
│   ├── test_empleados.py
│   ├── test_turnos.py
│   ├── test_disponibilidades.py
│   ├── test_requerimientos.py
│   ├── test_preferencias_turno.py
│   ├── test_horarios.py
│   ├── test_algoritmo.py
│   ├── test_flujo_completo.py
│   └── test_estructura_backend.py
│
├── docs/
│   ├── api.md
│   ├── estructura_proyecto.md
│   └── algoritmo_genetico.md
│
├── templates/
│   ├── layouts/
│   │   ├── base_admin.html
│   │   └── base_employee.html
│   ├── partials/
│   ├── auth/
│   ├── admin/
│   ├── empleado/
│   └── errores/
│
└── static/
    ├── css/
    │   └── styles.css
    ├── js/
    │   ├── api.js
    │   └── main.js
    └── img/
        └── favicon.svg
```

La descripción detallada y actualizada de cada área está en
[`docs/estructura_proyecto.md`](docs/estructura_proyecto.md). Los exports de
Stitch no se versionan como una carpeta `frontend/`; cuando haya una integración
definitiva se documentará y se conectará contra las APIs existentes.

---

## Instalación y configuración

### 1. Clonar el repositorio

```bash
git clone <https://github.com/Tuarez2/Hospital-Turno-IA.git>
cd OptiShift_AI
```

### 2. Crear entorno virtual

```bash
python -m venv venv
```

### 3. Activar entorno virtual

En Windows:

```bash
venv\Scripts\activate
```

En Linux o macOS:

```bash
source venv/bin/activate
```

### 4. Instalar dependencias

```bash
pip install -r requirements.txt
```

### 5. Configurar variables de entorno

Crear un archivo `.env` en la raíz del proyecto.

Ejemplo:

```env
FLASK_APP=app.py
FLASK_ENV=development

SECRET_KEY=clave_secreta_de_desarrollo

MYSQL_HOST=localhost
MYSQL_USER=root
MYSQL_PASSWORD=tu_password
MYSQL_DB=optishift_ai_db
```

### 6. Ejecutar migraciones

```bash
flask db init
flask db migrate -m "Migracion inicial"
flask db upgrade
```

### 7. Cargar datos de prueba

```bash
python database/seed_dev.py
```

Ver detalle de usuarios y datos cargados en [`docs/datos_prueba.md`](docs/datos_prueba.md).

### 8. Ejecutar la aplicación

```bash
flask run
```

La aplicación estará disponible en:

```text
http://127.0.0.1:5000
```

---

## Datos de prueba

Para cargar los datos mínimos de desarrollo:

```bash
python database/seed_dev.py
```

El detalle de credenciales y registros cargados está en [`docs/datos_prueba.md`](docs/datos_prueba.md).

Para limpiar completamente la base local y dejar solo el dataset oficial del
Generador IA:

```bash
venv\Scripts\python.exe scripts\demo_ia.py reset-local-total --confirm LIMPIAR_BD_LOCAL
venv\Scripts\python.exe scripts\demo_ia.py seed
venv\Scripts\python.exe scripts\demo_ia.py status
```

Para preparar solo la demo sin borrar toda la base:

```bash
venv\Scripts\python.exe scripts\demo_ia.py reset-demo
venv\Scripts\python.exe scripts\demo_ia.py seed
```

Para revisar conteos y validar que no haya acumulacion demo activa:

```bash
python scripts/demo_ia.py status
```

Credenciales demo IA:

```text
admin.demo@optishift.local / DemoIA12345!
ia.demo.planificador@optishift.local / DemoIA12345!
ia.demo.emp.01@optishift.local / DemoIA12345!
```

Al iniciar sesion con el administrador o planificador demo el sistema entra en
`modo_demo`: el Generador IA muestra la etiqueta "Modo demo", sugiere la semana
preparada `2026-W30` y filtra las areas hacia el dataset oficial demo. La
semana demo es solo un dato de prueba; los usuarios normales no quedan
amarrados a esa semana y pueden generar por cualquier area activa y semana con
requerimientos reales.

La credencial `ia.demo.emp.01@optishift.local` es la cuenta recomendada para
presentar el Portal Empleado: permite abrir Mi horario, Mi perfil y Mis
permisos con datos asociados al dataset oficial demo.

El detalle del dataset IA esta en [`docs/datos_demo_ia.md`](docs/datos_demo_ia.md).

---

## Flujo general del sistema

```text
1. El administrador o planificador inicia sesión con correo electrónico.
2. Registra cargos.
3. Registra áreas hospitalarias.
4. Registra empleados con cargo y área principal.
5. Registra turnos.
6. Registra disponibilidades solo cuando existan restricciones o excepciones administrativas.
7. Define requerimientos de cobertura por fecha, turno, cargo y área.
8. Selecciona área y semana, y ejecuta el algoritmo genético.
9. El sistema genera una propuesta de horario.
10. El horario se guarda como `GENERADO` para revisión.
11. Si existen conflictos de cobertura, administración puede resolverlos con
    asignación manual validada.
12. Solo puede existir un horario activo por área y semana en estado
    `GENERADO`, `APROBADO` o `PUBLICADO`; para volver a generar se cancela el
    horario anterior.
13. Administración aprueba/publica el horario como `APROBADO`.
14. Los empleados pueden iniciar sesión con correo, consultar solo horarios publicados y solicitar permisos.
```

---

## Endpoints principales previstos

### Autenticación

```text
POST /api/auth/register
POST /api/auth/login
POST /api/auth/logout
GET  /api/auth/me
```

### Cargos

```text
GET    /api/cargos
GET    /api/cargos/<id>
POST   /api/cargos
PUT    /api/cargos/<id>
PATCH  /api/cargos/<id>/desactivar
```

### Áreas

```text
GET    /api/areas
GET    /api/areas/<id>
POST   /api/areas
PUT    /api/areas/<id>
PATCH  /api/areas/<id>/desactivar
PATCH  /api/areas/<id>/activar
```

### Empleados

```text
GET    /api/empleados
GET    /api/empleados/<id>
POST   /api/empleados
PUT    /api/empleados/<id>
PATCH  /api/empleados/<id>/desactivar
```

### Turnos

```text
GET    /api/turnos
GET    /api/turnos/<id>
POST   /api/turnos
PUT    /api/turnos/<id>
PATCH  /api/turnos/<id>/desactivar
```

### Disponibilidades

```text
GET    /api/disponibilidades
POST   /api/disponibilidades
PUT    /api/disponibilidades/<id>
DELETE /api/disponibilidades/<id>
```

### Requerimientos

```text
GET    /api/requerimientos
POST   /api/requerimientos
PUT    /api/requerimientos/<id>
DELETE /api/requerimientos/<id>
```

### Horarios

```text
POST /api/ia/generar-horario
GET  /api/ia/estado
GET  /api/horarios
GET  /api/horarios/<id>
GET  /api/horarios/<id>/detalles
PATCH /api/horarios/<id>/cancelar
GET  /api/horarios/<id>/conflictos/candidatos
POST /api/horarios/<id>/resolver-conflicto
```

`POST /api/horarios/generar` y `/api/generador-ia/generar-borrador` se
mantienen como compatibilidad legacy y no son el flujo principal de la demo.
`/api/horarios/borrador-actual` se conserva como vista preliminar legacy, pero
`/admin/horarios` usa el listado real de `GET /api/horarios`.

---

## Estado actual del desarrollo

El proyecto se encuentra en fase de estabilización del MVP académico.

Avances principales:

* Autenticación, roles y protección de APIs administrativas.
* CRUDs principales conectados a backend.
* IA oficial conectada por `/api/ia/generar-horario`.
* Generación IA por área y semana, con bloqueo de duplicados activos.
* Guardado de propuestas como `GENERADO`.
* Cancelación lógica de horarios y resolución manual de conflictos de cobertura.
* Publicación de horarios como `APROBADO` para consulta del empleado.
* Portal empleado sin fallback inseguro ni datos de otro empleado.
* Cambio de contraseña de empleado con validación y hash.
* Pruebas automatizadas para flujos principales.

---

## Flujo de trabajo con Git

El desarrollo se maneja con ramas por funcionalidad.

Rama principal de integración:

```bash
desarrollo
```

Ejemplo de flujo:

```bash
git checkout desarrollo
git pull origin desarrollo
git checkout -b feature/crud-empleados
```

Después de terminar una funcionalidad:

```bash
git status
git add .
git commit -m "feat: implementar CRUD de empleados"
git checkout desarrollo
git merge feature/crud-empleados
git push origin desarrollo
```

---

## Convenciones del proyecto

### Nombres de ramas

```text
feature/nombre-funcionalidad
fix/nombre-correccion
refactor/nombre-refactorizacion
```

### Ejemplos

```text
feature/crud-cargos
feature/crud-empleados
feature/algoritmo-genetico
fix/login-validaciones
refactor/estructura-servicios
```

### Mensajes de commit

```text
feat: agregar nueva funcionalidad
fix: corregir error
refactor: mejorar estructura interna
docs: actualizar documentación
test: agregar o corregir pruebas
```

---

## Pruebas

Para ejecutar pruebas:

```bash
python -m pytest
```

También se pueden ejecutar archivos de prueba individuales:

```bash
python tests/test_auth.py
```

---

## Presentación académica

El proyecto puede presentarse como:

> Sistema inteligente de asignación automática de turnos 24/7 mediante algoritmo genético, considerando cobertura hospitalaria, permisos aprobados, descanso, horas máximas, compatibilidad entre cargos/áreas, preferencias blandas y equidad de carga.

El valor principal del proyecto no está en ser un sistema administrativo completo, sino en demostrar cómo una metaheurística puede apoyar la toma de decisiones en la planificación de turnos.

---

## Autores

* Cristhian Elias Tuárez Cedeño
* María Monserrate Intriago Vélez

---

## Estado del proyecto

Proyecto académico en desarrollo.

Periodo estimado:

```text
Junio 2026 - Agosto 2026
```

---

## Licencia

Este proyecto fue desarrollado con fines académicos.
