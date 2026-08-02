"""Pruebas API del módulo de disponibilidad.

Este módulo pertenece a la capa de pruebas. Cubre filtros, unicidad y validación
de reglas administrativas por empleado, fecha y turno.
"""

import os
import sys
import unittest
from datetime import time
from decimal import Decimal

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import Config
from database.connection import db
from models.cargo import Cargo
from models.empleado import Empleado
from models.rol import Rol
from models.turno import Turno
from models.usuario import Usuario


class DisponibilidadApiTestCase(unittest.TestCase):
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
        self.admin = Usuario(
            nombre_usuario="admin_disponibilidades",
            correo="admin.disponibilidades@example.com",
            rol=rol,
            activo=True,
        )
        usuario_activo = Usuario(
            nombre_usuario="empleado_activo",
            correo="empleado.activo@example.com",
            rol=rol,
            activo=True,
        )
        usuario_inactivo = Usuario(
            nombre_usuario="empleado_inactivo",
            correo="empleado.inactivo@example.com",
            rol=rol,
            activo=True,
        )
        for usuario in (
            self.admin,
            usuario_activo,
            usuario_inactivo,
        ):
            usuario.set_password("SecurePass123")

        cargo = Cargo(nombre="Enfermería", activo=True)
        self.empleado_activo = Empleado(
            usuario=usuario_activo,
            cargo=cargo,
            cedula="10000001",
            nombres="Ana",
            apellidos="Pérez",
            activo=True,
        )
        self.empleado_inactivo = Empleado(
            usuario=usuario_inactivo,
            cargo=cargo,
            cedula="10000002",
            nombres="Luis",
            apellidos="Gómez",
            activo=False,
        )
        self.turno_activo = Turno(
            nombre="Mañana",
            hora_inicio=time(6, 0),
            hora_fin=time(14, 0),
            duracion_horas=Decimal("8.00"),
            cruza_medianoche=False,
            activo=True,
        )
        self.turno_inactivo = Turno(
            nombre="Noche",
            hora_inicio=time(22, 0),
            hora_fin=time(6, 0),
            duracion_horas=Decimal("8.00"),
            cruza_medianoche=True,
            activo=False,
        )
        db.session.add_all(
            [
                rol,
                self.admin,
                usuario_activo,
                usuario_inactivo,
                cargo,
                self.empleado_activo,
                self.empleado_inactivo,
                self.turno_activo,
                self.turno_inactivo,
            ]
        )
        db.session.commit()

        self.client = self.app.test_client()
        self.user_id = self.admin.get_id()
        self.authenticate()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def authenticate(self):
        with self.client.session_transaction() as session:
            session["_user_id"] = self.user_id
            session["_fresh"] = True

    def create_disponibilidad(self, **changes):
        body = {
            "id_empleado": self.empleado_activo.id_empleado,
            "id_turno": self.turno_activo.id_turno,
            "fecha": "2026-07-01",
            "disponible": False,
            "motivo": "Permiso médico",
        }
        body.update(changes)
        return self.client.post("/api/disponibilidades", json=body)

    def test_crear_disponibilidad_valida(self):
        response = self.create_disponibilidad()

        self.assertEqual(response.status_code, 201)
        data = response.get_json()["data"]
        self.assertEqual(data["fecha"], "2026-07-01")
        self.assertFalse(data["disponible"])
        self.assertEqual(data["motivo"], "Permiso médico")
        self.assertEqual(data["creado_por"], int(self.user_id))
        self.assertEqual(data["actualizado_por"], int(self.user_id))

    def test_rechaza_disponibilidad_sin_id_empleado(self):
        body = {
            "id_turno": self.turno_activo.id_turno,
            "fecha": "2026-07-01",
        }

        response = self.client.post("/api/disponibilidades", json=body)

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "MISSING_FIELDS")

    def test_rechaza_disponibilidad_sin_id_turno(self):
        body = {
            "id_empleado": self.empleado_activo.id_empleado,
            "fecha": "2026-07-01",
        }

        response = self.client.post("/api/disponibilidades", json=body)

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "MISSING_FIELDS")

    def test_rechaza_disponibilidad_sin_fecha(self):
        body = {
            "id_empleado": self.empleado_activo.id_empleado,
            "id_turno": self.turno_activo.id_turno,
        }

        response = self.client.post("/api/disponibilidades", json=body)

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "MISSING_FIELDS")

    def test_rechaza_empleado_inexistente(self):
        response = self.create_disponibilidad(id_empleado=9999)

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.get_json()["error_code"], "EMPLEADO_NOT_FOUND")

    def test_rechaza_empleado_inactivo(self):
        response = self.create_disponibilidad(
            id_empleado=self.empleado_inactivo.id_empleado
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "EMPLEADO_INACTIVE")

    def test_rechaza_turno_inexistente(self):
        response = self.create_disponibilidad(id_turno=9999)

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.get_json()["error_code"], "TURNO_NOT_FOUND")

    def test_rechaza_turno_inactivo(self):
        response = self.create_disponibilidad(
            id_turno=self.turno_inactivo.id_turno
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "TURNO_INACTIVE")

    def test_rechaza_disponibilidad_duplicada(self):
        self.assertEqual(self.create_disponibilidad().status_code, 201)

        response = self.create_disponibilidad(motivo="Otro motivo")

        self.assertEqual(response.status_code, 409)
        self.assertEqual(
            response.get_json()["error_code"],
            "DISPONIBILIDAD_ALREADY_EXISTS",
        )

    def test_lista_disponibilidades(self):
        self.create_disponibilidad()
        self.create_disponibilidad(fecha="2026-07-02")

        response = self.client.get("/api/disponibilidades")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["data"]["total"], 2)

    def test_lista_disponibilidades_filtrando_por_empleado(self):
        self.create_disponibilidad()

        response = self.client.get(
            "/api/disponibilidades",
            query_string={"id_empleado": self.empleado_activo.id_empleado},
        )

        self.assertEqual(response.status_code, 200)
        data = response.get_json()["data"]
        self.assertEqual(data["total"], 1)
        self.assertEqual(
            data["disponibilidades"][0]["id_empleado"],
            self.empleado_activo.id_empleado,
        )

    def test_lista_disponibilidades_filtrando_por_fecha(self):
        self.create_disponibilidad()
        self.create_disponibilidad(fecha="2026-07-02")

        response = self.client.get(
            "/api/disponibilidades?fecha=2026-07-02"
        )

        self.assertEqual(response.status_code, 200)
        data = response.get_json()["data"]
        self.assertEqual(data["total"], 1)
        self.assertEqual(data["disponibilidades"][0]["fecha"], "2026-07-02")

    def test_obtiene_disponibilidad_por_id(self):
        created = self.create_disponibilidad().get_json()["data"]

        response = self.client.get(
            f"/api/disponibilidades/{created['id_disponibilidad']}"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.get_json()["data"]["id_disponibilidad"],
            created["id_disponibilidad"],
        )

    def test_actualiza_disponibilidad(self):
        created = self.create_disponibilidad().get_json()["data"]

        response = self.client.put(
            f"/api/disponibilidades/{created['id_disponibilidad']}",
            json={
                "disponible": True,
                "motivo": None,
                "fecha": "2026-07-03",
            },
        )

        self.assertEqual(response.status_code, 200)
        data = response.get_json()["data"]
        self.assertTrue(data["disponible"])
        self.assertIsNone(data["motivo"])
        self.assertEqual(data["fecha"], "2026-07-03")
        self.assertEqual(data["actualizado_por"], int(self.user_id))

    def test_crear_y_editar_disponibilidad_conserva_fecha_explicita(self):
        created = self.create_disponibilidad(fecha="2026-07-10").get_json()["data"]

        response = self.client.put(
            f"/api/disponibilidades/{created['id_disponibilidad']}",
            json={
                "id_empleado": self.empleado_activo.id_empleado,
                "id_turno": self.turno_activo.id_turno,
                "fecha": "2026-07-10",
                "disponible": True,
                "motivo": "Ajuste sin mover fecha",
            },
        )

        self.assertEqual(response.status_code, 200)
        data = response.get_json()["data"]
        self.assertEqual(created["fecha"], "2026-07-10")
        self.assertEqual(data["fecha"], "2026-07-10")

    def test_elimina_disponibilidad_y_deja_de_encontrarla(self):
        created = self.create_disponibilidad().get_json()["data"]
        path = f"/api/disponibilidades/{created['id_disponibilidad']}"

        deleted = self.client.delete(path)
        missing = self.client.get(path)

        self.assertEqual(deleted.status_code, 200)
        self.assertEqual(missing.status_code, 404)
        self.assertEqual(
            missing.get_json()["error_code"],
            "DISPONIBILIDAD_NOT_FOUND",
        )

    def test_rechaza_fecha_y_filtros_invalidos(self):
        invalid_date = self.create_disponibilidad(fecha="01/07/2026")
        invalid_available = self.client.get(
            "/api/disponibilidades?disponible=quizas"
        )

        self.assertEqual(invalid_date.status_code, 400)
        self.assertEqual(invalid_date.get_json()["error_code"], "INVALID_DATE")
        self.assertEqual(invalid_available.status_code, 400)

    def test_actualizar_y_eliminar_inexistentes_retorna_404(self):
        updated = self.client.put(
            "/api/disponibilidades/9999",
            json={"motivo": "No existe"},
        )
        deleted = self.client.delete("/api/disponibilidades/9999")

        self.assertEqual(updated.status_code, 404)
        self.assertEqual(deleted.status_code, 404)


if __name__ == "__main__":
    unittest.main()
