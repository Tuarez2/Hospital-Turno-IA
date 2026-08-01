"""Pruebas de configuración de entorno.

Este módulo pertenece a la capa de pruebas. Asegura mensajes claros cuando
faltan variables obligatorias para arrancar la aplicación.
"""

import unittest

from config import Config


class ConfigTestCase(unittest.TestCase):
    def test_config_falla_con_mensaje_claro_si_faltan_variables(self):
        original_values = {
            "SECRET_KEY": Config.SECRET_KEY,
            "MYSQL_HOST": Config.MYSQL_HOST,
            "MYSQL_USER": Config.MYSQL_USER,
            "MYSQL_PASSWORD": Config.MYSQL_PASSWORD,
            "MYSQL_DB": Config.MYSQL_DB,
            "MYSQL_ALLOW_EMPTY_PASSWORD": Config.MYSQL_ALLOW_EMPTY_PASSWORD,
            "SQLALCHEMY_DATABASE_URI": Config.SQLALCHEMY_DATABASE_URI,
        }
        Config.SECRET_KEY = None
        Config.MYSQL_HOST = None
        Config.MYSQL_USER = None
        Config.MYSQL_PASSWORD = None
        Config.MYSQL_DB = None
        Config.MYSQL_ALLOW_EMPTY_PASSWORD = False
        Config.SQLALCHEMY_DATABASE_URI = None

        try:
            with self.assertRaises(RuntimeError) as context:
                Config.validate_required_env()
            message = str(context.exception)
            self.assertIn("Faltan variables de entorno requeridas", message)
            self.assertIn("SECRET_KEY", message)
            self.assertIn("MYSQL_USER", message)
            self.assertIn("MYSQL_DB", message)
            self.assertNotIn("None", message)
        finally:
            for key, value in original_values.items():
                setattr(Config, key, value)


if __name__ == "__main__":
    unittest.main()
