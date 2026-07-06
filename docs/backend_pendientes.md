# Backend pendientes

## Estado conectado del MVP

- Login real con Flask-Login y redirección por rol desde frontend.
- Catálogos base conectados: áreas, cargos, turnos, empleados, disponibilidad, preferencias y requerimientos.
- Alta completa de empleado con usuario asociado en `/api/empleados/registrar-completo`.
- Dashboard conectado a `/api/dashboard/resumen`.
- Permisos conectados para listar, crear por API, aprobar y rechazar.
- Generador IA oficial conectado mediante `/api/ia/generar-horario`.
- Horarios reales consultables por `/api/horarios/<id>` y publicables al estado `APROBADO`.
- Portal empleado conectado a `/api/empleado/mi-horario`, `/api/empleado/mi-perfil` y `/api/empleado/cambiar-password`.
- El portal empleado solo muestra horarios `APROBADO`; no usa fallback a otro empleado ni datos de muestra.

## Pendientes reales

- Mantener `/api/generador-ia/generar-borrador` solo como compatibilidad legacy; el flujo principal actual usa `/api/ia/generar-horario`.
- Mantener `/api/horarios/generar` como compatibilidad legacy mientras existan tests y flujos internos que lo cubren.
- Implementar cálculo avanzado de conflictos: descanso mínimo, turnos consecutivos, exceso de horas y preferencias incumplidas.
- Implementar cálculo formal de cobertura por fecha, área, cargo y turno.
- Crear modal o pantalla de creación de permisos en frontend sin romper el diseño actual.
- Añadir control de acceso por rol en rutas frontend Jinja.
- Añadir tests automatizados para los endpoints nuevos de dashboard, permisos, generador IA, portal empleado y borrador actual.
- Ampliar `PreferenciaTurno` si se necesita registrar preferencias por día o días libres preferidos; el modelo actual solo permite preferir o evitar un turno.

## Pendientes de integración

- Borrador actual: si no existen `horario_detalles`, arma asignaciones temporales con empleados/turnos/áreas reales.
- Resolución de conflictos: todavía requiere persistencia formal.
- Portal empleado: si el usuario autenticado no tiene empleado asociado, responde `EMPLEADO_PROFILE_NOT_FOUND`.
