# Integración del frontend desde Stitch

Esta carpeta conserva los insumos de diseño separados del backend Flask. Los
exports de Stitch usan Tailwind CSS, pero no se integran como una única página
ni se copian directamente sobre `templates/`.

## Flujo vigente

1. Conservar el export original en `frontend/stitch_exports/` solo como referencia.
2. Usar los layouts vigentes en `templates/layouts/base_admin.html` y `templates/layouts/base_employee.html`.
3. Reutilizar navegación, encabezado, pie, paneles, modales y alertas desde `templates/partials/`.
4. Mantener las pantallas activas en `templates/admin/`, `templates/auth/` y `templates/empleado/`.
5. Usar `static/css/styles.css` y `static/js/main.js` como assets activos del frontend.
6. Evitar duplicar navegación, scripts y estilos en cada pantalla.

Los archivos de integraciones anteriores se aislaron en `templates/_legacy/` y `static/_legacy/`. No deben volver a usarse como fuente activa sin revalidar sus referencias.

Consulta también [integration_notes.md](integration_notes.md).
