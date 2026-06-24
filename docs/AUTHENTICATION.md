# Sistema de Autenticación - OptiShift_AI

## Descripción General

Se ha implementado un sistema de autenticación basado en sesiones con Flask-Login. El sistema proporciona registro, login, logout y control de acceso basado en roles (RBAC).

## Características Implementadas

### 1. **Registro de Usuarios**
- Validación de nombre de usuario (3-50 caracteres, caracteres alfanuméricos)
- Validación de correo electrónico (formato válido, único)
- Validación de contraseña (mín. 8 caracteres, mayúscula, minúscula, número)
- Encriptación de contraseña con PBKDF2-SHA256
- Asignación automática de rol por defecto

**Endpoint:** `POST /api/auth/register`
```json
{
  "username": "juan_perez",
  "email": "juan@example.com",
  "password": "SecurePass123"
}
```

> El rol se asigna automáticamente como "Empleado". El registro público no
> admite `id_rol`; enviarlo retorna `INVALID_FIELDS` y evita escalamiento de
> privilegios. El nombre histórico "Usuario" solo se acepta internamente como
> compatibilidad con bases anteriores.

### 2. **Login de Usuarios**
- Autenticación con username y contraseña
- Sesión segura con httponly cookies
- Opción "Recuérdame" (persiste hasta 7 días)
- Actualización automática de `ultimo_login`

**Endpoint:** `POST /api/auth/login`
```json
{
  "username": "juan_perez",
  "password": "SecurePass123",
  "remember_me": false
}
```

`remember_me` debe ser booleano. Los endpoints de registro y login requieren
`Content-Type: application/json`, rechazan campos desconocidos y usan `415`
para tipos de contenido no soportados.

### 3. **Logout de Usuarios**
- Limpieza de sesión
- Eliminación de cookies de sesión

**Endpoint:** `POST /api/auth/logout`
Requiere: Usuario autenticado

### 4. **Información de Usuario Actual**
- Obtener datos del usuario autenticado
- Incluye información de rol y último login

**Endpoint:** `GET /api/auth/me`
Requiere: Usuario autenticado

### 5. **Control de Acceso Basado en Roles (RBAC)**
```python
from middleware.auth import role_required

@app.route('/admin/panel')
@role_required(allowed_roles=['Admin', 'Manager'])
def admin_panel():
    return "Panel de administración"
```

### 6. **Validación de Usuario Activo**
```python
from middleware.auth import active_user_required

@app.route('/profile')
@active_user_required
def profile():
    return "Perfil del usuario"
```

## Archivos Creados/Modificados

### Nuevos Archivos
1. **utils/security.py** - Funciones de encriptación de contraseña
2. **utils/response.py** - Respuestas JSON estandarizadas
3. **utils/validators.py** - Validadores de entrada
4. **services/auth_service.py** - Lógica de negocio de autenticación
5. **controllers/auth_controller.py** - Controladores HTTP
6. **middleware/auth.py** - Decoradores de autenticación y RBAC
7. **routes/auth_routes.py** - Rutas/endpoints de autenticación
8. **tests/test_auth.py** - Tests del sistema de autenticación

### Archivos Modificados
1. **config.py** - Añadidas configuraciones de sesión
2. **app.py** - Inicialización de Flask-Login y registro de blueprints
3. **models/usuario.py** - Añadidos métodos de contraseña y UserMixin
4. **requirements.txt** - Actualizado con dependencias

## Modelo de Datos

### Usuario Model
```python
class Usuario(UserMixin, db.Model):
    id_usuario: int (PK)
    nombre_usuario: str (UNIQUE)
    correo: str (UNIQUE)
    password_hash: str (encriptado)
    id_rol: int (FK)
    activo: bool
    ultimo_login: datetime
    fecha_creacion: datetime
    fecha_actualizacion: datetime
    
    # Métodos
    set_password(password)     # Encriptar y guardar contraseña
    check_password(password)   # Verificar contraseña
    get_id()                  # Para Flask-Login
```

## Configuración

