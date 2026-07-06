from flask import Blueprint
from flask_login import current_user, login_required

from controllers.auth_controller import AuthController
from middleware.auth import active_user_required
from utils.request_helpers import parse_json_body
from utils.response import error_response


auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


def _json_object_body(allowed_fields):
    data, error = parse_json_body()
    if error:
        return None, error
    if not isinstance(data, dict):
        return None, error_response(
            "El cuerpo de la solicitud debe ser un objeto JSON",
            "BAD_REQUEST",
            400,
        )
    unknown_fields = set(data) - set(allowed_fields)
    if unknown_fields:
        return None, error_response(
            "Campos no permitidos: " + ", ".join(sorted(unknown_fields)),
            "INVALID_FIELDS",
            400,
        )
    return data, None


@auth_bp.route("/register", methods=["POST"])
def register():
    """Registra un usuario con el rol público predeterminado Empleado."""

    data, error = _json_object_body({"username", "email", "password"})
    if error:
        return error

    username = data.get("username", "").strip()
    email = data.get("email", "").strip()
    password = data.get("password", "").strip()
    if not username or not email or not password:
        return error_response(
            "Usuario, correo y contraseña son requeridos",
            "MISSING_FIELDS",
            400,
        )
    return AuthController.register(username, email, password)


@auth_bp.route("/login", methods=["POST"])
def login():
    """Autentica un usuario y crea su sesión."""

    data, error = _json_object_body({"email", "password", "remember_me"})
    if error:
        return error

    email = data.get("email", "").strip()
    password = data.get("password", "").strip()
    remember_me = data.get("remember_me", False)
    if not email or not password:
        return error_response(
            "Correo electrónico y contraseña son requeridos",
            "MISSING_FIELDS",
            400,
        )
    if not isinstance(remember_me, bool):
        return error_response(
            "remember_me debe ser booleano", "INVALID_REMEMBER_ME", 400
        )
    return AuthController.login(email, password, remember_me)


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    """Cierra la sesión autenticada."""

    return AuthController.logout()


@auth_bp.route("/me", methods=["GET"])
@login_required
def get_current_user():
    """Retorna la identidad de la sesión autenticada."""

    return AuthController.get_current_user_info()


@auth_bp.route("/profile", methods=["GET"])
@login_required
@active_user_required
def profile():
    """Retorna el perfil JSON del usuario activo."""

    return {
        "id_usuario": current_user.id_usuario,
        "nombre_usuario": current_user.nombre_usuario,
        "correo": current_user.correo,
        "rol": current_user.rol.nombre if current_user.rol else None,
        "activo": current_user.activo,
        "ultimo_login": (
            current_user.ultimo_login.isoformat()
            if current_user.ultimo_login
            else None
        ),
    }
