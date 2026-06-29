# Notas de integración

- `frontend/stitch_exports/` contiene únicamente fuentes de referencia.
- `templates/admin/`, `templates/auth/` y `templates/empleado/` contienen el HTML integrado vigente con Jinja.
- `templates/layouts/` y `templates/partials/` contienen los layouts y componentes compartidos vigentes.
- `static/js/main.js` contiene el comportamiento activo del frontend.
- `static/css/styles.css` contiene los estilos activos de la aplicación.
- `templates/_legacy/` y `static/_legacy/` conservan archivos anteriores solo por trazabilidad.
- No se deben mezclar modelos, rutas o servicios Python dentro de `frontend/`.

Antes de integrar una pantalla, identificar su layout, sus parciales
reutilizables y sus dependencias. La integración debe hacerse pantalla por
pantalla para preservar los endpoints y contratos existentes.
