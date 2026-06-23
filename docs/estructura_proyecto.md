# Estructura del proyecto

OptiShift AI mantiene el backend Flask, la integración frontend, la futura
capa algorítmica, la persistencia, las pruebas y la documentación en áreas
independientes. Esta organización describe el estado real del repositorio; los
módulos aún no implementados se conservan únicamente como puntos de extensión.

```text
OptiShift_AI/
├── app.py                    # Application factory y registro de blueprints
├── config.py                 # Configuración de Flask y SQLAlchemy
├── database/                 # Conexión, esquema, semillas y migraciones
├── models/                   # Modelos SQLAlchemy
├── routes/                   # Blueprints y contratos HTTP
├── controllers/              # Adaptación request/response
├── services/                 # Lógica de negocio
├── middleware/               # Autenticación, roles y validación transversal
├── algorithms/               # Puntos de extensión del algoritmo genético
├── utils/                    # Respuestas, validadores y utilidades comunes
├── frontend/                 # Exports originales y notas de integración
├── templates/                # Templates Jinja organizados por módulo
├── static/                   # CSS, JavaScript modular e imágenes
├── tests/                    # Pruebas automatizadas
└── docs/                     # Documentación técnica y funcional
```

## Backend Flask

La cadena de dependencias es `routes -> controllers -> services -> models`.
`app.py` registra actualmente los blueprints funcionales de autenticación,
cargos, empleados, turnos, disponibilidades y requerimientos. Los archivos
vacíos heredados de módulos futuros se mantienen fuera de ese registro para no
alterar endpoints ni comportamiento.

Los nombres singulares y plurales existentes responden al tipo de capa:
servicios y modelos usan el recurso singular, mientras que los blueprints y
controladores HTTP pueden usar el plural. `utils/response.py` conserva su nombre
porque ya forma parte de los imports activos.

## Persistencia

`database/connection.py` expone las extensiones de SQLAlchemy y Flask-Migrate.
Las migraciones existentes permanecen en `database/migrations/versions/` y no
deben editarse ni eliminarse durante cambios estructurales.

## Inteligencia artificial

`algorithms/` define los límites del futuro planificador: representación de
cromosomas, restricciones, aptitud y orquestación. Estos archivos solo tienen
documentación de propósito; el algoritmo genético todavía no está implementado.
`services/algoritmo_service.py` será la capa de acceso desde la aplicación.

El modelo `models/generacion_ia.py` se conserva porque representa persistencia,
no implementación algorítmica.

## Frontend

Los exports de Stitch se conservan en `frontend/stitch_exports/` como referencia.
La integración productiva se divide entre `templates/layouts/`, templates por
módulo, `templates/partials/`, JavaScript por módulo, un cliente API reutilizable
y CSS global/Tailwind. Véase `frontend/README.md` para el flujo completo.

## Archivos vacíos y directorios reservados

Los directorios que deben existir antes de tener contenido usan `.gitkeep`.
Los puntos de extensión Python de IA contienen docstrings mínimos. Las
plantillas y módulos históricos todavía vacíos no se convierten en pantallas o
funcionalidad durante esta fase.

## Validación

Desde la raíz del repositorio:

```bash
python -m pytest
python -m flask --app app routes
```

La segunda orden permite comparar los endpoints registrados antes y después de
un cambio estructural.
