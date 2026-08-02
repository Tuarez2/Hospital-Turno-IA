"""Pruebas API del módulo de cargos.

Este módulo pertenece a la capa de pruebas. Valida creación, edición,
duplicados y baja lógica de cargos.
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import Config
from database.connection import db
from models.cargo import Cargo
from models.rol import Rol
from models.usuario import Usuario


class CargoApiTestCase(unittest.TestCase):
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
            nombre_usuario="admin_cargos",
            correo="admin.cargos@example.com",
            rol=rol,
            activo=True,
        )
        usuario.set_password("SecurePass123")
        db.session.add_all([rol, usuario])
        db.session.commit()

        self.client = self.app.test_client()
        self.user_id = usuario.get_id()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def authenticate(self):
        with self.client.session_transaction() as session:
            session["_user_id"] = self.user_id
            session["_fresh"] = True

    def create_cargo(
        self,
        nombre="Enfermería",
        descripcion="Atención clínica",
    ):
        return self.client.post(
            "/api/cargos",
            json={"nombre": nombre, "descripcion": descripcion},
        )

    def test_api_requires_authentication_and_returns_json(self):
        response = self.client.get("/api/cargos")

        self.assertEqual(response.status_code, 401)
        self.assertTrue(response.is_json)
        self.assertEqual(response.get_json()["error_code"], "NOT_AUTHENTICATED")

    def test_create_and_get_cargo(self):
        self.authenticate()
        response = self.create_cargo()

        self.assertEqual(response.status_code, 201)
        payload = response.get_json()
        self.assertTrue(payload["success"])
        self.assertEqual(payload["data"]["nombre"], "Enfermería")
        self.assertTrue(payload["data"]["activo"])
        self.assertEqual(payload["data"]["creado_por"], int(self.user_id))
        self.assertEqual(payload["data"]["actualizado_por"], int(self.user_id))
        self.assertIsNotNone(payload["data"]["fecha_creacion"])
        self.assertIsNotNone(payload["data"]["fecha_actualizacion"])

        id_cargo = payload["data"]["id_cargo"]
        detail = self.client.get(f"/api/cargos/{id_cargo}")

        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.get_json()["data"]["id_cargo"], id_cargo)

    def test_create_rejects_missing_or_invalid_name(self):
        self.authenticate()
        bodies = [{}, {"nombre": ""}, {"nombre": "   "}, {"nombre": None}]

        for body in bodies:
            with self.subTest(body=body):
                response = self.client.post("/api/cargos", json=body)
                self.assertEqual(response.status_code, 400)
                self.assertTrue(response.is_json)

    def test_duplicate_name_is_case_insensitive(self):
        self.authenticate()
        first = self.create_cargo(nombre="Supervisor")
        self.assertEqual(first.status_code, 201)

        duplicate = self.create_cargo(nombre="  supervisor  ")

        self.assertEqual(duplicate.status_code, 409)
        self.assertEqual(
            duplicate.get_json()["error_code"],
            "CARGO_ALREADY_EXISTS",
        )

    def test_list_cargos_by_active_status(self):
        self.authenticate()
        active = self.create_cargo(nombre="Activo").get_json()["data"]
        inactive = self.create_cargo(nombre="Inactivo").get_json()["data"]
        status_response = self.client.patch(
            f"/api/cargos/{inactive['id_cargo']}/desactivar",
        )
        self.assertEqual(status_response.status_code, 200)

        default_list = self.client.get("/api/cargos").get_json()["data"]
        inactive_list = self.client.get(
            "/api/cargos?activo=false"
        ).get_json()["data"]
        all_list = self.client.get("/api/cargos?activo=all").get_json()["data"]

        self.assertEqual(
            [cargo["id_cargo"] for cargo in default_list["cargos"]],
            [active["id_cargo"]],
        )
        self.assertEqual(
            [cargo["id_cargo"] for cargo in inactive_list["cargos"]],
            [inactive["id_cargo"]],
        )
        self.assertEqual(all_list["total"], 2)

    def test_update_cargo_and_change_status(self):
        self.authenticate()
        cargo = self.create_cargo(nombre="Auxiliar").get_json()["data"]

        updated = self.client.put(
            f"/api/cargos/{cargo['id_cargo']}",
            json={
                "nombre": "Auxiliar clínico",
                "descripcion": "Nueva descripción",
            },
        )
        self.assertEqual(updated.status_code, 200)
        updated_data = updated.get_json()["data"]
        self.assertEqual(updated_data["nombre"], "Auxiliar clínico")
        self.assertEqual(updated_data["descripcion"], "Nueva descripción")
        self.assertGreaterEqual(
            updated_data["fecha_actualizacion"],
            cargo["fecha_actualizacion"],
        )

        invalid = self.client.put(
            f"/api/cargos/{cargo['id_cargo']}",
            json={"nombre": "No debe persistir", "descripcion": 123},
        )
        self.assertEqual(invalid.status_code, 400)
        unchanged = self.client.get(
            f"/api/cargos/{cargo['id_cargo']}"
        ).get_json()["data"]
        self.assertEqual(unchanged["nombre"], "Auxiliar clínico")

        changed = self.client.patch(
            f"/api/cargos/{cargo['id_cargo']}/desactivar",
        )
        self.assertEqual(changed.status_code, 200)
        self.assertFalse(changed.get_json()["data"]["activo"])
        self.assertEqual(
            changed.get_json()["data"]["actualizado_por"],
            int(self.user_id),
        )

        persisted = db.session.get(Cargo, cargo["id_cargo"])
        self.assertIsNotNone(persisted)
        self.assertFalse(persisted.activo)

    def test_invalid_filters_and_payloads_return_400(self):
        self.authenticate()
        self.assertEqual(
            self.client.get("/api/cargos?activo=maybe").status_code,
            400,
        )
        self.assertEqual(self.client.post("/api/cargos", json=[]).status_code, 400)
        self.assertEqual(
            self.client.post(
                "/api/cargos",
                json={"nombre": "No permitido", "activo": False},
            ).status_code,
            400,
        )
        self.assertEqual(
            self.client.patch(
                "/api/cargos/1/estado",
                json={"activo": "false"},
            ).status_code,
            400,
        )

    def test_unknown_cargo_returns_404(self):
        self.authenticate()
        requests = [
            ("get", "/api/cargos/999", None),
            ("put", "/api/cargos/999", {"nombre": "No existe"}),
            ("patch", "/api/cargos/999/desactivar", None),
        ]

        for method, path, body in requests:
            with self.subTest(method=method, path=path):
                response = getattr(self.client, method)(path, json=body)
                self.assertEqual(response.status_code, 404)
                self.assertEqual(
                    response.get_json()["error_code"],
                    "CARGO_NOT_FOUND",
                )


if __name__ == "__main__":
    unittest.main()
