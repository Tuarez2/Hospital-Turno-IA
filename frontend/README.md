# Integración del frontend desde Stitch

Esta carpeta conserva los insumos de diseño separados del backend Flask. Los
exports de Stitch usan Tailwind CSS, pero no se integran como una única página
ni se copian directamente sobre `templates/`.

## Flujo de integración

1. Copiar el export original a `frontend/stitch_exports/` solo como referencia.
2. Separar el layout principal en `templates/layouts/base.html`.
3. Separar navegación, encabezado y alertas en `templates/partials/`.
4. Convertir cada pantalla en un template independiente dentro de su módulo.
5. Pasar la lógica JavaScript a `static/js/modules/`.
6. Centralizar las llamadas al backend en `static/js/api/client.js`.
7. Evitar duplicar navegación, scripts y estilos en cada pantalla.

Los estilos globales viven en `static/css/app.css`; `static/css/tailwind.css`
queda reservado como punto de entrada de Tailwind. No se debe editar el export
original para convertirlo en la versión integrada: la referencia y el código
de producción tienen ciclos de vida distintos.

Consulta también [integration_notes.md](integration_notes.md).
