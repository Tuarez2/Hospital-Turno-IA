"""Configuración central de OptiShift AI.

Este módulo pertenece a la capa de infraestructura. Lee variables de entorno,
define parámetros de Flask y SQLAlchemy, y construye de forma segura la cadena
de conexión cuando se usan credenciales MySQL separadas.
"""

from dotenv import load_dotenv
import os
from urllib.parse import quote
from datetime import timedelta

load_dotenv()


def _env_flag(name):
    """Interpreta banderas de entorno con valores comunes en español e inglés."""

    return str(os.getenv(name, "")).strip().lower() in {"1", "true", "yes", "si"}


class Config:
    """Agrupa la configuración usada por Flask, sesiones y persistencia."""

    # Configuración de MySQL.
    MYSQL_HOST = os.getenv("MYSQL_HOST")
    MYSQL_USER = os.getenv("MYSQL_USER")
    MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD")
    MYSQL_DB = os.getenv("MYSQL_DB")
    MYSQL_ALLOW_EMPTY_PASSWORD = _env_flag("MYSQL_ALLOW_EMPTY_PASSWORD")

    # Configuración de Flask
    SECRET_KEY = os.getenv("SECRET_KEY")
    FLASK_DEBUG = _env_flag("FLASK_DEBUG")

    # Configuración de SQLAlchemy
    SQLALCHEMY_DATABASE_URI = os.getenv("SQLALCHEMY_DATABASE_URI") or os.getenv(
        "DATABASE_URL"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Configuración de sesiones de Flask
    SESSION_TYPE = "filesystem"
    PERMANENT_SESSION_LIFETIME = timedelta(hours=24)
    # En despliegues HTTPS debe activarse para impedir cookies por HTTP.
    SESSION_COOKIE_SECURE = False
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_DURATION = timedelta(days=7)

    @classmethod
    def validate_required_env(cls):
        """Valida credenciales mínimas y arma la URI si no llega predefinida.

        El sistema permite dos modos: una URI completa mediante
        SQLALCHEMY_DATABASE_URI/DATABASE_URL, o variables MySQL por separado.
        Las credenciales se codifican para aceptar caracteres especiales sin
        romper el formato de la URL.
        """

        missing = []
        if not cls.SECRET_KEY:
            missing.append("SECRET_KEY")

        if cls.SQLALCHEMY_DATABASE_URI:
            if missing:
                raise RuntimeError(
                    "Faltan variables de entorno requeridas: "
                    + ", ".join(sorted(missing))
                )
            return

        for name in ("MYSQL_HOST", "MYSQL_USER", "MYSQL_DB"):
            if not getattr(cls, name):
                missing.append(name)
        if cls.MYSQL_PASSWORD is None or (
            cls.MYSQL_PASSWORD == "" and not cls.MYSQL_ALLOW_EMPTY_PASSWORD
        ):
            missing.append("MYSQL_PASSWORD")

        if missing:
            raise RuntimeError(
                "Faltan variables de entorno requeridas: "
                + ", ".join(sorted(missing))
            )

        cls.SQLALCHEMY_DATABASE_URI = (
            f"mysql+pymysql://{quote(cls.MYSQL_USER, safe='')}:"
            f"{quote(cls.MYSQL_PASSWORD or '', safe='')}@{cls.MYSQL_HOST}/"
            f"{cls.MYSQL_DB}"
        )

    @staticmethod
    def flask_debug_enabled():
        """Activa debug solo mediante una variable explícita y válida."""

        return _env_flag("FLASK_DEBUG")
