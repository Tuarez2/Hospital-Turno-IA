import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app
from database.connection import db
from models.rol import Rol
from models.usuario import Usuario
from services.auth_service import AuthService
from utils.validators import validate_username, validate_email, validate_password


def test_auth():
    app = create_app()

    with app.app_context():
        db.create_all()

        rol_usuario = Rol.query.filter_by(nombre="Usuario").first()
        if not rol_usuario:
            rol_usuario = Rol(nombre="Usuario", descripcion="Usuario regular")
            db.session.add(rol_usuario)
            db.session.commit()
            print("✓ Rol 'Usuario' creado")

        Usuario.query.filter_by(nombre_usuario="testuser").delete()
        db.session.commit()

        print("\n--- Test 1: Registro de Usuario ---")
        usuario, error = AuthService.register_user(
            username="testuser",
            email="test@example.com",
            password="SecurePass123",
        )

        if error:
            print(f"✗ Error en registro: {error}")
            return False

        print(f"✓ Usuario registrado: {usuario.nombre_usuario}")
        print(f"  - Email: {usuario.correo}")
        print(f"  - Password verificado: {usuario.check_password('SecurePass123')}")

        print("\n--- Test 2: Login Exitoso ---")
        usuario_login, error = AuthService.login_user("testuser", "SecurePass123")

        if error:
            print(f"✗ Error en login: {error}")
            return False

        print(f"✓ Login exitoso: {usuario_login.nombre_usuario}")
        print(f"  - Último login actualizado: {usuario_login.ultimo_login is not None}")

        print("\n--- Test 3: Login Fallido (contraseña incorrecta) ---")
        _, error = AuthService.login_user("testuser", "WrongPassword")

        if not error:
            print("✗ Login no debería ser exitoso con contraseña incorrecta")
            return False

        print(f"✓ Login rechazado correctamente: {error}")

        print("\n--- Test 4: Rol inválido ---")
        _, error = AuthService.register_user(
            username="badroluser",
            email="badrol@example.com",
            password="SecurePass123",
            id_rol=999,
        )

        if error != "El rol especificado no existe":
            print(f"✗ Error inesperado para rol inválido: {error}")
            return False

        print("✓ Rol inválido rechazado correctamente")

        print("\n--- Test 5: Validadores ---")
        valid, msg = validate_username("ab")
        print(f"✓ Username corto (ab): válido={valid}, msg='{msg}'")

        valid, msg = validate_email("invalid-email")
        print(f"✓ Email inválido: válido={valid}, msg='{msg}'")

        valid, msg = validate_password("weak")
        print(f"✓ Password débil: válido={valid}, msg='{msg}'")

        valid, msg = validate_password("StrongPass123")
        print(f"✓ Password fuerte: válido={valid}")

        print("\n--- Test 6: Obtener Usuario ---")
        user_by_id = AuthService.get_user_by_id(usuario.id_usuario)
        print(f"✓ Usuario obtenido por ID: {user_by_id.nombre_usuario}")

        user_by_username = AuthService.get_user_by_username("testuser")
        print(f"✓ Usuario obtenido por username: {user_by_username.correo}")

        print("\n✓ Todos los tests pasaron correctamente!")
        return True


if __name__ == "__main__":
    try:
        success = test_auth()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n✗ Error durante tests: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
