# Backend pendientes

## Estado conectado del MVP

- Login real con Flask-Login y redirección por rol desde frontend.
- Catálogos base conectados: áreas, cargos, turnos, empleados, disponibilidad, preferencias y requerimientos.
- Alta completa de empleado con usuario asociado en `/api/empleados/registrar-completo`.
- Dashboard conectado a `/api/dashboard/resumen`.
- Permisos conectados para listar, crear por API, aprobar y rechazar.
- Generador IA conectado a datos reales mediante `/api/generador-ia/datos-base`.
- Horarios conectados a borrador actual mediante `/api/horarios/borrador-actual`.
- Portal empleado conectado a `/api/empleado/mi-horario` y `/api/empleado/mi-perfil`.

## Pendientes reales

- Mantener `/api/generador-ia/generar-borrador` solo como compatibilidad legacy; el flujo principal actual usa `/api/ia/generar-horario`.
- Persistir detalles reales al generar borradores desde el Generador IA inicial.
- Implementar cálculo avanzado de conflictos: descanso mínimo, turnos consecutivos, exceso de horas y preferencias incumplidas.
- Implementar cálculo formal de cobertura por fecha, área, cargo y turno.
- Añadir edición/aprobación completa de horarios desde la vista semanal.
- Crear modal o pantalla de creación de permisos en frontend sin romper el diseño actual.
- Implementar cambio real de contraseña del empleado.
- Añadir control de acceso por rol en rutas frontend Jinja.
- Añadir tests automatizados para los endpoints nuevos de dashboard, permisos, generador IA, portal empleado y borrador actual.
- Ampliar `PreferenciaTurno` si se necesita registrar preferencias por día o días libres preferidos; el modelo actual solo permite preferir o evitar un turno.

## Pendientes de integración

- Borrador actual: si no existen `horario_detalles`, arma asignaciones temporales con empleados/turnos/áreas reales.
- Resolución de conflictos: todavía requiere persistencia formal.
- Portal empleado: si el usuario autenticado no tiene empleado asociado, responde `EMPLEADO_PROFILE_NOT_FOUND`.
