from flask_login import login_user, logout_user, current_user
from services.auth_service import AuthService
from utils.demo_context import demo_week_payload, is_demo_user
from utils.response import success_response, error_response


class AuthController:
    @staticmethod
    def register(username: str, email: str, password: str, id_rol: int = None):
        """Controlador para registro de nuevo usuario"""
        usuario, error = AuthService.register_user(username, email, password, id_rol)

        if error:
            return error_response(error, "REGISTRATION_ERROR", 400)

        login_user(usuario, remember=False)
        return success_response(
            f"Bienvenido {usuario.nombre_usuario}",
            {"id_usuario": usuario.id_usuario, "nombre_usuario": usuario.nombre_usuario},
            201
        )

    @staticmethod
    def login(email: str, password: str, remember_me: bool = False):
        """Controlador para login de usuario"""
        usuario, error = AuthService.login_user(email, password)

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
                "modo_demo": is_demo_user(usuario),
                "semana_sugerida_demo": (
                    demo_week_payload() if is_demo_user(usuario) else None
                ),
            }
        )

    @staticmethod
    def logout():
        """Controlador para logout de usuario"""
        logout_user()
        return success_response("Sesión cerrada correctamente")

    @staticmethod
    def get_current_user_info():
        """Obtener información del usuario actual"""
        if not current_user.is_authenticated:
            return error_response("Usuario no autenticado", "NOT_AUTHENTICATED", 401)

        return success_response(
            "Usuario obtenido correctamente",
            {
                "id_usuario": current_user.id_usuario,
                "nombre_usuario": current_user.nombre_usuario,
                "correo": current_user.correo,
                "rol": current_user.rol.nombre if current_user.rol else None,
                "activo": current_user.activo,
                "ultimo_login": current_user.ultimo_login.isoformat() if current_user.ultimo_login else None,
                "modo_demo": is_demo_user(current_user),
                "semana_sugerida_demo": (
                    demo_week_payload() if is_demo_user(current_user) else None
                ),
            }
        )
