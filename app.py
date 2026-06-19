from flask import Flask, request

from config import Config
from database.connection import db, migrate
from utils.response import error_response


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    migrate.init_app(app, db)

    import models  # noqa: F401
    from models.usuario import Usuario

    from flask_login import LoginManager

    login_manager = LoginManager()
    login_manager.init_app(app)

    @login_manager.unauthorized_handler
    def unauthorized():
        return error_response("Usuario no autenticado", "NOT_AUTHENTICATED", 401)

    @login_manager.user_loader
    def load_user(id_usuario):
        return db.session.get(Usuario, int(id_usuario))

    from routes.auth_routes import auth_bp
    app.register_blueprint(auth_bp)

    @app.route("/")
    def index():
        from utils.response import success_response
        return success_response("OptiShift AI API", {"status": "running"})

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
