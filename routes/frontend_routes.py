"""Rutas de vistas HTML de OptiShift AI.

Este módulo pertenece a la capa HTTP de frontend server-rendered. Enruta páginas
Jinja y aplica autorización por rol antes de entregar plantillas privadas.
"""

from flask import Blueprint, redirect, render_template, url_for

from middleware.auth import role_required


frontend_bp = Blueprint("frontend", __name__)
admin_required = role_required({"Administrador", "Planificador"})
administrator_required = role_required({"Administrador"})
employee_required = role_required({"Empleado"})


@frontend_bp.route("/")
def index():
    """Redirige la raíz hacia el login."""

    return redirect(url_for("frontend.login"))


@frontend_bp.route("/login")
def login():
    """Renderiza la pantalla pública de autenticación."""

    return render_template("auth/login.html")


@frontend_bp.route("/admin/dashboard")
@admin_required
def dashboard():
    return render_template("admin/dashboard.html")


@frontend_bp.route("/admin/empleados")
@admin_required
def empleados():
    return render_template("admin/empleados.html")


@frontend_bp.route("/admin/usuarios")
@administrator_required
def usuarios():
    return render_template("admin/usuarios.html")


@frontend_bp.route("/admin/cargos")
@admin_required
def cargos():
    return render_template("admin/cargos.html")


@frontend_bp.route("/admin/turnos")
@admin_required
def turnos():
    return render_template("admin/turnos.html")


@frontend_bp.route("/admin/disponibilidad")
@admin_required
def disponibilidad():
    return render_template("admin/disponibilidad.html")


@frontend_bp.route("/admin/preferencias")
@admin_required
def preferencias():
    return render_template("admin/preferencias.html")


@frontend_bp.route("/admin/requerimientos")
@admin_required
def requerimientos():
    return render_template("admin/requerimientos.html")


@frontend_bp.route("/admin/horarios")
@admin_required
def horarios():
    return render_template("admin/horarios.html")


@frontend_bp.route("/admin/generador-ia")
@admin_required
def generador_ia():
    return render_template("admin/generador_ia.html")


@frontend_bp.route("/admin/permisos")
@admin_required
def permisos():
    return render_template("admin/permisos.html")


@frontend_bp.route("/empleado/mi-horario")
@employee_required
def mi_horario():
    return render_template("empleado/mi_horario.html")


@frontend_bp.route("/empleado/mi-perfil")
@employee_required
def mi_perfil():
    return render_template("empleado/mi_perfil.html")


@frontend_bp.route("/empleado/mis-permisos")
@employee_required
def mis_permisos():
    return render_template("empleado/mis_permisos.html")
