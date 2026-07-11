"""Prueba de integración del flujo completo de generación de horarios.

Se ejecuta contra SQLite en memoria para no modificar la base configurada en
``.env``. La petición entra por el endpoint HTTP real y comprueba el resultado
persistido por SQLAlchemy.
"""

import json
import os
import sys
import unittest
from datetime import date, time, timedelta
from decimal import Decimal


sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import Config
from database.connection import db
from models.area import Area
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


class FlujoCompletoBackendTestCase(unittest.TestCase):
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
        with self.client.session_transaction() as session:
            session["_user_id"] = self.admin.get_id()
            session["_fresh"] = True

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    @staticmethod
    def _usuario(rol, nombre, correo, activo=True):
        # La autenticación se establece mediante la sesión de Flask. Un valor
        # no nulo evita gastar tiempo calculando hashes en una prueba que no
        # pretende volver a probar el login.
        return Usuario(
            rol=rol,
            nombre_usuario=nombre,
            correo=correo,
            password_hash="hash-solo-para-pruebas",
            activo=activo,
        )

    def _empleado(self, cargo, indice, activo=True):
        usuario = self._usuario(
            self.rol_empleado,
            f"empleado_flujo_{indice}",
            f"empleado.flujo.{indice}@example.com",
        )
        return Empleado(
            usuario=usuario,
            cargo=cargo,
            area=self.area,
            cedula=f"900000{indice}",
            nombres=f"Empleado {indice}",
            apellidos="Flujo",
            horas_contratadas=Decimal("40.00"),
            horas_maximas_semana=Decimal("48.00"),
            fecha_ingreso=date(2026, 1, 15),
            activo=activo,
        )

    def _crear_datos_base(self):
        self.rol_admin = Rol(nombre="Administrador", activo=True)
        self.rol_planificador = Rol(nombre="Planificador", activo=True)
        self.rol_empleado = Rol(nombre="Empleado", activo=True)
        self.admin = self._usuario(
            self.rol_admin, "admin_flujo", "admin.flujo@example.com"
        )
        self.planificador = self._usuario(
            self.rol_planificador,
            "planificador_flujo",
            "planificador.flujo@example.com",
        )

        self.cargo_enfermero = Cargo(nombre="Enfermero", activo=True)
        self.cargo_auxiliar = Cargo(nombre="Auxiliar", activo=True)
        self.cargo_medico = Cargo(nombre="Médico", activo=True)
        self.area = Area(nombre="Emergencia Flujo", activo=True)

        self.turno_manana = Turno(
            nombre="Mañana",
            hora_inicio=time(6),
            hora_fin=time(14),
            duracion_horas=Decimal("8.00"),
            cruza_medianoche=False,
            activo=True,
        )
        self.turno_tarde = Turno(
            nombre="Tarde",
            hora_inicio=time(14),
            hora_fin=time(22),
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

        self.enfermero_1 = self._empleado(self.cargo_enfermero, 1)
        self.enfermero_2 = self._empleado(self.cargo_enfermero, 2)
        self.auxiliar_1 = self._empleado(self.cargo_auxiliar, 3)
        self.auxiliar_2 = self._empleado(self.cargo_auxiliar, 4)
        self.medico_1 = self._empleado(self.cargo_medico, 5)
        self.empleado_inactivo = self._empleado(
            self.cargo_enfermero, 6, activo=False
        )

        db.session.add_all(
            [
                self.rol_admin,
                self.rol_planificador,
                self.rol_empleado,
                self.admin,
                self.planificador,
                self.cargo_enfermero,
                self.cargo_auxiliar,
                self.cargo_medico,
                self.area,
                self.turno_manana,
                self.turno_tarde,
                self.turno_noche,
                self.enfermero_1,
                self.enfermero_2,
                self.auxiliar_1,
                self.auxiliar_2,
                self.medico_1,
                self.empleado_inactivo,
            ]
        )
        db.session.commit()

        self.fecha_inicio = date(2026, 7, 1)
        self.fecha_fin = date(2026, 7, 3)
        turnos = [self.turno_manana]
        cargos = [
            self.cargo_enfermero,
            self.cargo_auxiliar,
            self.cargo_medico,
        ]
        requerimientos = []
        for desplazamiento in range(3):
            fecha = self.fecha_inicio + timedelta(days=desplazamiento)
            for turno in turnos:
                for cargo in cargos:
                    requerimientos.append(
                        RequerimientoTurno(
                            fecha=fecha,
                            id_turno=turno.id_turno,
                            id_cargo=cargo.id_cargo,
                            id_area=self.area.id_area,
                            cantidad_requerida=1,
                            activo=True,
                            creado_por=self.admin.id_usuario,
                            actualizado_por=self.admin.id_usuario,
                        )
                    )

        disponibilidades = [
            Disponibilidad(
                id_empleado=self.enfermero_1.id_empleado,
                fecha=self.fecha_inicio,
                id_turno=self.turno_manana.id_turno,
                disponible=False,
                motivo="Cita médica",
            ),
            Disponibilidad(
                id_empleado=self.enfermero_2.id_empleado,
                fecha=self.fecha_inicio,
                id_turno=self.turno_manana.id_turno,
                disponible=True,
                motivo="Disponibilidad confirmada",
            ),
        ]
        preferencias = [
            PreferenciaTurno(
                id_empleado=self.enfermero_1.id_empleado,
                id_turno=self.turno_tarde.id_turno,
                tipo_preferencia="PREFERIDO",
                peso=3,
                activo=True,
            ),
            PreferenciaTurno(
                id_empleado=self.auxiliar_1.id_empleado,
                id_turno=self.turno_noche.id_turno,
                tipo_preferencia="EVITAR",
                peso=2,
                activo=True,
            ),
        ]
        db.session.add_all(requerimientos + disponibilidades + preferencias)
        db.session.commit()

    def test_flujo_completo_genera_y_persiste_horario_valido(self):
        response = self.client.post(
            "/api/ia/generar-horario",
            json={
                "nombre": "Horario backend 1 al 3 de julio de 2026",
                "fecha_inicio": self.fecha_inicio.isoformat(),
                "fecha_fin": self.fecha_fin.isoformat(),
                "id_area": self.area.id_area,
                "guardar_resultado": True,
                "tamano_poblacion": 8,
                "generaciones": 5,
                "probabilidad_mutacion": 0.2,
                "elite_size": 1,
            },
        )

        self.assertEqual(response.status_code, 200, response.get_json())
        payload = response.get_json()
        self.assertTrue(payload["success"])
        self.assertIn("id_horario", payload["data"])

        id_horario = payload["data"]["id_horario"]
        horario = db.session.get(Horario, id_horario)
        self.assertIsNotNone(horario)
        self.assertEqual(horario.estado, "GENERADO")
        self.assertIsNotNone(horario.fitness_score)
        self.assertIsNotNone(horario.penalizaciones)

        penalizaciones = json.loads(horario.penalizaciones)
        self.assertIn("componentes", penalizaciones)
        self.assertIn("metricas", penalizaciones)
        self.assertIn("conflictos", penalizaciones)

        detalles = HorarioDetalle.query.filter_by(id_horario=id_horario).all()
        self.assertGreater(len(detalles), 0)
        self.assertEqual(
            len(detalles),
            sum(r.cantidad_requerida for r in RequerimientoTurno.query.all()),
        )

        claves = set()
        for detalle in detalles:
            empleado = db.session.get(Empleado, detalle.id_empleado)
            self.assertTrue(empleado.activo)
            self.assertEqual(empleado.id_cargo, detalle.id_cargo)
            clave = (detalle.fecha, detalle.id_turno, detalle.id_empleado)
            self.assertNotIn(clave, claves)
            claves.add(clave)

        self.assertNotIn(
            self.empleado_inactivo.id_empleado,
            {detalle.id_empleado for detalle in detalles},
        )
        self.assertFalse(
            any(
                detalle.fecha == self.fecha_inicio
                and detalle.id_turno == self.turno_manana.id_turno
                and detalle.id_empleado == self.enfermero_1.id_empleado
                for detalle in detalles
            )
        )


if __name__ == "__main__":
    unittest.main()
