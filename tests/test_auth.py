"""Pruebas aisladas de autenticación y registro público."""

import os
import sys
import unittest


sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import Config
from database.connection import db
from models.rol import Rol
from models.usuario import Usuario
from services.auth_service import AuthService
from utils.validators import validate_email, validate_password, validate_username


class AuthApiTestCase(unittest.TestCase):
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
        self.rol_empleado = Rol(nombre="Empleado", activo=True)
        self.rol_admin = Rol(nombre="Administrador", activo=True)
        db.session.add_all([self.rol_empleado, self.rol_admin])
        db.session.commit()
        self.client = self.app.test_client()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def test_registro_login_y_consulta_de_sesion(self):
        response = self.client.post(
            "/api/auth/register",
            json={
                "username": "testuser",
                "email": "test@example.com",
                "password": "SecurePass123",
            },
        )
        self.assertEqual(response.status_code, 201, response.get_json())
        self.assertTrue(response.get_json()["success"])

        usuario = Usuario.query.filter_by(nombre_usuario="testuser").one()
        self.assertEqual(usuario.id_rol, self.rol_empleado.id_rol)
        self.assertTrue(usuario.check_password("SecurePass123"))

        self.client.post("/api/auth/logout")
        login = self.client.post(
            "/api/auth/login",
            json={
                "email": "test@example.com",
                "password": "SecurePass123",
                "remember_me": False,
            },
        )
        self.assertEqual(login.status_code, 200)
        self.assertTrue(login.get_json()["success"])
        self.assertEqual(self.client.get("/api/auth/me").status_code, 200)

    def test_rechaza_contrasena_incorrecta(self):
        usuario, error = AuthService.register_user(
            "testuser", "test@example.com", "SecurePass123"
        )
        self.assertIsNone(error)
        self.assertIsNotNone(usuario)

        response = self.client.post(
            "/api/auth/login",
            json={"email": "test@example.com", "password": "WrongPassword"},
        )
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.get_json()["error_code"], "LOGIN_ERROR")

    def test_hash_invalido_no_rompe_login(self):
        usuario = Usuario(
            nombre_usuario="hash_malo",
            correo="hash.malo@example.com",
            id_rol=self.rol_admin.id_rol,
            password_hash="hash-malformado",
            activo=True,
        )
        db.session.add(usuario)
        db.session.commit()

        response = self.client.post(
            "/api/auth/login",
            json={"email": "hash.malo@example.com", "password": "Admin123!"},
        )

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.get_json()["error_code"], "LOGIN_ERROR")

    def test_registro_publico_no_permite_escalar_rol(self):
        response = self.client.post(
            "/api/auth/register",
            json={
                "username": "intruso",
                "email": "intruso@example.com",
                "password": "SecurePass123",
                "id_rol": self.rol_admin.id_rol,
            },
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "INVALID_FIELDS")
        self.assertIsNone(
            Usuario.query.filter_by(nombre_usuario="intruso").first()
        )

    def test_rechaza_json_y_remember_me_invalidos(self):
        content_type = self.client.post(
            "/api/auth/login", data="usuario=test", content_type="text/plain"
        )
        self.assertEqual(content_type.status_code, 415)

        remember_me = self.client.post(
            "/api/auth/login",
            json={
                "email": "test@example.com",
                "password": "SecurePass123",
                "remember_me": "si",
            },
        )
        self.assertEqual(remember_me.status_code, 400)
        self.assertEqual(
            remember_me.get_json()["error_code"], "INVALID_REMEMBER_ME"
        )

    def test_servicio_rechaza_rol_inexistente(self):
        usuario, error = AuthService.register_user(
            "badroluser",
            "badrol@example.com",
            "SecurePass123",
            id_rol=999,
        )
        self.assertIsNone(usuario)
        self.assertEqual(error, "El rol especificado no existe")

    def test_create_admin_crea_credenciales_locales_funcionales(self):
        previous_env = {
            key: os.environ.get(key)
            for key in (
                "OPTISHIFT_ADMIN_USERNAME",
                "OPTISHIFT_ADMIN_EMAIL",
                "OPTISHIFT_ADMIN_PASSWORD",
            )
        }
        for key in previous_env:
            os.environ.pop(key, None)
        try:
            from scripts.create_admin import create_admin

            create_admin()
            admin = Usuario.query.filter_by(correo="admin@optishift.local").one()
            self.assertTrue(admin.activo)
            self.assertEqual(admin.rol.nombre, "Administrador")
            self.assertTrue(admin.check_password("Admin123!"))
            self.assertNotEqual(admin.password_hash, "Admin123!")
            self.assertIsNotNone(Rol.query.filter_by(nombre="Planificador").first())

            admin.activo = False
            admin.set_password("OtraPass123")
            db.session.commit()

            create_admin()
            admin = Usuario.query.filter_by(correo="admin@optishift.local").one()
            self.assertTrue(admin.activo)
            self.assertTrue(admin.check_password("Admin123!"))

            login = self.client.post(
                "/api/auth/login",
                json={
                    "email": "admin@optishift.local",
                    "password": "Admin123!",
                    "remember_me": False,
                },
            )
            self.assertEqual(login.status_code, 200, login.get_json())
            self.assertEqual(login.get_json()["data"]["rol"], "Administrador")
        finally:
            for key, value in previous_env.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value

    def test_seed_inicial_crea_datos_realistas_sin_registros_simulados(self):
        from models.area import Area
        from models.cargo import Cargo
        from models.empleado import Empleado
        from models.turno import Turno
        from scripts.seed_initial_data import seed_initial_data

        seed_initial_data()

        admin = Usuario.query.filter_by(correo="admin@optishift.local").one()
        self.assertTrue(admin.activo)
        self.assertEqual(admin.rol.nombre, "Administrador")
        self.assertTrue(admin.check_password("Admin123!"))

        self.assertIsNotNone(Area.query.filter_by(nombre="Emergencia").first())
        self.assertIsNotNone(Cargo.query.filter_by(nombre="Enfermero/a").first())
        self.assertIsNotNone(Turno.query.filter_by(nombre="Mañana").first())

        empleados = Empleado.query.all()
        self.assertGreaterEqual(len(empleados), 15)
        for empleado in empleados:
            nombre_completo = f"{empleado.nombres} {empleado.apellidos}".lower()
            self.assertNotIn("ia demo", nombre_completo)
            self.assertNotIn("demo", nombre_completo)
            self.assertFalse(empleado.cedula.startswith("880000000"))
            self.assertFalse((empleado.telefono or "").startswith("099880000"))

    def test_validadores(self):
        self.assertFalse(validate_username("ab")[0])
        self.assertFalse(validate_email("invalid-email")[0])
        self.assertFalse(validate_password("weak")[0])
        self.assertTrue(validate_password("StrongPass123")[0])


if __name__ == "__main__":
    unittest.main()
