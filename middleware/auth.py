"""Middleware y decoradores de autorización.

Este módulo pertenece a la capa de seguridad. Resuelve el usuario autenticado,
aplica roles y devuelve JSON para API o redirecciones para vistas HTML.
"""

from functools import wraps
from flask import redirect, url_for, flash, request, session
from flask_login import current_user
from utils.request_helpers import is_api_request
from utils.response import error_response


def _resolved_user():
    """Obtiene el usuario real desde sesión para evitar proxies desactualizados."""

    user = current_user._get_current_object() if hasattr(current_user, "_get_current_object") else current_user
    user_id = session.get("_user_id")
    if user_id:
        try:
            from database.connection import db
            from models.usuario import Usuario

            loaded_user = db.session.get(Usuario, int(user_id))
            if loaded_user is not None:
                return loaded_user
        except (TypeError, ValueError):
            pass
    return user


def login_required_custom(f):
    """Exige autenticación y adapta la respuesta a API o página HTML."""

    @wraps(f)
    def decorated_function(*args, **kwargs):
        user = _resolved_user()
        if not getattr(user, "is_authenticated", False):
            if is_api_request() or request.is_json:
                return error_response("Usuario no autenticado", "NOT_AUTHENTICATED", 401)
            flash("Por favor, inicie sesión primero", "warning")
            return redirect(url_for("frontend.login"))
        return f(*args, **kwargs)
    return decorated_function


def role_required(allowed_roles):
    """Exige uno de los roles permitidos antes de ejecutar la vista."""

    allowed_roles = set(allowed_roles)

    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            user = _resolved_user()
            if not getattr(user, "is_authenticated", False):
                if is_api_request() or request.is_json:
                    return error_response("Usuario no autenticado", "NOT_AUTHENTICATED", 401)
                flash("Por favor, inicie sesión primero", "warning")
                return redirect(url_for("frontend.login"))

            if not user.is_active:
                if is_api_request() or request.is_json:
                    return error_response("La cuenta está desactivada", "ACCOUNT_DISABLED", 403)
                flash("Su cuenta ha sido desactivada", "danger")
                return redirect(url_for("frontend.login"))

            rol_nombre = user.rol.nombre if user.rol else None
            if rol_nombre not in allowed_roles:
                if is_api_request() or request.is_json:
                    return error_response("No tiene permiso para acceder a este recurso", "FORBIDDEN", 403)
                flash("No tiene permiso para acceder a este recurso", "danger")
                return redirect(url_for("frontend.login"))

            return f(*args, **kwargs)
        return decorated_function
    return decorator


def active_user_required(f):
    """Exige que la cuenta autenticada esté activa."""

    @wraps(f)
    def decorated_function(*args, **kwargs):
        user = _resolved_user()
        if not getattr(user, "is_authenticated", False):
            if is_api_request() or request.is_json:
                return error_response("Usuario no autenticado", "NOT_AUTHENTICATED", 401)
            flash("Por favor, inicie sesión primero", "warning")
            return redirect(url_for("frontend.login"))

        if not user.is_active:
            if is_api_request() or request.is_json:
                return error_response("La cuenta está desactivada", "ACCOUNT_DISABLED", 403)
            flash("Su cuenta ha sido desactivada", "danger")
            return redirect(url_for("frontend.login"))

        return f(*args, **kwargs)
    return decorated_function
