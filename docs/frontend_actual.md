# Frontend actual de OptiShift AI

## Auditoría inicial

Rama de trabajo: `desarrollo`.

### Endpoints existentes antes de la conexión

- Auth: `/api/auth/register`, `/api/auth/login`, `/api/auth/logout`, `/api/auth/me`, `/api/auth/profile`.
- Áreas: `/api/areas`, `/api/areas/<id>`, `/api/areas/<id>/activar`, `/api/areas/<id>/desactivar`.
- Cargos: `/api/cargos`, `/api/cargos/<id>`, `/api/cargos/<id>/estado`, `/api/cargos/<id>/desactivar`.
- Empleados: `/api/empleados`, `/api/empleados/<id>`, `/api/empleados/<id>/estado`, `/api/empleados/<id>/desactivar`.
- Turnos: `/api/turnos`, `/api/turnos/<id>`, `/api/turnos/<id>/desactivar`.
- Disponibilidades: `/api/disponibilidades`, `/api/disponibilidades/<id>`.
- Requerimientos: `/api/requerimientos`, `/api/requerimientos/<id>`, `/api/requerimientos/<id>/desactivar`.
- Preferencias: `/api/preferencias-turno`, `/api/preferencias-turno/<id>`, `/api/preferencias-turno/<id>/desactivar`.
- Horarios: `/api/horarios`, `/api/horarios/generar`, `/api/horarios/<id>`, `/api/horarios/<id>/detalles`.

### Modelos existentes

`Rol`, `Usuario`, `Area`, `Cargo`, `Empleado`, `Turno`, `Disponibilidad`, `PreferenciaTurno`, `RequerimientoTurno`, `Horario`, `HorarioDetalle`, `GeneracionIA`, `SolicitudPermiso`, `Configuracion`.

### Servicios y controladores existentes

Existían servicios/controladores para auth, áreas, cargos, empleados, turnos, disponibilidades, preferencias, requerimientos, horarios y algoritmo. Faltaban servicios/controladores específicos para permisos, dashboard, portal empleado y generador IA mock controlado.

### Rutas frontend vigentes

`/login`, `/admin/dashboard`, `/admin/empleados`, `/admin/cargos`, `/admin/turnos`, `/admin/disponibilidad`, `/admin/preferencias`, `/admin/requerimientos`, `/admin/horarios`, `/admin/generador-ia`, `/admin/permisos`, `/empleado/mi-horario`, `/empleado/mi-perfil`.

### Formularios listos para conectar

Login, empleados, cargos, turnos, disponibilidad, preferencias, requerimientos y generador IA. Permisos no tenía modal/formulario de creación en la pantalla nueva; se conectó listado y aprobación/rechazo.

## Cliente API frontend

Se creó `static/js/api.js` con `apiGet`, `apiPost`, `apiPut`, `apiPatch` y `apiDelete`.

El cliente usa sesión Flask-Login mediante cookies (`credentials: "same-origin"`), maneja JSON, errores HTTP y muestra errores por toast.

## Pantallas conectadas

- `/login`: llama `/api/auth/login`, muestra loader, error visual y redirige por rol.
- `/admin/dashboard`: consume `/api/dashboard/resumen`.
- `/admin/cargos`: lista, crea, edita y cambia estado con API real.
- `/admin/turnos`: lista, crea, edita y cambia estado con API real.
- `/admin/empleados`: lista, crea usuario + empleado con `/api/empleados/registrar-completo`, edita datos y cambia estado.
- `/admin/disponibilidad`: lista, crea, edita y elimina disponibilidad.
- `/admin/preferencias`: lista, crea, edita y desactiva preferencias usando `/api/preferencias-turno`.
- `/admin/requerimientos`: lista, crea, edita y desactiva requerimientos.
- `/admin/permisos`: lista permisos y aprueba/rechaza.
- `/admin/generador-ia`: carga datos base reales y genera borrador simulado controlado.
- `/admin/horarios`: carga borrador actual, guarda y descarta borrador.
- `/empleado/mi-horario`: consume `/api/empleado/mi-horario`.
- `/empleado/mi-perfil`: consume `/api/empleado/mi-perfil`.

## Selects dinámicos

Los selects de cargos, áreas, empleados y turnos se alimentan desde `/api/cargos`, `/api/areas`, `/api/empleados` y `/api/turnos`.

## Mocks controlados que permanecen

- Algoritmo IA de `/api/generador-ia/generar-borrador`: devuelve métricas iniciales y crea/reutiliza un horario BORRADOR, pero no ejecuta optimización real.
- `/api/horarios/borrador-actual`: si no hay detalles persistidos, arma una vista semanal simulada con empleados, turnos y áreas reales.
- Resolver conflicto sigue siendo interacción visual en dashboard/horarios.
- Crear nueva solicitud de permiso desde la pantalla admin queda pendiente porque no existía formulario visual sin rediseñar.
- Cambio de contraseña en Mi perfil sigue visual.

## Manejo de errores y vacíos

Las pantallas conectadas muestran toast si falla una carga o acción. Las tablas/listas renderizan “No hay registros disponibles” cuando la respuesta viene vacía.
