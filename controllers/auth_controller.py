from flask_login import login_user, logout_user, current_user

from services.auth_service import AuthService
from utils.response import success_response, error_response


class AuthController:
    @staticmethod
    def register(username: str, email: str, password: str):
        """Controlador para registro de nuevo usuario."""
        usuario, error = AuthService.register_user(username, email, password)

        if error:
            return error_response(error, "REGISTRATION_ERROR", 400)

        login_user(usuario, remember=False)
        return success_response(
            f"Bienvenido {usuario.nombre_usuario}",
            {"id_usuario": usuario.id_usuario, "nombre_usuario": usuario.nombre_usuario},
            201,
        )

    @staticmethod
    def login(username: str, password: str, remember_me: bool = False):
        """Controlador para login de usuario."""
        usuario, error = AuthService.login_user(username, password)

        if error:
            return error_response(error, "LOGIN_ERROR", 401)

        login_user(usuario, remember=remember_me)
        return success_response(
            f"Bienvenido nuevamente {usuario.nombre_usuario}",
            {
                "id_usuario": usuario.id_usuario,
                "nombre_usuario": usuario.nombre_usuario,
                "correo": usuario.correo,
                "rol": usuario.rol.nombre if usuario.rol else None,
            },
        )

    @staticmethod
    def logout():
        """Controlador para logout de usuario."""
        logout_user()
        return success_response("Sesión cerrada correctamente")

    @staticmethod
    def get_current_user_info():
        """Obtener información del usuario actual."""
        return success_response(
            "Usuario obtenido correctamente",
            {
                "id_usuario": current_user.id_usuario,
                "nombre_usuario": current_user.nombre_usuario,
                "correo": current_user.correo,
                "rol": current_user.rol.nombre if current_user.rol else None,
                "activo": current_user.activo,
                "ultimo_login": current_user.ultimo_login.isoformat() if current_user.ultimo_login else None,
            },
        )

    @staticmethod
    def get_profile():
        """Obtener perfil del usuario actual."""
        return success_response(
            "Perfil obtenido correctamente",
            {
                "id_usuario": current_user.id_usuario,
                "nombre_usuario": current_user.nombre_usuario,
                "correo": current_user.correo,
                "rol": current_user.rol.nombre if current_user.rol else None,
                "activo": current_user.activo,
                "ultimo_login": current_user.ultimo_login.isoformat() if current_user.ultimo_login else None,
            },
        )
