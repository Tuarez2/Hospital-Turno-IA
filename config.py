from dotenv import load_dotenv
import os
from urllib.parse import quote

load_dotenv()

class Config:
    # Configuración de MySQL
    MYSQL_HOST = os.getenv("MYSQL_HOST")
    MYSQL_USER = os.getenv("MYSQL_USER")
    MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD")
    MYSQL_DB = os.getenv("MYSQL_DB")

    # Configuración de Flask
    SECRET_KEY = os.getenv("SECRET_KEY")

    # Configuración de SQLAlchemy
    # URL-encode credentials to handle special characters
    SQLALCHEMY_DATABASE_URI = (
        f"mysql+pymysql://{quote(MYSQL_USER, safe='')}:{quote(MYSQL_PASSWORD, safe='')}"
        f"@{MYSQL_HOST}/{MYSQL_DB}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False