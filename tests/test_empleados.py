"""Pruebas API del módulo de empleados.

Este módulo pertenece a la capa de pruebas. Valida fichas laborales, registro
completo con usuario, estado y acceso asociado.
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


class EmpleadoApiTestCase(unittest.TestCase):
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
        self.admin = self._build_user(
            "admin_empleados", "admin.empleados@example.com", rol, True
        )
        self.usuario = self._build_user(
            "empleado_uno", "empleado.uno@example.com", rol, True
        )
        self.otro_usuario = self._build_user(
            "empleado_dos", "empleado.dos@example.com", rol, True
        )
        self.usuario_inactivo = self._build_user(
            "empleado_inactivo", "empleado.inactivo@example.com", rol, False
        )
        self.cargo = Cargo(
            nombre="Enfermería",
            descripcion="Atención clínica",
            activo=True,
        )
        self.cargo_inactivo = Cargo(
            nombre="Cargo inactivo",
            descripcion="No disponible",
            activo=False,
        )
        self.area = Area(
            nombre="Emergencia",
            descripcion="Atención inmediata",
            activo=True,
        )
        self.area_inactiva = Area(
            nombre="Archivo clínico",
            descripcion="No disponible",
            activo=False,
        )
        db.session.add_all(
            [
                rol,
                self.admin,
                self.usuario,
                self.otro_usuario,
                self.usuario_inactivo,
                self.cargo,
                self.cargo_inactivo,
                self.area,
                self.area_inactiva,
            ]
        )
        db.session.commit()

        self.client = self.app.test_client()
        self.user_id = self.admin.get_id()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    @staticmethod
    def _build_user(username, email, rol, activo):
        usuario = Usuario(
            nombre_usuario=username,
            correo=email,
            rol=rol,
            activo=activo,
        )
        usuario.set_password("SecurePass123")
        return usuario

    def authenticate(self):
        with self.client.session_transaction() as session:
            session["_user_id"] = self.user_id
            session["_fresh"] = True

    def empleado_payload(self, usuario=None, cedula="1000000001"):
        usuario = usuario or self.usuario
        return {
            "id_usuario": usuario.id_usuario,
            "id_cargo": self.cargo.id_cargo,
            "id_area": self.area.id_area,
            "cedula": cedula,
            "nombres": "Ana María",
            "apellidos": "Pérez López",
            "telefono": "3001234567",
            "horas_contratadas": 40,
            "horas_maximas_semana": 48,
            "fecha_ingreso": "2026-06-01",
        }

    def create_empleado(self, usuario=None, cedula="1000000001", **changes):
        payload = self.empleado_payload(usuario, cedula)
        payload.update(changes)
        return self.client.post("/api/empleados", json=payload)

    def test_api_requires_authentication_and_returns_json(self):
        response = self.client.get("/api/empleados")

        self.assertEqual(response.status_code, 401)
        self.assertTrue(response.is_json)
        self.assertEqual(response.get_json()["error_code"], "NOT_AUTHENTICATED")

    def test_create_and_get_empleado_with_audit_fields(self):
        self.authenticate()
        response = self.create_empleado()

        self.assertEqual(response.status_code, 201)
        payload = response.get_json()
        self.assertTrue(payload["success"])
        data = payload["data"]
        self.assertEqual(data["id_usuario"], self.usuario.id_usuario)
        self.assertEqual(data["id_cargo"], self.cargo.id_cargo)
        self.assertEqual(data["id_area"], self.area.id_area)
        self.assertEqual(data["area_nombre"], self.area.nombre)
        self.assertEqual(data["fecha_ingreso"], "2026-06-01")
        self.assertTrue(data["activo"])
        self.assertEqual(data["creado_por"], self.admin.id_usuario)
        self.assertEqual(data["actualizado_por"], self.admin.id_usuario)
        self.assertEqual(data["cargo"]["nombre"], self.cargo.nombre)
        self.assertEqual(data["area"]["nombre"], self.area.nombre)
        self.assertEqual(
            data["usuario"]["nombre_usuario"],
            self.usuario.nombre_usuario,
        )
        self.assertIsNotNone(data["fecha_creacion"])
        self.assertIsNotNone(data["fecha_actualizacion"])

        persisted = db.session.get(Empleado, data["id_empleado"])
        self.assertIs(persisted.usuario, self.usuario)
        self.assertIs(self.usuario.empleado, persisted)
        self.assertIn(persisted, self.cargo.empleados)

        detail = self.client.get(f"/api/empleados/{data['id_empleado']}")
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(
            detail.get_json()["data"]["id_empleado"], data["id_empleado"]
        )

    def test_list_empleados_by_active_status(self):
        self.authenticate()
        active = self.create_empleado().get_json()["data"]
        inactive = self.create_empleado(
            self.otro_usuario, "1000000002"
        ).get_json()["data"]
        changed = self.client.patch(
            f"/api/empleados/{inactive['id_empleado']}/desactivar",
        )
        self.assertEqual(changed.status_code, 200)

        default_list = self.client.get("/api/empleados").get_json()["data"]
        inactive_list = self.client.get(
            "/api/empleados?activo=false"
        ).get_json()["data"]
        all_list = self.client.get(
            "/api/empleados?activo=all"
        ).get_json()["data"]

        self.assertEqual(
            [item["id_empleado"] for item in default_list["empleados"]],
            [active["id_empleado"]],
        )
        self.assertEqual(
            [item["id_empleado"] for item in inactive_list["empleados"]],
            [inactive["id_empleado"]],
        )
        self.assertEqual(all_list["total"], 2)

    def test_update_empleado_and_preserve_status(self):
        self.authenticate()
        empleado = self.create_empleado().get_json()["data"]

        response = self.client.put(
            f"/api/empleados/{empleado['id_empleado']}",
            json={
                "nombres": "María Fernanda",
                "telefono": "3000000000",
                "horas_contratadas": 44,
                "horas_maximas_semana": 50,
            },
        )

        self.assertEqual(response.status_code, 200)
        data = response.get_json()["data"]
        self.assertEqual(data["nombres"], "María Fernanda")
        self.assertEqual(data["horas_contratadas"], 44)
        self.assertTrue(data["activo"])
        self.assertEqual(data["actualizado_por"], self.admin.id_usuario)

        invalid = self.client.patch(
            f"/api/empleados/{empleado['id_empleado']}",
            json={"nombres": "Cambio parcial", "horas_contratadas": 60},
        )
        self.assertEqual(invalid.status_code, 400)
        unchanged = self.client.get(
            f"/api/empleados/{empleado['id_empleado']}"
        ).get_json()["data"]
        self.assertEqual(unchanged["nombres"], "María Fernanda")
        self.assertEqual(unchanged["horas_contratadas"], 44)

        forbidden = self.client.patch(
            f"/api/empleados/{empleado['id_empleado']}",
            json={"activo": False},
        )
        self.assertEqual(forbidden.status_code, 400)
        self.assertEqual(forbidden.get_json()["error_code"], "INVALID_FIELDS")

    def test_change_status_only_accepts_boolean_active(self):
        self.authenticate()
        empleado = self.create_empleado().get_json()["data"]
        path = f"/api/empleados/{empleado['id_empleado']}/estado"

        changed = self.client.patch(path, json={"activo": False})
        self.assertEqual(changed.status_code, 200)
        self.assertFalse(changed.get_json()["data"]["activo"])
        self.assertEqual(
            changed.get_json()["data"]["actualizado_por"],
            self.admin.id_usuario,
        )

        self.assertEqual(
            self.client.patch(path, json={"activo": "false"}).status_code,
            400,
        )
        self.assertEqual(
            self.client.patch(
                path, json={"activo": True, "nombres": "No permitido"}
            ).status_code,
            400,
        )

    def test_rejects_missing_required_and_client_managed_fields(self):
        self.authenticate()
        for required_field in (
            "id_usuario",
            "id_cargo",
            "cedula",
            "nombres",
            "apellidos",
        ):
            with self.subTest(required_field=required_field):
                payload = self.empleado_payload()
                del payload[required_field]
                response = self.client.post("/api/empleados", json=payload)
                self.assertEqual(response.status_code, 400)
                self.assertEqual(
                    response.get_json()["error_code"],
                    "MISSING_FIELDS",
                )

        for field in ("activo", "creado_por", "actualizado_por"):
            with self.subTest(field=field):
                payload = self.empleado_payload()
                payload[field] = True if field == "activo" else self.admin.id_usuario
                response = self.client.post("/api/empleados", json=payload)
                self.assertEqual(response.status_code, 400)
                self.assertEqual(
                    response.get_json()["error_code"], "INVALID_FIELDS"
                )

    def test_create_uses_model_defaults_for_optional_fields(self):
        self.authenticate()
        payload = self.empleado_payload()
        for field in (
            "telefono",
            "horas_contratadas",
            "horas_maximas_semana",
            "fecha_ingreso",
        ):
            del payload[field]

        response = self.client.post("/api/empleados", json=payload)

        self.assertEqual(response.status_code, 201)
        data = response.get_json()["data"]
        self.assertIsNone(data["telefono"])
        self.assertEqual(data["horas_contratadas"], 40.0)
        self.assertEqual(data["horas_maximas_semana"], 48.0)
        self.assertIsNone(data["fecha_ingreso"])

    def test_deactivate_empleado(self):
        self.authenticate()
        empleado = self.create_empleado().get_json()["data"]

        response = self.client.patch(
            f"/api/empleados/{empleado['id_empleado']}/desactivar"
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.get_json()["data"]["activo"])
        self.assertEqual(
            response.get_json()["data"]["actualizado_por"],
            self.admin.id_usuario,
        )

        persisted = db.session.get(Empleado, empleado["id_empleado"])
        self.assertIsNotNone(persisted)
        self.assertFalse(persisted.activo)

    def test_gestiona_acceso_de_usuario_desde_empleado(self):
        self.authenticate()
        empleado = self.create_empleado().get_json()["data"]
        path = f"/api/empleados/{empleado['id_empleado']}/usuario/estado"

        desactivado = self.client.patch(path, json={"activo": False})
        self.assertEqual(desactivado.status_code, 200, desactivado.get_json())
        self.assertFalse(desactivado.get_json()["data"]["usuario"]["activo"])

        activado = self.client.patch(path, json={"activo": True})
        self.assertEqual(activado.status_code, 200, activado.get_json())
        self.assertTrue(activado.get_json()["data"]["usuario"]["activo"])

    def test_resetea_password_de_usuario_desde_empleado(self):
        self.authenticate()
        empleado = self.create_empleado().get_json()["data"]

        response = self.client.patch(
            f"/api/empleados/{empleado['id_empleado']}/usuario/reset-password",
            json={"nueva_password": "NuevaClave123!"},
        )

        self.assertEqual(response.status_code, 200, response.get_json())
        self.assertTrue(self.usuario.check_password("NuevaClave123!"))

    def test_rejects_duplicate_cedula_and_assigned_usuario(self):
        self.authenticate()
        first = self.create_empleado()
        self.assertEqual(first.status_code, 201)

        duplicate_cedula = self.create_empleado(
            self.otro_usuario, " 1000000001 "
        )
        self.assertEqual(duplicate_cedula.status_code, 409)
        self.assertEqual(
            duplicate_cedula.get_json()["error_code"],
            "CEDULA_ALREADY_EXISTS",
        )

        duplicate_user = self.create_empleado(self.usuario, "1000000003")
        self.assertEqual(duplicate_user.status_code, 409)
        self.assertEqual(
            duplicate_user.get_json()["error_code"],
            "USUARIO_ALREADY_ASSIGNED",
        )

    def test_validates_usuario_and_cargo_state_and_existence(self):
        self.authenticate()
        cases = [
            ({"id_usuario": 9999}, 404, "USUARIO_NOT_FOUND"),
            (
                {"id_usuario": self.usuario_inactivo.id_usuario},
                400,
                "USUARIO_INACTIVE",
            ),
            ({"id_cargo": 9999}, 404, "CARGO_NOT_FOUND"),
            (
                {"id_cargo": self.cargo_inactivo.id_cargo},
                400,
                "CARGO_INACTIVE",
            ),
            ({"id_area": 9999}, 404, "AREA_NOT_FOUND"),
            (
                {"id_area": self.area_inactiva.id_area},
                400,
                "AREA_INACTIVE",
            ),
        ]

        for changes, status, error_code in cases:
            with self.subTest(changes=changes):
                response = self.create_empleado(**changes)
                self.assertEqual(response.status_code, status)
                self.assertEqual(response.get_json()["error_code"], error_code)

    def test_validates_identity_names_hours_and_date(self):
        self.authenticate()
        cases = [
            ({"cedula": ""}, "INVALID_CEDULA"),
            ({"cedula": "1" * 9}, "INVALID_CEDULA"),
            ({"nombres": "  "}, "INVALID_NOMBRES"),
            ({"apellidos": None}, "INVALID_APELLIDOS"),
            ({"horas_contratadas": 0}, "INVALID_HOURS"),
            ({"horas_maximas_semana": "48"}, "INVALID_HOURS"),
            (
                {"horas_contratadas": 49, "horas_maximas_semana": 48},
                "INVALID_HOURS_RANGE",
            ),
            ({"fecha_ingreso": "01/06/2026"}, "INVALID_ENTRY_DATE"),
            ({"fecha_ingreso": "2026-02-30"}, "INVALID_ENTRY_DATE"),
        ]

        for changes, error_code in cases:
            with self.subTest(changes=changes):
                response = self.create_empleado(**changes)
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.get_json()["error_code"], error_code)

    def test_invalid_payload_filter_and_unknown_employee(self):
        self.authenticate()
        self.assertEqual(
            self.client.get("/api/empleados?activo=maybe").status_code,
            400,
        )
        self.assertEqual(
            self.client.post("/api/empleados", json=[]).status_code,
            400,
        )
        self.assertEqual(
            self.client.get("/api/empleados/9999").status_code,
            404,
        )
        self.assertEqual(
            self.client.put(
                "/api/empleados/9999", json={"nombres": "No existe"}
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.patch(
                "/api/empleados/9999/estado", json={"activo": False}
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.patch(
                "/api/empleados/9999/desactivar"
            ).status_code,
            404,
        )


if __name__ == "__main__":
    unittest.main()
