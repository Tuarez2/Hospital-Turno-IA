from dotenv import load_dotenv
import os
from urllib.parse import quote
from datetime import timedelta

load_dotenv()


def _env_flag(name):
    return str(os.getenv(name, "")).strip().lower() in {"1", "true", "yes", "si"}


class Config:
    # Configuración de MySQL
    MYSQL_HOST = os.getenv("MYSQL_HOST")
    MYSQL_USER = os.getenv("MYSQL_USER")
    MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD")
    MYSQL_DB = os.getenv("MYSQL_DB")
    MYSQL_ALLOW_EMPTY_PASSWORD = _env_flag("MYSQL_ALLOW_EMPTY_PASSWORD")

    # Configuración de Flask
    SECRET_KEY = os.getenv("SECRET_KEY")

    # Configuración de SQLAlchemy
    SQLALCHEMY_DATABASE_URI = os.getenv("SQLALCHEMY_DATABASE_URI") or os.getenv(
        "DATABASE_URL"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Configuración de sesiones de Flask
    SESSION_TYPE = "filesystem"
    PERMANENT_SESSION_LIFETIME = timedelta(hours=24)
    SESSION_COOKIE_SECURE = False  # Set to True in production with HTTPS
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    REMEMBER_COOKIE_DURATION = timedelta(days=7)

    @classmethod
    def validate_required_env(cls):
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

        # URL-encode credentials to handle special characters safely.
        cls.SQLALCHEMY_DATABASE_URI = (
            f"mysql+pymysql://{quote(cls.MYSQL_USER, safe='')}:"
            f"{quote(cls.MYSQL_PASSWORD or '', safe='')}@{cls.MYSQL_HOST}/"
            f"{cls.MYSQL_DB}"
        )
