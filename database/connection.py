"""Extensiones de base de datos compartidas por la aplicación.

Este módulo pertenece a la capa de infraestructura. Expone instancias únicas de
SQLAlchemy y Flask-Migrate para que modelos, servicios y la fábrica de Flask
trabajen sobre el mismo contexto de persistencia.
"""

from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate

# Las extensiones se crean sin aplicación y se enlazan en app.create_app().
db = SQLAlchemy()
migrate = Migrate()
