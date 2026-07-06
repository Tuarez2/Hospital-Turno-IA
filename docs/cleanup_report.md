# Reporte de limpieza tecnica

Fecha: 2026-06-30  
Rama verificada: `desarrollo`

## Archivos y carpetas eliminados

- `venv/`: entorno virtual local no versionado. Se elimino durante la limpieza
  inicial y luego se recreo localmente con Python 3.13 para resolver imports en
  el IDE y ejecutar pruebas; sigue ignorado por Git.
- `.pytest_cache/`: cache de pruebas no versionado.
- Todos los `__pycache__/` y `*.pyc` generados bajo paquetes Python.
- `templates/_legacy/`: templates antiguos no renderizados por `routes/frontend_routes.py`.
- `static/_legacy/`: CSS/JS antiguos no cargados por los layouts activos.
- `frontend/`: contenia solo notas y README de referencia, no codigo fuente frontend integrable.
- `.agents/` y `.cursor/`: carpetas ocultas vacias de herramientas locales,
  ignoradas por Git y sin proposito dentro del MVP.

No se detectaron archivos `.log`, `.tmp`, `.bak`, `.zip`, bases locales
`*.db/*.sqlite*`, `node_modules/`, `dist/` o `build/` restantes dentro del
arbol util del proyecto.

## Archivos conservados y motivo

- `templates/` y `static/`: se conservan porque `routes/frontend_routes.py`
  renderiza pantallas Jinja activas y los layouts cargan `static/css/styles.css`
  y `static/js/main.js`.
- `algorithms/`: se conserva porque `services/algoritmo_service.py` lo importa
  para generar y persistir horarios, y `tests/test_algoritmo.py` lo cubre.
- `services/ia/`: se conserva porque expone la propuesta IA no persistente por
  `routes/ia_routes.py` y esta cubierto por `tests/test_ia_scheduler.py`.
- `utils/`: se conserva porque controllers, middleware y servicios usan helpers
  de respuesta, parsing, seguridad y validacion.
- `database/migrations/`: se conserva como historial Alembic autoritativo.
- `.env`: se conserva como archivo local ignorado; no esta versionado.

## Cambios en documentacion y configuracion

- `.gitignore`: se reforzo con `*.zip` y `node_modules/` global, manteniendo las
  entradas requeridas para Python, entornos, caches, cobertura, bases locales,
  logs, temporales y builds.
- `README.md`: se retiro la carpeta `frontend/` de la estructura y se actualizo
  la descripcion de `templates/` y `static/`.
- `docs/limpieza_frontend.md`: se actualizo de "movido a legacy" a "legacy
  eliminado".
- `docs/estructura_proyecto.md`: se documento la UI Jinja activa y el modulo
  IA no persistente.

## Riesgos y revisiones manuales

- Si se quiere eliminar completamente la UI Jinja en favor de un frontend
  externo, el siguiente paso seria retirar `routes/frontend_routes.py`,
  `templates/`, `static/` y actualizar pruebas/documentacion. No se hizo porque
  actualmente estan registrados y funcionando.
- `algorithms/` y `services/ia/` tienen responsabilidades parecidas pero
  contratos distintos: persistencia vs propuesta no persistente. No se unifican
  para evitar romper endpoints y tests existentes.
- El archivo local `.env` permanece fuera de Git. Si contiene credenciales
  reales, debe seguir sin versionarse.
