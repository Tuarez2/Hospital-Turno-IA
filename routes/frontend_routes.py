from flask import Blueprint, redirect, render_template, url_for


frontend_bp = Blueprint("frontend", __name__)


@frontend_bp.route("/")
def index():
    return redirect(url_for("frontend.login"))


@frontend_bp.route("/login")
def login():
    return render_template("auth/login.html")


@frontend_bp.route("/admin/dashboard")
def dashboard():
    return render_template("admin/dashboard.html")


@frontend_bp.route("/admin/empleados")
def empleados():
    return render_template("admin/empleados.html")


@frontend_bp.route("/admin/cargos")
def cargos():
    return render_template("admin/cargos.html")


@frontend_bp.route("/admin/turnos")
def turnos():
    return render_template("admin/turnos.html")


@frontend_bp.route("/admin/disponibilidad")
def disponibilidad():
    return render_template("admin/disponibilidad.html")


@frontend_bp.route("/admin/preferencias")
def preferencias():
    return render_template("admin/preferencias.html")


@frontend_bp.route("/admin/requerimientos")
def requerimientos():
    return render_template("admin/requerimientos.html")


@frontend_bp.route("/admin/horarios")
def horarios():
    return render_template("admin/horarios.html")


@frontend_bp.route("/admin/generador-ia")
def generador_ia():
    return render_template("admin/generador_ia.html")


@frontend_bp.route("/admin/permisos")
def permisos():
    return render_template("admin/permisos.html")


@frontend_bp.route("/empleado/mi-horario")
def mi_horario():
    return render_template("empleado/mi_horario.html")


@frontend_bp.route("/empleado/mi-perfil")
def mi_perfil():
    return render_template("empleado/mi_perfil.html")


@frontend_bp.route("/empleado/mis-permisos")
def mis_permisos():
    return render_template("empleado/mis_permisos.html")
