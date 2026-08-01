"""Punto de entrada y fábrica de aplicación de OptiShift AI.

Este módulo pertenece a la capa de arranque. Inicializa Flask, extensiones de
base de datos, gestión de sesión y blueprints para conectar las capas HTTP,
controladores, servicios y modelos del sistema.
"""

from flask import Flask
from flask_login import LoginManager

from config import Config
from database.connection import db, migrate


def create_app():
    """Construye una instancia Flask lista para servir vistas y API.

    La fábrica centraliza la validación de configuración, registra todos los
    modelos antes de activar migraciones y expone los blueprints activos del
    sistema. Mantener este flujo en un solo lugar evita que pruebas y ejecución
    local inicialicen la aplicación de formas distintas.
    """

    Config.validate_required_env()

    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    migrate.init_app(app, db)

    # Importa el paquete completo para que SQLAlchemy conozca todas las tablas
    # antes de que Flask-Migrate calcule o ejecute migraciones.
    import models
    from models.usuario import Usuario

    # Flask-Login conserva la identidad entre peticiones y delega la carga real
    # del usuario al modelo persistido en base de datos.
    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Por favor, inicie sesión para acceder a esta página"
    login_manager.login_message_category = "info"

    @login_manager.user_loader
    def load_user(id_usuario):
        """Recupera el usuario autenticado almacenado en la sesión."""

        return db.session.get(Usuario, int(id_usuario))

    # Las rutas se importan dentro de la fábrica para evitar ciclos de importación
    # con controladores, modelos y extensiones durante el arranque.
    from routes.auth_routes import auth_bp
    from routes.areas_routes import areas_bp
    from routes.cargos_routes import cargos_bp
    from routes.empleados_routes import empleados_bp
    from routes.turnos_routes import turnos_bp
    from routes.disponibilidades_routes import disponibilidades_bp
    from routes.dashboard_routes import dashboard_bp
    from routes.empleado_portal_routes import empleado_portal_bp
    from routes.requerimientos_routes import requerimientos_bp
    from routes.preferencias_routes import preferencias_bp
    from routes.horarios_routes import horarios_bp
    from routes.ia_routes import ia_bp
    from routes.permisos_routes import permisos_bp
    from routes.roles_routes import roles_bp
    from routes.usuarios_routes import usuarios_bp
    from routes.frontend_routes import frontend_bp

    app.register_blueprint(frontend_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(areas_bp)
    app.register_blueprint(cargos_bp)
    app.register_blueprint(empleados_bp)
    app.register_blueprint(turnos_bp)
    app.register_blueprint(disponibilidades_bp)
    app.register_blueprint(requerimientos_bp)
    app.register_blueprint(preferencias_bp)
    app.register_blueprint(horarios_bp)
    app.register_blueprint(ia_bp)
    app.register_blueprint(permisos_bp)
    app.register_blueprint(roles_bp)
    app.register_blueprint(usuarios_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(empleado_portal_bp)

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=Config.flask_debug_enabled())

