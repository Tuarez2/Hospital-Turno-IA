from flask import Blueprint
from flask_login import login_required

from controllers.auth_controller import AuthController
from middleware.auth import active_user_required
from utils.request_helpers import parse_json_body
from utils.response import error_response

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.route("/register", methods=["POST"])
def register():
    """Registrar nuevo usuario (rol por defecto asignado automáticamente)."""
    try:
        data, error = parse_json_body()
        if error:
            return error

        username = data.get("username", "").strip()
        email = data.get("email", "").strip()
        password = data.get("password", "")

        if not username or not email or not password:
            return error_response("Usuario, correo y contraseña son requeridos", "MISSING_FIELDS", 400)

        return AuthController.register(username, email, password)

    except Exception:
        return error_response("Error en el servidor", "INTERNAL_ERROR", 500)


@auth_bp.route("/login", methods=["POST"])
def login():
    """Autenticar usuario."""
    try:
        data, error = parse_json_body()
        if error:
            return error

        username = data.get("username", "").strip()
        password = data.get("password", "")
        remember_me = data.get("remember_me", False)

        if not username or not password:
            return error_response("Usuario y contraseña son requeridos", "MISSING_FIELDS", 400)

        return AuthController.login(username, password, remember_me)

    except Exception:
        return error_response("Error en el servidor", "INTERNAL_ERROR", 500)


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    """Cerrar sesión de usuario."""
    try:
        return AuthController.logout()
    except Exception:
        return error_response("Error en el servidor", "INTERNAL_ERROR", 500)


@auth_bp.route("/me", methods=["GET"])
@login_required
def get_current_user():
    """Obtener información del usuario autenticado."""
    try:
        return AuthController.get_current_user_info()
    except Exception:
        return error_response("Error en el servidor", "INTERNAL_ERROR", 500)


@auth_bp.route("/profile", methods=["GET"])
@login_required
@active_user_required
def profile():
    """Obtener perfil del usuario autenticado."""
    try:
        return AuthController.get_profile()
    except Exception:
        return error_response("Error en el servidor", "INTERNAL_ERROR", 500)
