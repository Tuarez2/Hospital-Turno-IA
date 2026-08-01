"""Pruebas P0 de seguridad y autorización.

Este módulo pertenece a la capa de pruebas. Asegura que roles y sesiones no
puedan acceder a recursos fuera de su alcance.
"""

import os
import sys
import unittest
from datetime import date, time
from decimal import Decimal


sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import Config
from database.connection import db
from models.area import Area
from models.cargo import Cargo
from models.empleado import Empleado
from models.rol import Rol
from models.turno import Turno
from models.usuario import Usuario


class SecurityP0TestCase(unittest.TestCase):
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
        self._crear_datos_base()
        self.client = self.app.test_client()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def authenticate(self, usuario):
        with self.client.session_transaction() as session:
            session["_user_id"] = usuario.get_id()
            session["_fresh"] = True

    def _crear_usuario(self, rol, nombre, correo):
        return Usuario(
            rol=rol,
            nombre_usuario=nombre,
            correo=correo,
            password_hash="hash",
            activo=True,
        )

    def _crear_datos_base(self):
        self.rol_admin = Rol(nombre="Administrador", activo=True)
        self.rol_empleado = Rol(nombre="Empleado", activo=True)
        self.admin = self._crear_usuario(
            self.rol_admin,
            "admin_seguridad",
            "admin.seguridad@example.com",
        )
        self.usuario_empleado = self._crear_usuario(
            self.rol_empleado,
            "empleado_seguridad",
            "empleado.seguridad@example.com",
        )
        self.usuario_empleado_sin_ficha = self._crear_usuario(
            self.rol_empleado,
            "empleado_sin_ficha",
            "empleado.sin.ficha@example.com",
        )
        self.area = Area(nombre="Emergencia", activo=True)
        self.cargo = Cargo(nombre="Enfermero", activo=True)
        self.turno = Turno(
            nombre="Mañana",
            hora_inicio=time(7),
            hora_fin=time(15),
            duracion_horas=Decimal("8.00"),
            cruza_medianoche=False,
            activo=True,
        )
        db.session.add_all(
            [
                self.rol_admin,
                self.rol_empleado,
                self.admin,
                self.usuario_empleado,
                self.usuario_empleado_sin_ficha,
                self.area,
                self.cargo,
                self.turno,
            ]
        )
        db.session.commit()
        self.empleado_ajeno = Empleado(
            id_usuario=self.usuario_empleado.id_usuario,
            id_cargo=self.cargo.id_cargo,
            id_area=self.area.id_area,
            cedula="1000000001",
            nombres="Empleado",
            apellidos="Ajeno",
            telefono="3000000000",
            horas_contratadas=Decimal("40.00"),
            horas_maximas_semana=Decimal("48.00"),
            fecha_ingreso=date(2026, 1, 1),
            activo=True,
        )
        db.session.add(self.empleado_ajeno)
        db.session.commit()

    def test_empleado_no_puede_acceder_a_apis_administrativas(self):
        self.authenticate(self.usuario_empleado)
        endpoints = [
            "/api/cargos",
            "/api/empleados",
            "/api/turnos",
            "/api/disponibilidades",
            "/api/preferencias-turno",
            "/api/requerimientos",
            "/api/horarios",
            "/api/permisos",
            "/api/roles",
            "/api/usuarios",
            "/api/dashboard/resumen",
            "/api/ia/estado",
        ]

        for endpoint in endpoints:
            with self.subTest(endpoint=endpoint):
                response = self.client.get(endpoint)
                self.assertEqual(response.status_code, 403, response.get_json())
                self.assertEqual(response.get_json()["error_code"], "FORBIDDEN")

    def test_usuario_sin_sesion_no_puede_acceder_a_vistas_privadas(self):
        endpoints = [
            "/admin/dashboard",
            "/admin/empleados",
            "/admin/usuarios",
            "/admin/generador-ia",
            "/empleado/mi-horario",
            "/empleado/mi-perfil",
        ]

        for endpoint in endpoints:
            with self.subTest(endpoint=endpoint):
                response = self.client.get(endpoint)
                self.assertEqual(response.status_code, 302)
                self.assertTrue(response.headers["Location"].endswith("/login"))

    def test_portal_empleado_sin_ficha_no_devuelve_datos_ajenos(self):
        self.authenticate(self.usuario_empleado_sin_ficha)

        for endpoint in (
            "/api/empleado/mi-perfil",
            "/api/empleado/mi-horario",
            "/api/empleado/mis-permisos",
        ):
            with self.subTest(endpoint=endpoint):
                response = self.client.get(endpoint)
                payload = response.get_json()
                self.assertEqual(response.status_code, 404, payload)
                self.assertEqual(
                    payload["error_code"],
                    "EMPLEADO_PROFILE_NOT_FOUND",
                )
                self.assertIsNone(payload["data"])


if __name__ == "__main__":
    unittest.main()
