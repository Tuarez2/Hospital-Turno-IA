"""Pruebas API del módulo de turnos.

Este módulo pertenece a la capa de pruebas. Cubre horarios válidos, turnos que
cruzan medianoche, duplicados y cambios de estado.
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import Config
from database.connection import db
from models.rol import Rol
from models.turno import Turno
from models.usuario import Usuario


class TurnoApiTestCase(unittest.TestCase):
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
            nombre_usuario="admin_turnos",
            correo="admin.turnos@example.com",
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

    def create_turno(
        self,
        nombre="Mañana",
        hora_inicio="06:00",
        hora_fin="14:00",
    ):
        return self.client.post(
            "/api/turnos",
            json={
                "nombre": nombre,
                "hora_inicio": hora_inicio,
                "hora_fin": hora_fin,
            },
        )

    def test_create_valid_turno(self):
        response = self.create_turno()

        self.assertEqual(response.status_code, 201)
        data = response.get_json()["data"]
        self.assertEqual(data["nombre"], "Mañana")
        self.assertEqual(data["hora_inicio"], "06:00:00")
        self.assertEqual(data["hora_fin"], "14:00:00")
        self.assertEqual(data["duracion_horas"], 8.0)
        self.assertFalse(data["cruza_medianoche"])
        self.assertTrue(data["activo"])
        self.assertEqual(data["creado_por"], int(self.user_id))
        self.assertEqual(data["actualizado_por"], int(self.user_id))

    def test_rejects_missing_name(self):
        response = self.client.post(
            "/api/turnos",
            json={"hora_inicio": "06:00", "hora_fin": "14:00"},
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "MISSING_FIELDS")

    def test_rejects_missing_start_time(self):
        response = self.client.post(
            "/api/turnos",
            json={"nombre": "Mañana", "hora_fin": "14:00"},
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "MISSING_FIELDS")

    def test_rejects_missing_end_time(self):
        response = self.client.post(
            "/api/turnos",
            json={"nombre": "Mañana", "hora_inicio": "06:00"},
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "MISSING_FIELDS")

    def test_rejects_equal_times(self):
        response = self.create_turno(
            nombre="Sin duración",
            hora_inicio="08:00",
            hora_fin="08:00",
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.get_json()["error_code"], "INVALID_TIME_RANGE"
        )

    def test_creates_overnight_turno(self):
        response = self.create_turno(
            nombre="Noche",
            hora_inicio="22:00",
            hora_fin="06:00",
        )

        self.assertEqual(response.status_code, 201)
        data = response.get_json()["data"]
        self.assertTrue(data["cruza_medianoche"])
        self.assertEqual(data["duracion_horas"], 8.0)

    def test_lists_and_gets_turnos(self):
        morning = self.create_turno().get_json()["data"]
        self.create_turno("Tarde", "14:00", "22:00")

        listed = self.client.get("/api/turnos")
        detail = self.client.get(f"/api/turnos/{morning['id_turno']}")

        self.assertEqual(listed.status_code, 200)
        self.assertEqual(listed.get_json()["data"]["total"], 2)
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(
            detail.get_json()["data"]["id_turno"], morning["id_turno"]
        )

    def test_updates_turno_and_recalculates_derived_fields(self):
        turno = self.create_turno().get_json()["data"]

        response = self.client.put(
            f"/api/turnos/{turno['id_turno']}",
            json={
                "nombre": "Mañana extendida",
                "hora_fin": "16:30",
            },
        )

        self.assertEqual(response.status_code, 200)
        data = response.get_json()["data"]
        self.assertEqual(data["nombre"], "Mañana extendida")
        self.assertEqual(data["duracion_horas"], 10.5)
        self.assertFalse(data["cruza_medianoche"])
        self.assertEqual(data["actualizado_por"], int(self.user_id))

    def test_rejects_duplicate_name_case_insensitively(self):
        self.assertEqual(self.create_turno(nombre="Noche").status_code, 201)

        duplicate = self.create_turno(nombre="  noche  ")

        self.assertEqual(duplicate.status_code, 409)
        self.assertEqual(
            duplicate.get_json()["error_code"], "TURNO_ALREADY_EXISTS"
        )

    def test_deactivate_turno_is_logical_deletion(self):
        turno = self.create_turno().get_json()["data"]

        response = self.client.patch(
            f"/api/turnos/{turno['id_turno']}/desactivar"
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.get_json()["data"]["activo"])
        persisted = db.session.get(Turno, turno["id_turno"])
        self.assertIsNotNone(persisted)
        self.assertFalse(persisted.activo)

        active_list = self.client.get("/api/turnos").get_json()["data"]
        inactive_list = self.client.get(
            "/api/turnos?activo=false"
        ).get_json()["data"]
        self.assertEqual(active_list["total"], 0)
        self.assertEqual(inactive_list["total"], 1)

    def test_duplicate_name_remains_reserved_after_deactivation(self):
        turno = self.create_turno(nombre="Noche").get_json()["data"]
        self.client.patch(
            f"/api/turnos/{turno['id_turno']}/desactivar"
        )

        duplicate = self.create_turno(nombre="noche")

        self.assertEqual(duplicate.status_code, 409)

    def test_rejects_invalid_time_format(self):
        for invalid_time in ("25:00", "6:00", "6 PM", 600, None):
            with self.subTest(invalid_time=invalid_time):
                response = self.create_turno(hora_inicio=invalid_time)
                self.assertEqual(response.status_code, 400)
                self.assertEqual(
                    response.get_json()["error_code"], "INVALID_TIME"
                )

    def test_unknown_turno_returns_404(self):
        requests = [
            ("get", "/api/turnos/999", None),
            ("put", "/api/turnos/999", {"nombre": "No existe"}),
            ("patch", "/api/turnos/999/desactivar", None),
        ]

        for method, path, body in requests:
            with self.subTest(method=method, path=path):
                response = getattr(self.client, method)(path, json=body)
                self.assertEqual(response.status_code, 404)
                self.assertEqual(
                    response.get_json()["error_code"], "TURNO_NOT_FOUND"
                )


if __name__ == "__main__":
    unittest.main()
