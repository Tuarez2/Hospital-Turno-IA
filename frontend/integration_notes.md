# Notas de integración

- `frontend/stitch_exports/` contiene únicamente fuentes de referencia.
- `templates/` contiene el HTML integrado con Jinja, organizado por módulo.
- `static/js/modules/` contiene comportamiento específico de cada módulo.
- `static/js/api/client.js` será el único punto común para llamadas HTTP.
- `static/css/` contiene Tailwind y los ajustes globales de la aplicación.
- No se deben mezclar modelos, rutas o servicios Python dentro de `frontend/`.

Antes de integrar una pantalla, identificar su layout, sus parciales
reutilizables y sus dependencias. La integración debe hacerse pantalla por
pantalla para preservar los endpoints y contratos existentes.
