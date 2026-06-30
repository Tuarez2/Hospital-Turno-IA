# Limpieza controlada del frontend

## Alcance

Esta limpieza separa archivos legacy del frontend vigente sin borrar contenido ni cambiar pantallas, layouts, paleta, estilos visuales, interactividad, backend, modelos, base de datos o APIs.

Antes de mover archivos se revisaron referencias por rutas Flask, `render_template`, `extends`, `include`, `url_for`, scripts, estilos e imports JS.

## Rutas frontend actuales

- `/login` -> `templates/auth/login.html`
- `/admin/dashboard` -> `templates/admin/dashboard.html`
- `/admin/empleados` -> `templates/admin/empleados.html`
- `/admin/cargos` -> `templates/admin/cargos.html`
- `/admin/turnos` -> `templates/admin/turnos.html`
- `/admin/disponibilidad` -> `templates/admin/disponibilidad.html`
- `/admin/preferencias` -> `templates/admin/preferencias.html`
- `/admin/requerimientos` -> `templates/admin/requerimientos.html`
- `/admin/horarios` -> `templates/admin/horarios.html`
- `/admin/generador-ia` -> `templates/admin/generador_ia.html`
- `/admin/permisos` -> `templates/admin/permisos.html`
- `/empleado/mi-horario` -> `templates/empleado/mi_horario.html`

## Archivos vigentes

- `templates/auth/login.html`
- `templates/admin/dashboard.html`
- `templates/admin/empleados.html`
- `templates/admin/cargos.html`
- `templates/admin/turnos.html`
- `templates/admin/disponibilidad.html`
- `templates/admin/preferencias.html`
- `templates/admin/requerimientos.html`
- `templates/admin/horarios.html`
- `templates/admin/generador_ia.html`
- `templates/admin/permisos.html`
- `templates/empleado/mi_horario.html`
- `templates/layouts/base_admin.html`
- `templates/layouts/base_employee.html`
- `templates/partials/admin_sidebar.html`
- `templates/partials/admin_header.html`
- `templates/partials/admin_footer.html`
- `templates/partials/employee_sidebar.html`
- `templates/partials/employee_header.html`
- `templates/partials/modal_empleado.html`
- `templates/partials/panels.html`
- `templates/partials/toast.html`
- `static/css/styles.css`
- `static/js/main.js`

## Legacy eliminado

Tras una nueva revisión técnica se eliminaron los archivos legacy porque no
estaban conectados a rutas Flask, templates vigentes, scripts activos ni tests.

Templates eliminados desde `templates/_legacy/`:

- `templates/_legacy/dashboard/`
- `templates/_legacy/empleados/`
- `templates/_legacy/turnos/`
- `templates/_legacy/cargos/`
- `templates/_legacy/horarios/`
- `templates/_legacy/permisos/`
- `templates/_legacy/preferencias/`
- `templates/_legacy/disponibilidades/`
- `templates/_legacy/configuracion/`
- `templates/_legacy/base.html`

Assets eliminados desde `static/_legacy/`:

- `static/_legacy/css/app.css`
- `static/_legacy/css/tailwind.css`
- `static/_legacy/js/app.js`
- `static/_legacy/js/api/client.js`
- `static/_legacy/js/modules/`

## Archivos que no se deben reintroducir sin validar

No recrear como frontend activo sin revisar rutas, includes y dependencias:

- Estructuras equivalentes a `templates/_legacy/`
- Estructuras equivalentes a `static/_legacy/`
- Bundles o exports generados directamente desde Stitch dentro del repositorio

## Resultado de la revision de referencias

- `routes/frontend_routes.py` solo renderiza templates vigentes bajo `templates/auth/`, `templates/admin/` y `templates/empleado/`.
- Los layouts vigentes solo cargan `static/css/styles.css` y `static/js/main.js`.
- Los includes vigentes apuntan a `templates/partials/`.
- No se detectaron imports JS que conecten `static/_legacy/js/modules/` o `static/_legacy/js/api/client.js` con el frontend vigente.
- Las referencias legacy restantes pertenecen a esta documentación histórica de
  limpieza.
