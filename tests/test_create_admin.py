"""Pruebas del bootstrap seguro del administrador inicial."""

import os
import sys
import unittest
from unittest.mock import patch


sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import Config
from database.connection import db
from models.usuario import Usuario
from scripts import create_admin as create_admin_module


TEST_ADMIN_PASSWORD = "TestAdmin#9472"


class _NonInteractiveStdin:
    @staticmethod
    def isatty():
        return False


class CreateAdminSecurityTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original_database_uri = Config.SQLALCHEMY_DATABASE_URI
        cls.original_secret_key = Config.SECRET_KEY
        cls.original_testing = getattr(Config, "TESTING", False)
        Config.SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
        Config.SECRET_KEY = "test-secret-key"
        Config.TESTING = True

        from app import create_app

        cls.app = create_app()

    @classmethod
    def tearDownClass(cls):
        with cls.app.app_context():
            db.engine.dispose()
        Config.SQLALCHEMY_DATABASE_URI = cls.original_database_uri
        Config.SECRET_KEY = cls.original_secret_key
        Config.TESTING = cls.original_testing

    def setUp(self):
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def test_no_contiene_password_predeterminada_en_codigo(self):
        source = open(create_admin_module.__file__, encoding="utf-8").read()
        old_password = "Admin" + "123!"
        self.assertNotIn(old_password, source)
        self.assertNotIn("DEFAULT_ADMIN_PASSWORD", source)

    def test_acepta_password_segura_desde_variable(self):
        with patch("builtins.print") as print_mock:
            create_admin_module.create_admin(
                env={create_admin_module.ADMIN_PASSWORD_ENV: TEST_ADMIN_PASSWORD}
            )
        admin = Usuario.query.filter_by(correo="admin@optishift.local").one()
        self.assertTrue(admin.check_password(TEST_ADMIN_PASSWORD))
        printed = " ".join(
            " ".join(str(arg) for arg in call.args)
            for call in print_mock.call_args_list
        )
        self.assertNotIn(TEST_ADMIN_PASSWORD, printed)

    def test_rechaza_password_invalida(self):
        with self.assertRaises(RuntimeError) as context:
            create_admin_module.create_admin(
                env={create_admin_module.ADMIN_PASSWORD_ENV: "weak"}
            )
        self.assertIn("contraseña", str(context.exception).lower())
        self.assertIsNone(Usuario.query.filter_by(correo="admin@optishift.local").first())

    def test_falla_claro_sin_variable_y_sin_terminal_interactiva(self):
        with self.assertRaises(RuntimeError) as context:
            create_admin_module.create_admin(env={}, stdin=_NonInteractiveStdin())
        self.assertIn(create_admin_module.ADMIN_PASSWORD_ENV, str(context.exception))


if __name__ == "__main__":
    unittest.main()
