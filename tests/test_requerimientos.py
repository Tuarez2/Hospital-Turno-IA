"""Pruebas API del módulo de requerimientos.

Este módulo pertenece a la capa de pruebas. Valida reglas globales y por fecha,
resúmenes, filtros y baja lógica.
"""

import os
import sys
import unittest
from datetime import time
from decimal import Decimal

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import Config
from database.connection import db
from models.area import Area
from models.cargo import Cargo
from models.requerimiento_turno import RequerimientoTurno
from models.rol import Rol
from models.turno import Turno
from models.usuario import Usuario


class RequerimientoApiTestCase(unittest.TestCase):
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
            nombre_usuario="admin_requerimientos",
            correo="admin.requerimientos@example.com",
            rol=rol,
            activo=True,
        )
        self.admin.set_password("SecurePass123")
        self.cargo_activo = Cargo(nombre="Enfermería", activo=True)
        self.otro_cargo = Cargo(nombre="Medicina", activo=True)
        self.cargo_inactivo = Cargo(nombre="Archivo", activo=False)
        self.area = Area(nombre="Emergencia", activo=True)
        self.otra_area = Area(nombre="UCI", activo=True)
        self.area_inactiva = Area(nombre="Archivo clínico", activo=False)
        self.turno_activo = self._turno(
            "Mañana", time(6), time(14), activo=True
        )
        self.otro_turno = self._turno(
            "Tarde", time(14), time(22), activo=True
        )
        self.turno_inactivo = self._turno(
            "Noche", time(22), time(6), activo=False, cruza=True
        )
        db.session.add_all(
            [
                rol,
                self.admin,
                self.cargo_activo,
                self.otro_cargo,
                self.cargo_inactivo,
                self.area,
                self.otra_area,
                self.area_inactiva,
                self.turno_activo,
                self.otro_turno,
                self.turno_inactivo,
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
    def _turno(nombre, inicio, fin, activo, cruza=False):
        return Turno(
            nombre=nombre,
            hora_inicio=inicio,
            hora_fin=fin,
            duracion_horas=Decimal("8.00"),
            cruza_medianoche=cruza,
            activo=activo,
        )

    def crear_requerimiento(self, **changes):
        body = {
            "fecha": "2026-07-01",
            "id_turno": self.turno_activo.id_turno,
            "id_cargo": self.cargo_activo.id_cargo,
            "id_area": self.area.id_area,
            "cantidad_requerida": 3,
        }
        body.update(changes)
        return self.client.post("/api/requerimientos", json=body)

    def test_crear_requerimiento_valido(self):
        response = self.crear_requerimiento()

        self.assertEqual(response.status_code, 201)
        data = response.get_json()["data"]
        self.assertEqual(data["fecha"], "2026-07-01")
        self.assertEqual(data["id_area"], self.area.id_area)
        self.assertEqual(data["area_nombre"], self.area.nombre)
        self.assertEqual(data["cantidad_requerida"], 3)
        self.assertTrue(data["activo"])
        self.assertEqual(data["creado_por"], int(self.user_id))
        self.assertEqual(data["actualizado_por"], int(self.user_id))

    def test_crea_requerimiento_global_sin_fecha(self):
        response = self.client.post(
            "/api/requerimientos",
            json={
                "id_turno": self.turno_activo.id_turno,
                "id_cargo": self.cargo_activo.id_cargo,
                "id_area": self.area.id_area,
                "cantidad_requerida": 3,
            },
        )
        self.assertEqual(response.status_code, 201, response.get_json())
        data = response.get_json()["data"]
        self.assertIsNone(data["fecha"])
        self.assertEqual(data["tipo_requerimiento"], "GLOBAL")

    def test_rechaza_requerimiento_sin_id_turno(self):
        response = self.client.post(
            "/api/requerimientos",
            json={
                "fecha": "2026-07-01",
                "id_cargo": self.cargo_activo.id_cargo,
                "cantidad_requerida": 3,
            },
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "MISSING_FIELDS")

    def test_rechaza_requerimiento_sin_id_cargo(self):
        response = self.client.post(
            "/api/requerimientos",
            json={
                "fecha": "2026-07-01",
                "id_turno": self.turno_activo.id_turno,
                "cantidad_requerida": 3,
            },
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "MISSING_FIELDS")

    def test_rechaza_requerimiento_sin_cantidad(self):
        response = self.client.post(
            "/api/requerimientos",
            json={
                "fecha": "2026-07-01",
                "id_turno": self.turno_activo.id_turno,
                "id_cargo": self.cargo_activo.id_cargo,
            },
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "MISSING_FIELDS")

    def test_rechaza_cantidad_igual_a_cero(self):
        response = self.crear_requerimiento(cantidad_requerida=0)
        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.get_json()["error_code"],
            "INVALID_REQUIRED_QUANTITY",
        )

    def test_rechaza_cantidad_negativa(self):
        response = self.crear_requerimiento(cantidad_requerida=-1)
        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.get_json()["error_code"],
            "INVALID_REQUIRED_QUANTITY",
        )

    def test_rechaza_fecha_invalida(self):
        response = self.crear_requerimiento(fecha="01/07/2026")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "INVALID_DATE")

    def test_rechaza_turno_inexistente(self):
        response = self.crear_requerimiento(id_turno=9999)
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.get_json()["error_code"], "TURNO_NOT_FOUND")

    def test_rechaza_turno_inactivo(self):
        response = self.crear_requerimiento(
            id_turno=self.turno_inactivo.id_turno
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "TURNO_INACTIVE")

    def test_rechaza_cargo_inexistente(self):
        response = self.crear_requerimiento(id_cargo=9999)
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.get_json()["error_code"], "CARGO_NOT_FOUND")

    def test_rechaza_cargo_inactivo(self):
        response = self.crear_requerimiento(
            id_cargo=self.cargo_inactivo.id_cargo
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "CARGO_INACTIVE")

    def test_rechaza_area_inexistente_o_inactiva(self):
        cases = [
            (9999, 404, "AREA_NOT_FOUND"),
            (self.area_inactiva.id_area, 400, "AREA_INACTIVE"),
        ]

        for id_area, status, error_code in cases:
            with self.subTest(id_area=id_area):
                response = self.crear_requerimiento(id_area=id_area)
                self.assertEqual(response.status_code, status)
                self.assertEqual(response.get_json()["error_code"], error_code)

    def test_rechaza_duplicado_activo(self):
        self.assertEqual(self.crear_requerimiento().status_code, 201)

        response = self.crear_requerimiento(cantidad_requerida=5)

        self.assertEqual(response.status_code, 409)
        self.assertEqual(
            response.get_json()["error_code"],
            "REQUERIMIENTO_ALREADY_EXISTS",
        )

    def test_permite_mismo_requerimiento_activo_en_fecha_distinta(self):
        self.assertEqual(self.crear_requerimiento().status_code, 201)

        response = self.crear_requerimiento(
            fecha="2026-07-02",
            cantidad_requerida=5,
        )

        self.assertEqual(response.status_code, 201, response.get_json())
        self.assertEqual(response.get_json()["data"]["fecha"], "2026-07-02")

    def test_bloquea_duplicado_activo_en_misma_fecha(self):
        self.assertEqual(self.crear_requerimiento().status_code, 201)

        response = self.crear_requerimiento(
            fecha="2026-07-01",
            cantidad_requerida=5,
        )

        self.assertEqual(response.status_code, 409)
        self.assertEqual(
            response.get_json()["error_code"],
            "REQUERIMIENTO_ALREADY_EXISTS",
        )

    def test_lista_requerimientos(self):
        self.crear_requerimiento()
        self.crear_requerimiento(
            fecha="2026-07-02",
            id_turno=self.otro_turno.id_turno,
        )

        response = self.client.get("/api/requerimientos")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["data"]["total"], 2)

    def test_lista_filtrando_por_fecha(self):
        self.crear_requerimiento()
        esperado = self.crear_requerimiento(
            fecha="2026-07-02",
            id_turno=self.otro_turno.id_turno,
        ).get_json()["data"]

        data = self.client.get(
            "/api/requerimientos?fecha=2026-07-02"
        ).get_json()["data"]

        self.assertEqual(data["total"], 1)
        self.assertEqual(
            data["requerimientos"][0]["id_requerimiento"],
            esperado["id_requerimiento"],
        )

    def test_lista_filtrando_por_rango_de_fechas(self):
        self.crear_requerimiento(fecha="2026-07-01")
        esperado = self.crear_requerimiento(
            fecha="2026-07-03",
            id_turno=self.otro_turno.id_turno,
        ).get_json()["data"]
        self.crear_requerimiento(
            fecha="2026-07-09",
            id_cargo=self.otro_cargo.id_cargo,
        )

        data = self.client.get(
            "/api/requerimientos?fecha_inicio=2026-07-02&fecha_fin=2026-07-04"
        ).get_json()["data"]

        self.assertEqual(data["total"], 1)
        self.assertEqual(
            data["requerimientos"][0]["id_requerimiento"],
            esperado["id_requerimiento"],
        )

    def test_lista_filtrando_por_turno(self):
        self.crear_requerimiento()
        esperado = self.crear_requerimiento(
            id_turno=self.otro_turno.id_turno
        ).get_json()["data"]

        data = self.client.get(
            f"/api/requerimientos?id_turno={self.otro_turno.id_turno}"
        ).get_json()["data"]

        self.assertEqual(data["total"], 1)
        self.assertEqual(
            data["requerimientos"][0]["id_requerimiento"],
            esperado["id_requerimiento"],
        )

    def test_lista_filtrando_por_cargo(self):
        self.crear_requerimiento()
        esperado = self.crear_requerimiento(
            id_cargo=self.otro_cargo.id_cargo
        ).get_json()["data"]

        data = self.client.get(
            f"/api/requerimientos?id_cargo={self.otro_cargo.id_cargo}"
        ).get_json()["data"]

        self.assertEqual(data["total"], 1)
        self.assertEqual(
            data["requerimientos"][0]["id_requerimiento"],
            esperado["id_requerimiento"],
        )

    def test_lista_filtrando_por_area(self):
        self.crear_requerimiento()
        esperado = self.crear_requerimiento(
            fecha="2026-07-02",
            id_area=self.otra_area.id_area,
        ).get_json()["data"]

        data = self.client.get(
            f"/api/requerimientos?id_area={self.otra_area.id_area}"
        ).get_json()["data"]

        self.assertEqual(data["total"], 1)
        self.assertEqual(
            data["requerimientos"][0]["id_requerimiento"],
            esperado["id_requerimiento"],
        )

    def test_resumen_agrupa_por_fecha_area_y_turno(self):
        self.crear_requerimiento(cantidad_requerida=2)
        self.crear_requerimiento(
            id_cargo=self.otro_cargo.id_cargo,
            cantidad_requerida=4,
        )
        self.crear_requerimiento(
            fecha="2026-07-02",
            id_turno=self.otro_turno.id_turno,
            cantidad_requerida=1,
        )

        response = self.client.get(
            f"/api/requerimientos/resumen?fecha_inicio=2026-07-01"
            f"&fecha_fin=2026-07-01&id_area={self.area.id_area}"
            f"&id_turno={self.turno_activo.id_turno}"
        )

        self.assertEqual(response.status_code, 200, response.get_json())
        data = response.get_json()["data"]
        self.assertEqual(data["total_grupos"], 1)
        self.assertEqual(data["total_registros"], 2)
        grupo = data["resumen"][0]
        self.assertEqual(grupo["fecha"], "2026-07-01")
        self.assertEqual(grupo["area"], self.area.nombre)
        self.assertEqual(grupo["turno"], self.turno_activo.nombre)
        self.assertEqual(grupo["total_cargos"], 2)
        self.assertEqual(grupo["total_personal_requerido"], 6)
        self.assertEqual(len(grupo["detalles"]), 2)

    def test_obtiene_requerimiento_por_id(self):
        creado = self.crear_requerimiento().get_json()["data"]

        response = self.client.get(
            f"/api/requerimientos/{creado['id_requerimiento']}"
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.get_json()["data"]["id_requerimiento"],
            creado["id_requerimiento"],
        )

    def test_actualiza_requerimiento(self):
        creado = self.crear_requerimiento().get_json()["data"]

        response = self.client.put(
            f"/api/requerimientos/{creado['id_requerimiento']}",
            json={"fecha": "2026-07-03", "cantidad_requerida": 6},
        )

        self.assertEqual(response.status_code, 200)
        data = response.get_json()["data"]
        self.assertEqual(data["fecha"], "2026-07-03")
        self.assertEqual(data["cantidad_requerida"], 6)
        self.assertEqual(data["actualizado_por"], int(self.user_id))

    def test_desactiva_con_baja_logica(self):
        creado = self.crear_requerimiento().get_json()["data"]

        response = self.client.patch(
            f"/api/requerimientos/{creado['id_requerimiento']}/desactivar"
        )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.get_json()["data"]["activo"])
        persistido = db.session.get(
            RequerimientoTurno,
            creado["id_requerimiento"],
        )
        self.assertIsNotNone(persistido)
        self.assertFalse(persistido.activo)
        self.assertEqual(
            self.client.get("/api/requerimientos").get_json()["data"][
                "total"
            ],
            0,
        )
        self.assertEqual(
            self.client.get(
                "/api/requerimientos?activo=false"
            ).get_json()["data"]["total"],
            1,
        )

    def test_permite_nuevo_requerimiento_tras_desactivar_anterior(self):
        creado = self.crear_requerimiento().get_json()["data"]
        self.client.patch(
            f"/api/requerimientos/{creado['id_requerimiento']}/desactivar"
        )

        response = self.crear_requerimiento(cantidad_requerida=4)

        self.assertEqual(response.status_code, 201)
        self.assertNotEqual(
            response.get_json()["data"]["id_requerimiento"],
            creado["id_requerimiento"],
        )

    def test_requerimiento_inexistente_retorna_404(self):
        requests = [
            ("get", "/api/requerimientos/999", None),
            ("put", "/api/requerimientos/999", {"cantidad_requerida": 2}),
            ("patch", "/api/requerimientos/999/desactivar", None),
        ]
        for method, path, body in requests:
            with self.subTest(method=method):
                response = getattr(self.client, method)(path, json=body)
                self.assertEqual(response.status_code, 404)
                self.assertEqual(
                    response.get_json()["error_code"],
                    "REQUERIMIENTO_NOT_FOUND",
                )


if __name__ == "__main__":
    unittest.main()
