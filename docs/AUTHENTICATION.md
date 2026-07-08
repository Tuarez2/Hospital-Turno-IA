# Autenticación - OptiShift AI

OptiShift AI usa sesiones con Flask-Login, contraseña hasheada con Werkzeug y
control de acceso basado en roles. El acceso al sistema se realiza por correo
electrónico y contraseña.

## Roles base

Los roles mínimos del sistema son:

- Administrador
- Planificador
- Empleado

Estos roles se crean o reactivan desde `scripts/create_admin.py` y
`scripts/seed_initial_data.py` cuando faltan. En el MVP se tratan como catálogo
base protegido: pueden consultarse por API, pero no se editan libremente desde
la interfaz para no romper permisos.

## Administrador local

Para entornos locales/académicos, el administrador oficial se crea o actualiza
con:

```bash
python scripts/create_admin.py
```

Credenciales locales:

```text
Correo: admin@optishift.local
Contraseña: Admin123!
```

La contraseña se guarda en `usuarios.password_hash`; nunca se almacena en texto
plano. Estas credenciales no dependen de variables de entorno.

## Login

Endpoint:

```text
POST /api/auth/login
```

El identificador de acceso es `email`; no se acepta `username` en el login.

```json
{
  "email": "admin@optishift.local",
  "password": "Admin123!",
  "remember_me": false
}
```

`remember_me` debe ser booleano. El endpoint requiere
`Content-Type: application/json` y rechaza campos desconocidos.

## Registro público

Endpoint:

```text
POST /api/auth/register
```

El registro público está deshabilitado. En un sistema hospitalario no se deben
crear cuentas `Empleado` sin ficha laboral asociada. Si alguien llama este
endpoint directamente, recibe `403 PUBLIC_REGISTRATION_DISABLED`.

```json
{
  "success": false,
  "error_code": "PUBLIC_REGISTRATION_DISABLED"
}
```

La creación de acceso se realiza desde:

- `POST /api/empleados/registrar-completo`, que crea usuario con rol `Empleado`
  y ficha `Empleado` en la misma transacción.
- `POST /api/usuarios`, disponible sólo para `Administrador`, para cuentas
  administrativas o de planificación. No crea usuarios con rol `Empleado`; ese
  rol debe nacer desde el registro completo de empleados.

## Usuarios y roles

Endpoints protegidos:

```text
GET /api/roles
GET /api/usuarios
GET /api/usuarios/<id>
POST /api/usuarios
PUT /api/usuarios/<id>
PATCH /api/usuarios/<id>/activar
PATCH /api/usuarios/<id>/desactivar
PATCH /api/usuarios/<id>/reset-password
```

`GET /api/roles` requiere `Administrador` o `Planificador`. Los endpoints de
`/api/usuarios` requieren `Administrador`. Las respuestas de usuario no exponen
`password_hash`. No existe eliminación física de usuarios; se usa activación o
desactivación. Al desactivar un empleado, también se desactiva su usuario
asociado si no tiene rol `Administrador`.

## Sesión actual y cierre

```text
GET /api/auth/me
POST /api/auth/logout
```

Ambos requieren una sesión autenticada. La respuesta de `/me` incluye
identificador, nombre de usuario interno, correo, rol, estado activo y último
login.

## Uso de roles en código

Los roles reales deben usarse con sus nombres canónicos:

```python
from middleware.auth import role_required

@role_required(["Administrador", "Planificador"])
def vista_planificacion():
    ...
```

## Configuración local

Variables mínimas:

```env
SECRET_KEY=clave-secreta-local
MYSQL_HOST=localhost
MYSQL_USER=root
MYSQL_PASSWORD=tu_password
MYSQL_DB=optishift_ai
```

El flujo recomendado para preparar la base es:

```bash
flask db upgrade
python scripts/create_admin.py
python scripts/seed_initial_data.py
```

`scripts/clean_demo_data.py` es opcional y sirve para retirar registros
simulados antiguos antes de cargar datos académicos ficticios.

## Seguridad implementada

- Contraseñas hasheadas.
- Validación de correo, usuario y complejidad de contraseña.
- Sesiones con cookies HttpOnly y SameSite.
- Validación de usuario activo.
- Roles base del sistema.

## Pendientes recomendados

- Rate limiting para intentos de login.
- Recuperación de contraseña.
- Auditoría ampliada de accesos.
- Endurecimiento de cookies para HTTPS en producción.
