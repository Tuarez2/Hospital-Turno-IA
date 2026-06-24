import os
import sys
import unittest
from datetime import date, time
from decimal import Decimal

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from algorithms.fitness import calcular_fitness
from config import Config
from database.connection import db
from models.cargo import Cargo
from models.disponibilidad import Disponibilidad
from models.empleado import Empleado
from models.horario import Horario
from models.horario_detalle import HorarioDetalle
from models.preferencia_turno import PreferenciaTurno
from models.requerimiento_turno import RequerimientoTurno
from models.rol import Rol
from models.turno import Turno
from models.usuario import Usuario


class AlgoritmoApiTestCase(unittest.TestCase):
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
        self.admin = self._usuario(rol, "admin_algoritmo", "admin.algoritmo@example.com")
        self.cargo = Cargo(nombre="Enfermería", activo=True)
        self.otro_cargo = Cargo(nombre="Medicina", activo=True)
        self.turno = Turno(
            nombre="Mañana",
            hora_inicio=time(6),
            hora_fin=time(14),
            duracion_horas=Decimal("8.00"),
            cruza_medianoche=False,
            activo=True,
        )
        self.turno_noche = Turno(
            nombre="Noche",
            hora_inicio=time(22),
            hora_fin=time(6),
            duracion_horas=Decimal("8.00"),
            cruza_medianoche=True,
            activo=True,
        )
        self.empleado_a = self._empleado(
            rol, self.cargo, "empleado_a", "30000001", activo=True
        )
        self.empleado_b = self._empleado(
            rol, self.cargo, "empleado_b", "30000002", activo=True
        )
        self.empleado_inactivo = self._empleado(
            rol, self.cargo, "empleado_inactivo_ga", "30000003", activo=False
        )
        self.empleado_otro_cargo = self._empleado(
            rol, self.otro_cargo, "medico_ga", "30000004", activo=True
        )
        db.session.add_all(
            [
                rol,
                self.admin,
                self.cargo,
                self.otro_cargo,
                self.turno,
                self.turno_noche,
                self.empleado_a,
                self.empleado_b,
                self.empleado_inactivo,
                self.empleado_otro_cargo,
            ]
        )
        db.session.commit()

        self.client = self.app.test_client()
        with self.client.session_transaction() as session:
            session["_user_id"] = self.admin.get_id()
            session["_fresh"] = True

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    @staticmethod
    def _usuario(rol, nombre, correo):
        usuario = Usuario(
            nombre_usuario=nombre, correo=correo, rol=rol, activo=True
        )
        usuario.set_password("SecurePass123")
        return usuario

    def _empleado(self, rol, cargo, nombre, cedula, activo):
        usuario = self._usuario(rol, nombre, f"{nombre}@example.com")
        return Empleado(
            usuario=usuario,
            cargo=cargo,
            cedula=cedula,
            nombres=nombre,
            apellidos="Prueba",
            activo=activo,
        )

    def _crear_requerimiento(self, cantidad=2, turno=None):
        requerimiento = RequerimientoTurno(
            fecha=date(2026, 7, 1),
            id_turno=(turno or self.turno).id_turno,
            id_cargo=self.cargo.id_cargo,
            cantidad_requerida=cantidad,
            activo=True,
        )
        db.session.add(requerimiento)
        db.session.commit()
        return requerimiento

    def _body(self, **changes):
        body = {
            "nombre": "Horario semana 1 julio 2026",
            "fecha_inicio": "2026-07-01",
            "fecha_fin": "2026-07-07",
            "parametros": {
                "tamano_poblacion": 6,
                "generaciones": 4,
                "probabilidad_cruce": 0.8,
                "probabilidad_mutacion": 0.2,
            },
        }
        body.update(changes)
        return body

    def _generar(self, **changes):
        return self.client.post("/api/horarios/generar", json=self._body(**changes))

    def test_rechaza_generacion_sin_nombre(self):
        body = self._body()
        del body["nombre"]
        response = self.client.post("/api/horarios/generar", json=body)
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "MISSING_FIELDS")

    def test_rechaza_generacion_sin_fecha_inicio(self):
        body = self._body()
        del body["fecha_inicio"]
        response = self.client.post("/api/horarios/generar", json=body)
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "MISSING_FIELDS")

    def test_rechaza_generacion_sin_fecha_fin(self):
        body = self._body()
        del body["fecha_fin"]
        response = self.client.post("/api/horarios/generar", json=body)
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "MISSING_FIELDS")

    def test_rechaza_fecha_fin_menor_que_fecha_inicio(self):
        response = self._generar(
            fecha_inicio="2026-07-07", fecha_fin="2026-07-01"
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "INVALID_DATE_RANGE")

    def test_rechaza_generacion_sin_requerimientos(self):
        response = self._generar()
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.get_json()["error_code"], "NO_ACTIVE_REQUIREMENTS")

    def test_genera_y_persiste_horario_valido(self):
        self._crear_requerimiento(cantidad=2)
        response = self._generar()
        self.assertEqual(response.status_code, 201)
        payload = response.get_json()
        self.assertTrue(payload["success"])
        data = payload["data"]
        self.assertEqual(data["estado"], "GENERADO")
        self.assertIsNotNone(data["fitness_score"])
        self.assertEqual(len(data["detalles"]), 2)
        self.assertEqual(Horario.query.count(), 1)
        self.assertEqual(HorarioDetalle.query.count(), 2)
        persistido = db.session.get(Horario, data["id_horario"])
        self.assertEqual(persistido.estado, "GENERADO")
        self.assertIsNotNone(persistido.fitness_score)

    def test_no_asigna_empleado_inactivo_ni_cargo_incompatible(self):
        self._crear_requerimiento(cantidad=2)
        data = self._generar().get_json()["data"]
        ids = {detalle["id_empleado"] for detalle in data["detalles"]}
        self.assertNotIn(self.empleado_inactivo.id_empleado, ids)
        self.assertNotIn(self.empleado_otro_cargo.id_empleado, ids)
        self.assertTrue(
            all(detalle["id_cargo"] == self.cargo.id_cargo for detalle in data["detalles"])
        )

    def test_no_asigna_empleado_marcado_no_disponible(self):
        self._crear_requerimiento(cantidad=1)
        db.session.add(
            Disponibilidad(
                id_empleado=self.empleado_a.id_empleado,
                fecha=date(2026, 7, 1),
                id_turno=self.turno.id_turno,
                disponible=False,
            )
        )
        db.session.commit()
        detalles = self._generar().get_json()["data"]["detalles"]
        self.assertEqual(len(detalles), 1)
        self.assertEqual(detalles[0]["id_empleado"], self.empleado_b.id_empleado)

    def test_no_duplica_empleado_en_misma_fecha_y_turno(self):
        self._crear_requerimiento(cantidad=3)
        detalles = self._generar().get_json()["data"]["detalles"]
        claves = {
            (d["fecha"], d["id_turno"], d["id_empleado"]) for d in detalles
        }
        self.assertEqual(len(claves), len(detalles))
        self.assertEqual(len(detalles), 2)

    def test_fitness_considera_preferencias_de_turno(self):
        requerimiento = self._crear_requerimiento(cantidad=1)
        preferida = PreferenciaTurno(
            id_empleado=self.empleado_a.id_empleado,
            id_turno=self.turno.id_turno,
            tipo_preferencia="PREFERIDO",
            peso=3,
            activo=True,
        )
        evitar = PreferenciaTurno(
            id_empleado=self.empleado_b.id_empleado,
            id_turno=self.turno.id_turno,
            tipo_preferencia="EVITAR",
            peso=3,
            activo=True,
        )
        asignacion_base = {
            "fecha": "2026-07-01",
            "id_turno": self.turno.id_turno,
            "id_cargo": self.cargo.id_cargo,
            "id_requerimiento": requerimiento.id_requerimiento,
        }
        empleados = [self.empleado_a, self.empleado_b]
        score_preferido, _ = calcular_fitness(
            [{**asignacion_base, "id_empleado": self.empleado_a.id_empleado}],
            [requerimiento],
            empleados,
            [preferida, evitar],
            [self.turno],
        )
        score_evitar, resumen = calcular_fitness(
            [{**asignacion_base, "id_empleado": self.empleado_b.id_empleado}],
            [requerimiento],
            empleados,
            [preferida, evitar],
            [self.turno],
        )
        self.assertGreater(score_preferido, score_evitar)
        self.assertGreater(resumen["componentes"]["preferencias_evitar"], 0)


if __name__ == "__main__":
    unittest.main()
