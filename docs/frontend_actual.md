# Frontend actual de OptiShift AI

## Pantallas vigentes

Las pantallas vigentes del MVP académico se sirven desde `routes/frontend_routes.py` y usan los layouts nuevos en `templates/layouts/`.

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
- `/empleado/mi-perfil` -> `templates/empleado/mi_perfil.html`

## Componentes vigentes

- `templates/layouts/base_admin.html`
- `templates/layouts/base_employee.html`
- `templates/partials/admin_sidebar.html`
- `templates/partials/admin_header.html`
- `templates/partials/admin_footer.html`
- `templates/partials/employee_sidebar.html`
- `templates/partials/employee_header.html`
- `templates/partials/employee_footer.html`
- `templates/partials/modal_empleado.html`
- `templates/partials/panels.html`
- `templates/partials/toast.html`
- `static/css/styles.css`
- `static/js/main.js`

## Legacy aislado

Los templates y assets de versiones anteriores se movieron a carpetas `_legacy` para mantener trazabilidad sin mezclarlos con el frontend vigente:

- `templates/_legacy/`
- `static/_legacy/`

No deben usarse para nuevas pantallas ni como fuente de verdad del frontend actual. Si una funcionalidad necesita recuperarlos, primero debe revalidarse contra las rutas vigentes y documentarse el cambio.

## Interacciones mock

Estas interacciones son simuladas en frontend y no persisten en base de datos:

- Login con carga y redirección visual.
- Crear, editar, activar y desactivar empleados, incluyendo celular y credenciales de acceso visuales.
- Buscar y filtrar empleados de forma visual por cargo, estado y horas contratadas.
- Crear o editar cargos, turnos, disponibilidad, preferencias y requerimientos.
- Ver paneles laterales de detalle para empleados, cargos, turnos, asignaciones y turnos del Dashboard.
- Resolver conflictos con sugerencias IA en Dashboard y Horarios.
- Generar propuesta IA desde un único botón dentro del bloque de parámetros y mostrar métricas simuladas.
- Guardar horario o descartar borrador con confirmación visual.
- Aprobar o rechazar permisos.
- Dropdown de notificaciones.
- Navegación móvil del portal empleado mediante sidebar.
- Consulta visual de horario y resumen personal del empleado.
- Consulta visual de perfil laboral, datos de acceso y estado activo.
- Cambio de contraseña mock desde Mi perfil con toast de confirmación.

## Ajustes de flujo vigentes

- El menú administrador sigue el flujo: Dashboard, Empleados, Cargos, Turnos, Disponibilidad, Preferencias, Requerimientos, Permisos, Generador IA y Horarios.
- Dashboard queda como resumen operativo: no crea empleados, no abre el Generador IA y no edita turnos desde la tabla.
- Empleados incluye barra de búsqueda, filtros mock, celular en tabla, credenciales visuales y detalle extendido.
- Cargos y Turnos muestran detalle en panel lateral y cargan datos mock correctos al editar.
- Disponibilidad y Preferencias usan su formulario principal para registro y edición, con opción de cancelar edición.
- Generador IA conserva un solo botón "Generar propuesta" dentro del formulario de parámetros.
- Horarios prioriza resolver conflictos del borrador, muestra lista de conflictos detectados y conserva "Guardar horario" como acción principal.
- Requerimientos no fue modificado salvo por la navegación global compartida.
- Portal empleado mantiene el flujo mínimo: Mi horario, Mi perfil y Cerrar sesión.

Todo lo anterior permanece como mock visual académico. No hay llamadas a APIs reales ni persistencia de estos cambios visuales.

El backend ya expone el catálogo `/api/areas` y los campos `id_area` /
`area_nombre` para alinear empleados, requerimientos y asignaciones con las
áreas mostradas por el frontend. La conexión del frontend sigue pendiente y
los valores visibles permanecen mock.

## Pendiente para conectar con API real

- Conectar login a `/api/auth/login` y manejar sesión real.
- Reemplazar datos hardcodeados por respuestas de las APIs existentes.
- Implementar formularios POST/PUT/PATCH para empleados, áreas, cargos, turnos, disponibilidad, preferencias, requerimientos, horarios y permisos.
- Sincronizar estados visuales con respuestas reales del backend.
- Validar errores de formulario y mostrar mensajes de API en toast o banners.
- Añadir control de roles para separar administrador y empleado.
- Añadir pruebas de integración de rutas web y flujos principales.
