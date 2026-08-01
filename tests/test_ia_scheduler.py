"""Pruebas unitarias del planificador IA.

Este módulo pertenece a la capa de pruebas. Evalúa fitness, restricciones y
estructura básica de propuestas del algoritmo.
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
from models.disponibilidad import Disponibilidad
from models.empleado import Empleado
from models.requerimiento_turno import RequerimientoTurno
from models.rol import Rol
from models.turno import Turno
from models.usuario import Usuario
from services.ia.evaluacion import evaluar_horario
from services.ia.horario_ia_service import HorarioIAService
from services.ia.reglas_generacion import default_generation_rules


class IaSchedulerTestCase(unittest.TestCase):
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

        self.rol = Rol(nombre="Administrador", descripcion="Rol para pruebas")
        self.admin = self._usuario("admin_ia", "admin.ia@example.com")
        self.area = Area(nombre="Emergencia IA", activo=True)
        self.cargo = Cargo(nombre="Enfermero/a", activo=True)
        self.turno = Turno(
            nombre="Manana",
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
        self.empleado_a = self._empleado("empleado_ia_a", "41000001", True)
        self.empleado_b = self._empleado("empleado_ia_b", "41000002", True)
        self.empleado_inactivo = self._empleado(
            "empleado_ia_inactivo", "41000003", False
        )
        db.session.add_all(
            [
                self.rol,
                self.admin,
                self.area,
                self.cargo,
                self.turno,
                self.turno_noche,
                self.empleado_a,
                self.empleado_b,
                self.empleado_inactivo,
            ]
        )
        db.session.commit()

        self.requerimiento = RequerimientoTurno(
            fecha=date(2026, 7, 1),
            id_turno=self.turno.id_turno,
            id_cargo=self.cargo.id_cargo,
            id_area=self.area.id_area,
            cantidad_requerida=1,
            activo=True,
        )
        db.session.add(self.requerimiento)
        db.session.commit()

        self.client = self.app.test_client()
        with self.client.session_transaction() as session:
            session["_user_id"] = self.admin.get_id()
            session["_fresh"] = True

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def _usuario(self, nombre, correo):
        usuario = Usuario(
            nombre_usuario=nombre,
            correo=correo,
            rol=self.rol,
            activo=True,
        )
        usuario.set_password("SecurePass123")
        return usuario

    def _empleado(self, nombre, cedula, activo):
        return Empleado(
            usuario=self._usuario(nombre, f"{nombre}@example.com"),
            cargo=self.cargo,
            area=self.area,
            cedula=cedula,
            nombres=nombre,
            apellidos="Prueba",
            horas_maximas_semana=Decimal("48.00"),
            activo=activo,
        )

    def _datos(self, *, turnos=None, reglas=None, requerimientos=None):
        return {
            "empleados": [self.empleado_a, self.empleado_b, self.empleado_inactivo],
            "turnos": turnos or [self.turno],
            "disponibilidades": [],
            "preferencias": [],
            "requerimientos": requerimientos or [self.requerimiento],
            "descanso_minimo_horas": 12,
            "reglas": reglas or default_generation_rules(),
        }

    def _asignacion(self, empleado):
        return {
            "id_turno": self.turno.id_turno,
            "id_empleado": empleado.id_empleado,
            "fecha": "2026-07-01",
            "id_cargo": self.cargo.id_cargo,
            "id_area": self.area.id_area,
            "id_requerimiento": self.requerimiento.id_requerimiento,
        }

    def test_se_puede_evaluar_un_candidato(self):
        resultado = evaluar_horario([self._asignacion(self.empleado_a)], self._datos())

        self.assertIn("fitness", resultado)
        self.assertEqual(resultado["resumen"]["conflictos"], 0)
        self.assertEqual(resultado["resumen"]["cobertura_incumplida"], 0)

    def test_solucion_con_conflicto_tiene_peor_fitness(self):
        candidato_valido = [self._asignacion(self.empleado_a)]
        candidato_conflictivo = [
            self._asignacion(self.empleado_a),
            self._asignacion(self.empleado_a),
        ]

        valido = evaluar_horario(candidato_valido, self._datos())
        conflictivo = evaluar_horario(candidato_conflictivo, self._datos())

        self.assertGreater(conflictivo["fitness"], valido["fitness"])

    def test_algoritmo_retorna_propuesta_de_horario(self):
        service = HorarioIAService(
            "2026-07-01",
            "2026-07-07",
            self.area.id_area,
            tamano_poblacion=6,
            generaciones=3,
            probabilidad_mutacion=0.2,
            elite_size=1,
            semilla_random=7,
        )
        resultado = service.ejecutar()

        self.assertIn("metricas", resultado)
        self.assertIn("asignaciones", resultado)
        self.assertTrue(resultado["asignaciones"])
        self.assertFalse(resultado["guardado"])

    def test_endpoint_responde_correctamente(self):
        response = self.client.post(
            "/api/ia/generar-horario",
            json={
                "fecha_inicio": "2026-07-01",
                "fecha_fin": "2026-07-07",
                "id_area": self.area.id_area,
                "tamano_poblacion": 6,
                "generaciones": 3,
                "probabilidad_mutacion": 0.1,
                "elite_size": 1,
                "semilla_random": 11,
            },
        )

        self.assertEqual(response.status_code, 200)
        payload = response.get_json()
        self.assertTrue(payload["success"])
        self.assertIn("periodo", payload["data"])
        self.assertIn("metricas", payload["data"])
        self.assertIn("asignaciones", payload["data"])

    def test_no_asigna_empleados_inactivos(self):
        db.session.add(
            Disponibilidad(
                id_empleado=self.empleado_a.id_empleado,
                fecha=date(2026, 7, 1),
                id_turno=self.turno.id_turno,
                disponible=False,
            )
        )
        db.session.commit()

        service = HorarioIAService(
            "2026-07-01",
            "2026-07-07",
            self.area.id_area,
            tamano_poblacion=6,
            generaciones=3,
            probabilidad_mutacion=0.2,
            elite_size=1,
            semilla_random=13,
        )
        resultado = service.ejecutar()
        ids_asignados = {item["id_empleado"] for item in resultado["asignaciones"]}

        self.assertNotIn(self.empleado_inactivo.id_empleado, ids_asignados)
        self.assertIn(self.empleado_b.id_empleado, ids_asignados)

    def test_desactivar_equidad_evita_penalizaciones_y_conserva_metricas(self):
        segundo_requerimiento = RequerimientoTurno(
            fecha=date(2026, 7, 2),
            id_turno=self.turno.id_turno,
            id_cargo=self.cargo.id_cargo,
            id_area=self.area.id_area,
            cantidad_requerida=1,
            activo=True,
        )
        db.session.add(segundo_requerimiento)
        db.session.commit()
        candidato = [
            self._asignacion(self.empleado_a),
            {
                "id_turno": self.turno.id_turno,
                "id_empleado": self.empleado_a.id_empleado,
                "fecha": "2026-07-02",
                "id_cargo": self.cargo.id_cargo,
                "id_area": self.area.id_area,
                "id_requerimiento": segundo_requerimiento.id_requerimiento,
            },
        ]

        reglas_default = default_generation_rules()
        reglas_sin_equidad = {
            **reglas_default,
            "priorizar_equidad": False,
        }
        requerimientos = [self.requerimiento, segundo_requerimiento]
        con_equidad = evaluar_horario(
            candidato,
            self._datos(reglas=reglas_default, requerimientos=requerimientos),
        )
        sin_equidad = evaluar_horario(
            candidato,
            self._datos(reglas=reglas_sin_equidad, requerimientos=requerimientos),
        )

        self.assertGreater(con_equidad["componentes"]["desequilibrio_carga"], 0)
        self.assertEqual(sin_equidad["componentes"]["desequilibrio_carga"], 0)
        self.assertEqual(sin_equidad["componentes"]["desviacion_horas_contratadas"], 0)
        self.assertGreater(sin_equidad["resumen"]["desequilibrio_carga"], 0)

    def test_reglas_blandas_noches_y_fin_semana_influyen_en_evaluacion(self):
        requerimiento_sabado = RequerimientoTurno(
            fecha=date(2026, 7, 4),
            id_turno=self.turno_noche.id_turno,
            id_cargo=self.cargo.id_cargo,
            id_area=self.area.id_area,
            cantidad_requerida=1,
            activo=True,
        )
        requerimiento_domingo = RequerimientoTurno(
            fecha=date(2026, 7, 5),
            id_turno=self.turno_noche.id_turno,
            id_cargo=self.cargo.id_cargo,
            id_area=self.area.id_area,
            cantidad_requerida=1,
            activo=True,
        )
        db.session.add_all([requerimiento_sabado, requerimiento_domingo])
        db.session.commit()
        candidato = [
            {
                "id_turno": self.turno_noche.id_turno,
                "id_empleado": self.empleado_a.id_empleado,
                "fecha": "2026-07-04",
                "id_cargo": self.cargo.id_cargo,
                "id_area": self.area.id_area,
                "id_requerimiento": requerimiento_sabado.id_requerimiento,
            },
            {
                "id_turno": self.turno_noche.id_turno,
                "id_empleado": self.empleado_a.id_empleado,
                "fecha": "2026-07-05",
                "id_cargo": self.cargo.id_cargo,
                "id_area": self.area.id_area,
                "id_requerimiento": requerimiento_domingo.id_requerimiento,
            },
        ]

        reglas_estrictas = {
            **default_generation_rules(),
            "max_noches_semana": 1,
            "max_turnos_fin_semana": 0,
        }
        reglas_relajadas = {
            **default_generation_rules(),
            "max_noches_semana": 7,
            "max_turnos_fin_semana": 2,
        }
        estricta = evaluar_horario(
            candidato,
            self._datos(
                turnos=[self.turno, self.turno_noche],
                reglas=reglas_estrictas,
                requerimientos=[requerimiento_sabado, requerimiento_domingo],
            ),
        )
        relajada = evaluar_horario(
            candidato,
            self._datos(
                turnos=[self.turno, self.turno_noche],
                reglas=reglas_relajadas,
                requerimientos=[requerimiento_sabado, requerimiento_domingo],
            ),
        )

        self.assertGreater(estricta["componentes"]["noches_excesivas"], 0)
        self.assertGreater(estricta["componentes"]["fines_semana_excesivos"], 0)
        self.assertEqual(relajada["componentes"]["noches_excesivas"], 0)
        self.assertEqual(relajada["componentes"]["fines_semana_excesivos"], 0)


if __name__ == "__main__":
    unittest.main()
