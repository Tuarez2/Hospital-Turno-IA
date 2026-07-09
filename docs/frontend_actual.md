# Frontend actual de OptiShift AI

## Auditoría inicial

Rama de trabajo: `desarrollo`.

### Endpoints existentes antes de la conexión

- Auth: `/api/auth/login`, `/api/auth/logout`, `/api/auth/me`, `/api/auth/profile`. `/api/auth/register` existe sólo para responder que el registro público está deshabilitado.
- Usuarios: `/api/usuarios`, `/api/usuarios/<id>`, activación/desactivación y reset de contraseña, sólo para `Administrador`.
- Roles: `/api/roles` como catálogo protegido.
- Áreas: `/api/areas`, `/api/areas/<id>`, `/api/areas/<id>/activar`, `/api/areas/<id>/desactivar`.
- Cargos: `/api/cargos`, `/api/cargos/<id>`, `/api/cargos/<id>/estado`, `/api/cargos/<id>/desactivar`.
- Empleados: `/api/empleados`, `/api/empleados/<id>`, `/api/empleados/<id>/estado`, `/api/empleados/<id>/desactivar`.
- Turnos: `/api/turnos`, `/api/turnos/<id>`, `/api/turnos/<id>/desactivar`.
- Disponibilidades: `/api/disponibilidades`, `/api/disponibilidades/<id>`.
- Requerimientos: `/api/requerimientos`, `/api/requerimientos/<id>`, `/api/requerimientos/<id>/desactivar`.
- Preferencias: `/api/preferencias-turno`, `/api/preferencias-turno/<id>`, `/api/preferencias-turno/<id>/desactivar`.
- Horarios: `/api/ia/generar-horario`, `/api/horarios`, `/api/horarios/<id>`, `/api/horarios/<id>/detalles`.

### Modelos existentes

`Rol`, `Usuario`, `Area`, `Cargo`, `Empleado`, `Turno`, `Disponibilidad`, `PreferenciaTurno`, `RequerimientoTurno`, `Horario`, `HorarioDetalle`, `GeneracionIA`, `SolicitudPermiso`, `Configuracion`.

### Servicios y controladores existentes

Existían servicios/controladores para auth, áreas, cargos, empleados, turnos, disponibilidades, preferencias, requerimientos, horarios y algoritmo. Faltaban servicios/controladores específicos para permisos, dashboard, portal empleado y generador IA.

### Rutas frontend vigentes

`/login`, `/admin/dashboard`, `/admin/empleados`, `/admin/cargos`, `/admin/turnos`, `/admin/disponibilidad`, `/admin/preferencias`, `/admin/requerimientos`, `/admin/horarios`, `/admin/generador-ia`, `/admin/permisos`, `/empleado/mi-horario`, `/empleado/mi-perfil`, `/empleado/mis-permisos`.

### Formularios listos para conectar

Login, empleados, cargos, turnos, disponibilidad, preferencias, requerimientos y generador IA. Permisos no tenía modal/formulario de creación en la pantalla nueva; se conectó listado y aprobación/rechazo.

## Cliente API frontend

Se creó `static/js/api.js` con `apiGet`, `apiPost`, `apiPut`, `apiPatch` y `apiDelete`.

El cliente usa sesión Flask-Login mediante cookies (`credentials: "same-origin"`), maneja JSON, errores HTTP y muestra errores por toast.

## Pantallas conectadas

- `/login`: llama `/api/auth/login` solo con correo electrónico, muestra loader, mensaje de error, botón de mostrar/ocultar contraseña y redirige por rol.
- `/admin/dashboard`: consume `/api/dashboard/resumen`; el detalle de turno abre panel lateral y la resolución formal de conflictos queda identificada como pendiente manual.
- `/admin/usuarios`: pantalla secundaria conservada por URL para administración. Ya no aparece en el menú lateral porque la gestión de acceso se realiza principalmente desde Empleados.
- `/admin/cargos`: lista, crea, edita y cambia estado de cargos con API real. La misma pantalla incluye pestaña/sección para CRUD de áreas hospitalarias.
- `/admin/turnos`: lista, crea, edita y cambia estado con API real.
- `/admin/empleados`: lista, busca, filtra, crea usuario + empleado con `/api/empleados/registrar-completo`, edita datos, cambia estado del empleado, activa/desactiva acceso asociado y permite resetear contraseña del usuario asociado.
- `/admin/disponibilidad`: lista, crea, edita y elimina disponibilidad.
- `/admin/preferencias`: lista, crea, edita, activa y desactiva preferencias usando `/api/preferencias-turno`; la edición usa PUT sobre el registro existente.
- `/admin/requerimientos`: lista, crea, edita, activa/desactiva y valida plantillas globales de cobertura como restricciones duras. Ya no pide fecha obligatoria.
- `/admin/permisos`: lista permisos, aprueba/rechaza y permite registrar solicitud manual desde modal.
- `/admin/generador-ia`: visible como “Generar horarios”; genera preview con `/api/ia/generar-horario` y `guardar_resultado=false`; guarda borrador sin regenerar mediante `/api/ia/guardar-borrador`.
- `/admin/horarios`: sin `id_horario` carga un listado real desde `GET /api/horarios?activo=all`, con estado, rango, asignaciones y acción “Ver detalle”.
- `/admin/horarios?id_horario=<ID>`: abre el detalle real por ID, muestra encabezado de área/semana/estado y agrupa asignaciones por día, turno y cargo.
- `/empleado/mi-horario`: consume `/api/empleado/mi-horario` y solo muestra horarios `APROBADO`; si no existen, muestra “Aún no tienes horarios publicados.”.
- `/empleado/mi-perfil`: consume `/api/empleado/mi-perfil` y permite cambio real de contraseña con validación de contraseña actual.
- `/empleado/mis-permisos`: lista solicitudes propias y crea solicitudes pendientes.

## Selects dinámicos

Los selects de cargos, áreas, empleados y turnos se alimentan desde `/api/cargos`, `/api/areas`, `/api/empleados` y `/api/turnos`.

## Pendientes de integración

- `/api/generador-ia/generar-borrador` queda como compatibilidad; el flujo principal actual usa `/api/ia/generar-horario`.
- `/api/horarios/borrador-actual`: compatibilidad; ya no es la carga principal de `/admin/horarios`.
- Resolver conflicto en dashboard/horarios no persiste una resolución: queda como revisión manual pendiente.
- `POST /api/horarios/generar` se conserva como endpoint de compatibilidad cubierto por tests; el flujo principal usa `/api/ia/generar-horario`.

## Correcciones de interfaz globales

- Los textareas tienen `resize: none`, altura controlada y scroll interno.
- Las tablas usan separación entre filas, hover suave y badges de estado.
- Los toasts evitan mensajes genéricos y usan textos de acción específicos.
- El sidebar admin usa logo arriba, navegación central con scroll y bloque inferior visible con logout e indicador IA.

## Manejo de errores y vacíos

Las pantallas conectadas muestran toast si falla una carga o acción. Las tablas/listas renderizan “No hay registros disponibles” cuando la respuesta viene vacía.
