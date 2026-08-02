"""Pruebas API del módulo de áreas.

Este módulo pertenece a la capa de pruebas. Cubre permisos, CRUD y reglas de
dependencias activas del catálogo de áreas.
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import Config
from database.connection import db
from models.area import Area
from models.cargo import Cargo
from models.empleado import Empleado
from models.rol import Rol
from models.usuario import Usuario


class AreaApiTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original_database_uri = Config.SQLALCHEMY_DATABASE_URI
        cls.original_secret_key = Config.SECRET_KEY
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

    def setUp(self):
        self.app_context = self.app.app_context()
        self.app_context.push()
        db.create_all()

        rol = Rol(nombre="Administrador", descripcion="Rol para pruebas")
        usuario = Usuario(
            nombre_usuario="admin_areas",
            correo="admin.areas@example.com",
            rol=rol,
            activo=True,
        )
        usuario.set_password("SecurePass123")
        db.session.add_all([rol, usuario])
        db.session.commit()

        self.client = self.app.test_client()
        self.user_id = usuario.get_id()
        self.authenticate()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def authenticate(self):
        with self.client.session_transaction() as session:
            session["_user_id"] = self.user_id
            session["_fresh"] = True

    def create_area(self, nombre="Emergencia", descripcion="Atención inmediata"):
        return self.client.post(
            "/api/areas",
            json={"nombre": nombre, "descripcion": descripcion},
        )

    def test_create_valid_area(self):
        response = self.create_area()

        self.assertEqual(response.status_code, 201)
        data = response.get_json()["data"]
        self.assertEqual(data["nombre"], "Emergencia")
        self.assertEqual(data["descripcion"], "Atención inmediata")
        self.assertTrue(data["activo"])
        self.assertIsNotNone(data["fecha_creacion"])

    def test_rejects_missing_name(self):
        response = self.client.post("/api/areas", json={"descripcion": "Sin nombre"})

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "INVALID_NAME")

    def test_rejects_duplicate_name_case_and_spaces(self):
        self.assertEqual(self.create_area(nombre="UCI").status_code, 201)

        response = self.create_area(nombre="  uci  ")

        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.get_json()["error_code"], "AREA_ALREADY_EXISTS")

    def test_lists_areas_without_inactive_by_default(self):
        active = self.create_area(nombre="Pediatría").get_json()["data"]
        inactive = self.create_area(nombre="Hospitalización").get_json()["data"]
        self.client.patch(f"/api/areas/{inactive['id_area']}/desactivar")

        default_list = self.client.get("/api/areas").get_json()["data"]
        all_list = self.client.get(
            "/api/areas?incluir_inactivos=true"
        ).get_json()["data"]

        self.assertEqual(
            [area["id_area"] for area in default_list["areas"]],
            [active["id_area"]],
        )
        self.assertEqual(all_list["total"], 2)

    def test_get_area_by_id(self):
        area = self.create_area(nombre="Emergencia").get_json()["data"]

        response = self.client.get(f"/api/areas/{area['id_area']}")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["data"]["id_area"], area["id_area"])

    def test_update_area(self):
        area = self.create_area(nombre="Emergencia").get_json()["data"]

        response = self.client.put(
            f"/api/areas/{area['id_area']}",
            json={
                "nombre": "Emergencia adultos",
                "descripcion": "Atención inmediata de adultos",
            },
        )

        self.assertEqual(response.status_code, 200)
        data = response.get_json()["data"]
        self.assertEqual(data["nombre"], "Emergencia adultos")
        self.assertEqual(data["descripcion"], "Atención inmediata de adultos")

    def test_deactivate_and_activate_area(self):
        area = self.create_area(nombre="Hospitalización").get_json()["data"]

        deactivated = self.client.patch(
            f"/api/areas/{area['id_area']}/desactivar"
        )
        self.assertEqual(deactivated.status_code, 200)
        self.assertFalse(deactivated.get_json()["data"]["activo"])

        activated = self.client.patch(f"/api/areas/{area['id_area']}/activar")
        self.assertEqual(activated.status_code, 200)
        self.assertTrue(activated.get_json()["data"]["activo"])

    def test_does_not_deactivate_area_with_active_employees(self):
        area = self.create_area(nombre="Emergencia").get_json()["data"]
        rol = db.session.get(Rol, 1)
        usuario = Usuario(
            nombre_usuario="empleado_area",
            correo="empleado.area@example.com",
            rol=rol,
            activo=True,
        )
        usuario.set_password("SecurePass123")
        cargo = Cargo(nombre="Enfermería", activo=True)
        empleado = Empleado(
            usuario=usuario,
            cargo=cargo,
            id_area=area["id_area"],
            cedula="1310000001",
            nombres="María",
            apellidos="Intriago",
            activo=True,
        )
        db.session.add_all([usuario, cargo, empleado])
        db.session.commit()

        response = self.client.patch(f"/api/areas/{area['id_area']}/desactivar")

        self.assertEqual(response.status_code, 409)
        self.assertEqual(
            response.get_json()["error_code"],
            "AREA_HAS_ACTIVE_DEPENDENCIES",
        )


if __name__ == "__main__":
    unittest.main()
