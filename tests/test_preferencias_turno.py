"""Pruebas API del módulo de preferencias de turno.

Este módulo pertenece a la capa de pruebas. Cubre preferencias activas,
duplicados lógicos y filtros usados por la IA.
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
from models.preferencia_turno import PreferenciaTurno
from models.rol import Rol
from models.turno import Turno
from models.usuario import Usuario


class PreferenciaTurnoApiTestCase(unittest.TestCase):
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
        self.admin = self._usuario(
            rol,
            "admin_preferencias",
            "admin.preferencias@example.com",
        )
        usuario_activo = self._usuario(
            rol,
            "empleado_preferencias",
            "empleado.preferencias@example.com",
        )
        usuario_secundario = self._usuario(
            rol,
            "empleado_secundario",
            "empleado.secundario@example.com",
        )
        usuario_inactivo = self._usuario(
            rol,
            "empleado_inactivo_preferencias",
            "empleado.inactivo.preferencias@example.com",
        )
        cargo = Cargo(nombre="Enfermería", activo=True)
        self.empleado_activo = Empleado(
            usuario=usuario_activo,
            cargo=cargo,
            cedula="10000001",
            nombres="Ana",
            apellidos="Pérez",
            activo=True,
        )
        self.otro_empleado = Empleado(
            usuario=usuario_secundario,
            cargo=cargo,
            cedula="10000002",
            nombres="Carlos",
            apellidos="Ruiz",
            activo=True,
        )
        self.empleado_inactivo = Empleado(
            usuario=usuario_inactivo,
            cargo=cargo,
            cedula="10000003",
            nombres="Luis",
            apellidos="Gómez",
            activo=False,
        )
        self.turno_manana = self._turno(
            "Mañana", time(6), time(14), activo=True
        )
        self.turno_tarde = self._turno(
            "Tarde", time(14), time(22), activo=True
        )
        self.turno_noche = self._turno(
            "Noche", time(22), time(6), activo=False, cruza=True
        )
        db.session.add_all(
            [
                rol,
                self.admin,
                usuario_activo,
                usuario_secundario,
                usuario_inactivo,
                cargo,
                self.empleado_activo,
                self.otro_empleado,
                self.empleado_inactivo,
                self.turno_manana,
                self.turno_tarde,
                self.turno_noche,
            ]
        )
        db.session.commit()

        self.client = self.app.test_client()
        self.user_id = self.admin.get_id()
        with self.client.session_transaction() as session:
            session["_user_id"] = self.user_id
            session["_fresh"] = True

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    @staticmethod
    def _usuario(rol, nombre, correo):
        usuario = Usuario(
            nombre_usuario=nombre,
            correo=correo,
            rol=rol,
            activo=True,
        )
        usuario.set_password("SecurePass123")
        return usuario

    @staticmethod
    def _turno(nombre, inicio, fin, activo, cruza=False):
        return Turno(
            nombre=nombre,
            hora_inicio=inicio,
            hora_fin=fin,
            duracion_horas=Decimal("8.00"),
            cruza_medianoche=cruza,
            activo=activo,
        )

    def crear_preferencia(self, **changes):
        body = {
            "id_empleado": self.empleado_activo.id_empleado,
            "id_turno": self.turno_manana.id_turno,
            "tipo_preferencia": "PREFERIDO",
            "peso": 3,
        }
        body.update(changes)
        return self.client.post("/api/preferencias-turno", json=body)

    def test_crea_preferencia_valida_preferido(self):
        response = self.crear_preferencia()

        self.assertEqual(response.status_code, 201)
        data = response.get_json()["data"]
        self.assertEqual(data["tipo_preferencia"], "PREFERIDO")
        self.assertEqual(data["peso"], 3)
        self.assertTrue(data["activo"])
        self.assertEqual(data["creado_por"], int(self.user_id))
        self.assertEqual(data["actualizado_por"], int(self.user_id))

    def test_contrato_api_preferencia_persistida_solo_usa_campos_reales(self):
        body = {
            "id_empleado": self.empleado_activo.id_empleado,
            "id_turno": self.turno_manana.id_turno,
            "tipo_preferencia": "PREFERIDO",
            "peso": 3,
        }

        response = self.client.post("/api/preferencias-turno", json=body)

        self.assertEqual(response.status_code, 201)
        data = response.get_json()["data"]
        self.assertEqual(set(body), {"id_empleado", "id_turno", "tipo_preferencia", "peso"})
        self.assertEqual(data["tipo_preferencia"], "PREFERIDO")
        self.assertEqual(data["peso"], 3)

    def test_crea_preferencia_valida_evitar(self):
        response = self.crear_preferencia(
            id_turno=self.turno_tarde.id_turno,
            tipo_preferencia="EVITAR",
            peso=2,
        )

        self.assertEqual(response.status_code, 201)
        data = response.get_json()["data"]
        self.assertEqual(data["tipo_preferencia"], "EVITAR")
        self.assertEqual(data["peso"], 2)

    def test_rechaza_campos_obligatorios_faltantes(self):
        body = {
            "id_empleado": self.empleado_activo.id_empleado,
            "id_turno": self.turno_manana.id_turno,
            "tipo_preferencia": "PREFERIDO",
            "peso": 3,
        }
        for field in body:
            with self.subTest(field=field):
                incomplete = dict(body)
                incomplete.pop(field)
                response = self.client.post(
                    "/api/preferencias-turno",
                    json=incomplete,
                )
                self.assertEqual(response.status_code, 400)
                self.assertEqual(
                    response.get_json()["error_code"],
                    "MISSING_FIELDS",
                )

    def test_rechaza_tipo_preferencia_invalido(self):
        response = self.crear_preferencia(tipo_preferencia="INDIFERENTE")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.get_json()["error_code"],
            "INVALID_PREFERENCE_TYPE",
        )

    def test_rechaza_peso_cero(self):
        response = self.crear_preferencia(peso=0)

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "INVALID_WEIGHT")

    def test_rechaza_peso_negativo(self):
        response = self.crear_preferencia(peso=-1)

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "INVALID_WEIGHT")

    def test_rechaza_empleado_inexistente(self):
        response = self.crear_preferencia(id_empleado=9999)

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.get_json()["error_code"], "EMPLEADO_NOT_FOUND")

    def test_rechaza_empleado_inactivo(self):
        response = self.crear_preferencia(
            id_empleado=self.empleado_inactivo.id_empleado
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "EMPLEADO_INACTIVE")

    def test_rechaza_turno_inexistente(self):
        response = self.crear_preferencia(id_turno=9999)

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.get_json()["error_code"], "TURNO_NOT_FOUND")

    def test_rechaza_turno_inactivo(self):
        response = self.crear_preferencia(id_turno=self.turno_noche.id_turno)

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "TURNO_INACTIVE")

    def test_rechaza_duplicado_activo(self):
        self.assertEqual(self.crear_preferencia().status_code, 201)

        response = self.crear_preferencia(tipo_preferencia="EVITAR", peso=1)

        self.assertEqual(response.status_code, 409)
        self.assertEqual(
            response.get_json()["error_code"],
            "PREFERENCIA_ALREADY_EXISTS",
        )

    def test_lista_preferencias(self):
        self.crear_preferencia()
        self.crear_preferencia(
            id_empleado=self.otro_empleado.id_empleado,
            id_turno=self.turno_tarde.id_turno,
            tipo_preferencia="EVITAR",
        )

        response = self.client.get("/api/preferencias-turno")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["data"]["total"], 2)

    def test_lista_filtrando_por_empleado(self):
        self.crear_preferencia()
        esperado = self.crear_preferencia(
            id_empleado=self.otro_empleado.id_empleado
        ).get_json()["data"]

        data = self.client.get(
            "/api/preferencias-turno"
            f"?id_empleado={self.otro_empleado.id_empleado}"
        ).get_json()["data"]

        self.assertEqual(data["total"], 1)
        self.assertEqual(
            data["preferencias"][0]["id_preferencia"],
            esperado["id_preferencia"],
        )

    def test_lista_filtrando_por_turno(self):
        self.crear_preferencia()
        esperado = self.crear_preferencia(
            id_turno=self.turno_tarde.id_turno
        ).get_json()["data"]

        data = self.client.get(
            f"/api/preferencias-turno?id_turno={self.turno_tarde.id_turno}"
        ).get_json()["data"]

        self.assertEqual(data["total"], 1)
        self.assertEqual(
            data["preferencias"][0]["id_preferencia"],
            esperado["id_preferencia"],
        )

    def test_lista_filtrando_por_tipo(self):
        self.crear_preferencia()
        esperado = self.crear_preferencia(
            id_turno=self.turno_tarde.id_turno,
            tipo_preferencia="EVITAR",
        ).get_json()["data"]

        data = self.client.get(
            "/api/preferencias-turno?tipo_preferencia=EVITAR"
        ).get_json()["data"]

        self.assertEqual(data["total"], 1)
        self.assertEqual(
            data["preferencias"][0]["id_preferencia"],
            esperado["id_preferencia"],
        )

    def test_obtiene_preferencia_por_id(self):
        creada = self.crear_preferencia().get_json()["data"]

        response = self.client.get(
            f"/api/preferencias-turno/{creada['id_preferencia']}"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.get_json()["data"]["id_preferencia"],
            creada["id_preferencia"],
        )

    def test_actualiza_preferencia(self):
        creada = self.crear_preferencia().get_json()["data"]

        response = self.client.put(
            f"/api/preferencias-turno/{creada['id_preferencia']}",
            json={"tipo_preferencia": "EVITAR", "peso": 2},
        )

        self.assertEqual(response.status_code, 200)
        data = response.get_json()["data"]
        self.assertEqual(data["tipo_preferencia"], "EVITAR")
        self.assertEqual(data["peso"], 2)
        self.assertEqual(data["actualizado_por"], int(self.user_id))

    def test_desactiva_preferencia_con_baja_logica(self):
        creada = self.crear_preferencia().get_json()["data"]

        response = self.client.patch(
            f"/api/preferencias-turno/{creada['id_preferencia']}/desactivar"
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.get_json()["data"]["activo"])
        persistida = db.session.get(
            PreferenciaTurno,
            creada["id_preferencia"],
        )
        self.assertIsNotNone(persistida)
        self.assertFalse(persistida.activo)
        self.assertEqual(
            self.client.get("/api/preferencias-turno").get_json()["data"][
                "total"
            ],
            0,
        )
        self.assertEqual(
            self.client.get(
                "/api/preferencias-turno?activo=false"
            ).get_json()["data"]["total"],
            1,
        )

    def test_permite_nueva_preferencia_tras_desactivar_anterior(self):
        creada = self.crear_preferencia().get_json()["data"]
        self.client.patch(
            f"/api/preferencias-turno/{creada['id_preferencia']}/desactivar"
        )

        response = self.crear_preferencia(tipo_preferencia="EVITAR", peso=1)

        self.assertEqual(response.status_code, 201)
        self.assertNotEqual(
            response.get_json()["data"]["id_preferencia"],
            creada["id_preferencia"],
        )

    def test_preferencia_inexistente_retorna_404(self):
        requests = [
            ("get", "/api/preferencias-turno/999", None),
            ("put", "/api/preferencias-turno/999", {"peso": 2}),
            ("patch", "/api/preferencias-turno/999/desactivar", None),
        ]
        for method, path, body in requests:
            with self.subTest(method=method):
                response = getattr(self.client, method)(path, json=body)
                self.assertEqual(response.status_code, 404)
                self.assertEqual(
                    response.get_json()["error_code"],
                    "PREFERENCIA_NOT_FOUND",
                )


if __name__ == "__main__":
    unittest.main()
