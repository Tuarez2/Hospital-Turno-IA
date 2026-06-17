from flask import Flask

from config import Config
from database.connection import db, migrate


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    migrate.init_app(app, db)

    # Registrar todos los modelos
    import models

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True)