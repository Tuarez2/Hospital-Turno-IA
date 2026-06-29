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

- Reemplazar `/api/generador-ia/generar-borrador` por una integración directa con el algoritmo real o con una etapa de previsualización del algoritmo genético.
- Persistir detalles reales al generar borradores desde el Generador IA inicial.
- Implementar cálculo avanzado de conflictos: descanso mínimo, turnos consecutivos, exceso de horas y preferencias incumplidas.
- Implementar cálculo formal de cobertura por fecha, área, cargo y turno.
- Añadir edición/aprobación completa de horarios desde la vista semanal.
- Crear modal o pantalla de creación de permisos en frontend sin romper el diseño actual.
- Implementar cambio real de contraseña del empleado.
- Añadir control de acceso por rol en rutas frontend Jinja.
- Añadir tests automatizados para los endpoints nuevos de dashboard, permisos, generador IA, portal empleado y borrador actual.
- Ampliar `PreferenciaTurno` si se necesita registrar preferencias por día o días libres preferidos; el modelo actual solo permite preferir o evitar un turno.

## Mocks controlados

- Generación IA inicial: usa datos reales para conteos y crea/reutiliza un horario BORRADOR, pero las métricas son iniciales.
- Borrador actual: si no existen `horario_detalles`, arma asignaciones temporales con empleados/turnos/áreas reales.
- Portal empleado: si el usuario autenticado no tiene empleado asociado, usa el primer empleado activo con `mock_controlado: true`.
