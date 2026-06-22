from flask import Blueprint, request, jsonify, render_template, redirect, url_for, flash
from flask_login import login_required, current_user, logout_user
from controllers.auth_controller import AuthController
from middleware.auth import role_required, active_user_required
from utils.response import error_response

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


@auth_bp.route("/register", methods=["POST"])
def register():
    """Registrar nuevo usuario"""
    try:
        data = request.get_json()

        if not data:
            return error_response("El cuerpo de la solicitud no puede estar vacío", "BAD_REQUEST", 400)

        username = data.get("username", "").strip()
        email = data.get("email", "").strip()
        password = data.get("password", "").strip()
        id_rol = data.get("id_rol")

        if not username or not email or not password:
            return error_response("Usuario, correo y contraseña son requeridos", "MISSING_FIELDS", 400)

        return AuthController.register(username, email, password, id_rol)

    except Exception as e:
        return error_response(f"Error en el servidor: {str(e)}", "INTERNAL_ERROR", 500)


@auth_bp.route("/login", methods=["POST"])
def login():
    """Autenticar usuario"""
    try:
        data = request.get_json()

        if not data:
            return error_response("El cuerpo de la solicitud no puede estar vacío", "BAD_REQUEST", 400)

        username = data.get("username", "").strip()
        password = data.get("password", "").strip()
        remember_me = data.get("remember_me", False)

        if not username or not password:
            return error_response("Usuario y contraseña son requeridos", "MISSING_FIELDS", 400)

        return AuthController.login(username, password, remember_me)

    except Exception as e:
        return error_response(f"Error en el servidor: {str(e)}", "INTERNAL_ERROR", 500)


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    """Cerrar sesión de usuario"""
    try:
        return AuthController.logout()
    except Exception as e:
        return error_response(f"Error en el servidor: {str(e)}", "INTERNAL_ERROR", 500)


@auth_bp.route("/me", methods=["GET"])
@login_required
def get_current_user():
    """Obtener información del usuario autenticado"""
    try:
        return AuthController.get_current_user_info()
    except Exception as e:
        return error_response(f"Error en el servidor: {str(e)}", "INTERNAL_ERROR", 500)


@auth_bp.route("/profile", methods=["GET"])
@login_required
@active_user_required
def profile():
    """Ver perfil del usuario (página HTML)"""
    return {
        "id_usuario": current_user.id_usuario,
        "nombre_usuario": current_user.nombre_usuario,
        "correo": current_user.correo,
        "rol": current_user.rol.nombre if current_user.rol else None,
        "activo": current_user.activo,
        "ultimo_login": current_user.ultimo_login.isoformat() if current_user.ultimo_login else None
    }
