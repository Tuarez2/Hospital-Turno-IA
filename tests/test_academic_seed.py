"""Pruebas del escenario académico semilla.

Este módulo pertenece a la capa de pruebas. Verifica que los scripts de seed
produzcan datos coherentes para demos y generación de horarios.
"""

import importlib
import json
import os
import sys
import unittest
from datetime import date, timedelta
from unittest.mock import patch


sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import Config
from database.connection import db
from models.area import Area
from models.empleado import Empleado
from models.requerimiento_turno import RequerimientoTurno
from models.rol import Rol
from models.usuario import Usuario
from services.ia.horario_ia_service import HorarioIAService


TEST_ADMIN_PASSWORD = "TestAdmin#9472"
TEST_EMPLOYEE_PASSWORD = "TestEmployee#5831"


class AcademicSeedTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original_database_uri = Config.SQLALCHEMY_DATABASE_URI
        cls.original_secret_key = Config.SECRET_KEY
        Config.SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
        Config.SECRET_KEY = "test-secret-key"
        Config.TESTING = True

        from app import create_app

        cls.app = create_app()
        cls.app_context = cls.app.app_context()
        cls.app_context.push()
        db.create_all()

        cls.seed = importlib.import_module("scripts.seed_initial_data")
        cls.week_start = date(2026, 7, 7)
        with patch.dict(
            os.environ,
            {
                "OPTISHIFT_ADMIN_PASSWORD": TEST_ADMIN_PASSWORD,
                "OPTISHIFT_SEED_EMPLOYEE_PASSWORD": TEST_EMPLOYEE_PASSWORD,
            },
            clear=False,
        ):
            with patch(
                "models.usuario.hash_password",
                side_effect=lambda password: f"test-hash:{password}",
            ):
                cls.seed.seed_initial_data(cls.week_start)

    @classmethod
    def tearDownClass(cls):
        db.session.remove()
        db.drop_all()
        db.engine.dispose()
        cls.app_context.pop()
        Config.SQLALCHEMY_DATABASE_URI = cls.original_database_uri
        Config.SECRET_KEY = cls.original_secret_key

    def test_seed_no_duplica_empleados_al_ejecutarse_dos_veces(self):
        empleados_antes = Empleado.query.count()
        usuarios_antes = Usuario.query.count()
        requerimientos_antes = RequerimientoTurno.query.count()

        with patch.dict(
            os.environ,
            {
                "OPTISHIFT_ADMIN_PASSWORD": TEST_ADMIN_PASSWORD,
                "OPTISHIFT_SEED_EMPLOYEE_PASSWORD": TEST_EMPLOYEE_PASSWORD,
            },
            clear=False,
        ):
            with patch(
                "models.usuario.hash_password",
                side_effect=lambda password: f"test-hash:{password}",
            ):
                self.seed.seed_initial_data(self.week_start)

        self.assertEqual(Empleado.query.count(), empleados_antes)
        self.assertEqual(Usuario.query.count(), usuarios_antes)
        self.assertEqual(RequerimientoTurno.query.count(), requerimientos_antes)
        self.assertEqual(empleados_antes, len(self.seed.EMPLOYEES))

    def test_empleados_ficticios_tienen_correos_unicos(self):
        rol_empleado = Rol.query.filter_by(nombre="Empleado").one()
        correos = [
            user.correo
            for user in Usuario.query.filter_by(id_rol=rol_empleado.id_rol).all()
        ]

        self.assertEqual(len(correos), len(set(correos)))
        self.assertTrue(all(correo.endswith("@optishift.local") for correo in correos))

    def test_requerimientos_se_crean_como_plantillas_globales(self):
        requerimientos = RequerimientoTurno.query.filter(
            RequerimientoTurno.tipo_requerimiento == "GLOBAL",
            RequerimientoTurno.activo.is_(True),
        ).all()

        self.assertEqual(len(requerimientos), self.seed.expected_weekly_requirements())
        self.assertTrue(all(req.fecha is None for req in requerimientos))

    def test_capacidad_suficiente_para_area_critica(self):
        rows = self.seed.calcular_cobertura_seed(self.week_start)
        emergencia_enfermeria = next(
            row
            for row in rows
            if row["area"] == "Emergencia" and row["cargo"] == "Enfermero/a"
        )

        self.assertGreaterEqual(
            emergencia_enfermeria["horas_disponibles"],
            emergencia_enfermeria["horas_requeridas"],
        )
        self.assertEqual(self.seed.clasificar_cobertura(rows), "APTO PARA GENERACIÓN")

    def test_seed_no_contiene_nombres_de_datos_prohibidos(self):
        payload = json.dumps(
            {
                "employees": self.seed.EMPLOYEES,
                "requirements": self.seed.REQUIREMENT_TEMPLATE,
            },
            ensure_ascii=False,
            default=str,
        ).lower()

        self.assertNotIn("ia demo", payload)
        self.assertNotIn("sample", payload)
        self.assertNotIn("empleado 01", payload)

    def test_ia_genera_cobertura_mayor_95_en_escenario_academico(self):
        area = Area.query.filter_by(nombre="Laboratorio").one()
        service = HorarioIAService(
            self.week_start.isoformat(),
            (self.week_start + timedelta(days=6)).isoformat(),
            area.id_area,
            tamano_poblacion=10,
            generaciones=8,
            probabilidad_mutacion=0.2,
            elite_size=1,
            semilla_random=31,
        )

        result = service.ejecutar()

        self.assertGreaterEqual(result["metricas"]["cobertura_porcentaje"], 95)
        self.assertTrue(result["asignaciones"])

    def test_restricciones_duras_siguen_declardas_en_ia(self):
        area = Area.query.filter_by(nombre="Emergencia").one()
        service = HorarioIAService(
            self.week_start.isoformat(),
            (self.week_start + timedelta(days=6)).isoformat(),
            area.id_area,
        )
        restricciones = set(service._parametros_trazabilidad()["restricciones_consideradas"])

        self.assertTrue(
            {
                "no_doble_turno_mismo_dia",
                "respetar_disponibilidad",
                "respetar_permisos_aprobados",
                "no_exceder_horas_maximas",
                "validar_descanso_minimo",
                "empleado_compatible_con_requerimiento",
            }.issubset(restricciones)
        )

    def test_seed_requiere_variables_antes_de_modificar_datos(self):
        areas_antes = Area.query.count()
        with self.assertRaises(RuntimeError) as context:
            with patch.dict(
                os.environ,
                {},
                clear=True,
            ):
                self.seed.seed_initial_data(self.week_start)
        self.assertIn("OPTISHIFT_ADMIN_PASSWORD", str(context.exception))
        self.assertIn("OPTISHIFT_SEED_EMPLOYEE_PASSWORD", str(context.exception))
        self.assertEqual(Area.query.count(), areas_antes)

    def test_seed_no_imprime_secretos_en_resumen(self):
        rows = self.seed.calcular_cobertura_seed(self.week_start)
        with patch("builtins.print") as print_mock:
            self.seed.print_summary(self.seed.new_stats(), self.week_start, rows)
        printed = " ".join(
            " ".join(str(arg) for arg in call.args)
            for call in print_mock.call_args_list
        )
        self.assertNotIn(TEST_ADMIN_PASSWORD, printed)
        self.assertNotIn(TEST_EMPLOYEE_PASSWORD, printed)

    def test_seed_no_contiene_passwords_fijas(self):
        source = open(self.seed.__file__, encoding="utf-8").read()
        self.assertNotIn("Admin" + "123!", source)
        self.assertNotIn("Empleado" + "123!", source)


if __name__ == "__main__":
    unittest.main()