### Variables de Entorno (.env)
```
MYSQL_HOST=localhost
MYSQL_USER=root
MYSQL_PASSWORD=tu_password
MYSQL_DB=hospital_turnos_DB
SECRET_KEY=una_clave_secreta_larga_y_aleatoria
```

### Configuración de Sesión (config.py)
```python
PERMANENT_SESSION_LIFETIME = timedelta(hours=24)
SESSION_COOKIE_SECURE = False  # True en producción con HTTPS
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
REMEMBER_COOKIE_DURATION = timedelta(days=7)
```

## Uso en Rutas

### Proteger Rutas con Login
```python
from flask_login import login_required

@app.route('/dashboard')
@login_required
def dashboard():
    return f"Bienvenido {current_user.nombre_usuario}"
```

### Proteger con Rol Específico
```python
from middleware.auth import role_required

@app.route('/admin')
@role_required(['Admin'])
def admin():
    return "Área de administración"
```

### Proteger Usuario Activo
```python
from middleware.auth import active_user_required

@app.route('/perfil')
@active_user_required
def perfil():
    return "Perfil del usuario"
```

### Acceder al Usuario Actual
```python
from flask_login import current_user

@app.route('/mi-info')
@login_required
def mi_info():
    return {
        "id": current_user.id_usuario,
        "username": current_user.nombre_usuario,
        "email": current_user.correo,
        "rol": current_user.rol.nombre
    }
```

## Respuestas JSON

### Respuesta Exitosa
```json
{
  "success": true,
  "message": "Bienvenido juan_perez",
  "data": {
    "id_usuario": 1,
    "nombre_usuario": "juan_perez",
    "correo": "juan@example.com",
    "rol": "Empleado"
  }
}
```

### Respuesta de Error
```json
{
  "success": false,
  "message": "Usuario o contraseña incorrectos",
  "error_code": "LOGIN_ERROR",
  "data": null
}
```

## Tests

Ejecutar tests de autenticación:
```bash
python tests/test_auth.py
```

Tests incluidos:
1. ✓ Registro de usuario
2. ✓ Login exitoso
3. ✓ Login fallido (contraseña incorrecta)
4. ✓ Validadores de entrada
5. ✓ Búsqueda de usuario por ID y username

## Seguridad

### Medidas Implementadas
1. **Encriptación de Contraseña** - PBKDF2-SHA256 (Werkzeug)
2. **Validación de Entrada** - Regex y reglas de negocio
3. **Session Cookies HttpOnly** - Previene XSS
4. **SameSite Cookies** - Previene CSRF
5. **RBAC** - Control de acceso basado en roles
6. **Usuario Activo** - Verifica estado de cuenta
7. **Último Login** - Auditoría

### Recomendaciones para Producción
1. Cambiar `SESSION_COOKIE_SECURE = True` con HTTPS
2. Usar un `SECRET_KEY` más fuerte y complejo
3. Implementar rate limiting en endpoints de login
4. Añadir 2FA (Two-Factor Authentication)
5. Implementar password reset/recovery
6. Usar HTTPS obligatorio
7. Implementar logs de acceso

## Próximas Mejoras Sugeridas

1. **Password Reset** - Endpoint para recuperar contraseña vía email
2. **2FA** - Autenticación de dos factores
3. **Auditoría** - Log de todos los accesos y cambios
4. **Rate Limiting** - Limitar intentos de login
5. **OAuth2** - Integración con Google/Microsoft
6. **Token Refresh** - Si se migra a JWT
7. **Sesiones Múltiples** - Gestionar múltiples sesiones por usuario

## Troubleshooting

### Error: "Usuario no autenticado"
- El usuario no ha iniciado sesión
- La sesión ha expirado (24 horas por defecto)
- Las cookies se han borrado

**Solución:** Hacer login de nuevo

### Error: "No tiene permiso para acceder a este recurso"
- El usuario no tiene el rol requerido

**Solución:** Usar cuenta con rol adecuado

### Error: "La cuenta está desactivada"
- El usuario fue desactivado (activo=False)

**Solución:** Contactar con administrador
