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
from models.empleado import Empleado
from models.rol import Rol
from models.turno import Turno
from models.usuario import Usuario


class MvpFrontendApiTestCase(unittest.TestCase):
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

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def authenticate(self, usuario=None):
        usuario = usuario or self.admin
        with self.client.session_transaction() as session:
            session.clear()
            session["_user_id"] = usuario.get_id()
            session["_fresh"] = True

    def _crear_datos_base(self):
        self.rol_admin = Rol(nombre="Administrador", activo=True)
        self.rol_empleado = Rol(nombre="Empleado", activo=True)
        self.admin = Usuario(
            rol=self.rol_admin,
            nombre_usuario="admin_mvp",
            correo="admin.mvp@example.com",
            password_hash="hash",
            activo=True,
        )
        self.usuario_empleado = Usuario(
            rol=self.rol_empleado,
            nombre_usuario="empleado_mvp",
            correo="empleado.mvp@example.com",
            password_hash="hash",
            activo=True,
        )
        self.area = Area(nombre="Emergencia", activo=True)
        self.cargo = Cargo(nombre="Enfermero", activo=True)
        self.turno = Turno(
            nombre="Mañana",
            hora_inicio=time(7),
            hora_fin=time(15),
            duracion_horas=Decimal("8.00"),
            cruza_medianoche=False,
            activo=True,
        )
        db.session.add_all(
            [
                self.rol_admin,
                self.rol_empleado,
                self.admin,
                self.usuario_empleado,
                self.area,
                self.cargo,
                self.turno,
            ]
        )
        db.session.commit()
        self.empleado = Empleado(
            id_usuario=self.usuario_empleado.id_usuario,
            id_cargo=self.cargo.id_cargo,
            id_area=self.area.id_area,
            cedula="MVP-001",
            nombres="Empleado",
            apellidos="MVP",
            telefono="3000000000",
            horas_contratadas=Decimal("40.00"),
            horas_maximas_semana=Decimal("48.00"),
            fecha_ingreso=date(2026, 1, 1),
            activo=True,
        )
        db.session.add(self.empleado)
        db.session.commit()

    def test_dashboard_generador_horarios_y_portal_empleado(self):
        self.authenticate()

        dashboard = self.client.get("/api/dashboard/resumen")
        self.assertEqual(dashboard.status_code, 200, dashboard.get_json())
        self.assertIn("empleados_activos", dashboard.get_json()["data"])

        datos_base = self.client.get("/api/generador-ia/datos-base")
        self.assertEqual(datos_base.status_code, 200, datos_base.get_json())
        self.assertEqual(datos_base.get_json()["data"]["conteos"]["empleados"], 1)

        borrador = self.client.post(
            "/api/generador-ia/generar-borrador",
            json={"nombre": "Borrador test"},
        )
        self.assertEqual(borrador.status_code, 201, borrador.get_json())
        self.assertEqual(borrador.get_json()["data"]["estado"], "borrador")

        actual = self.client.get("/api/horarios/borrador-actual")
        self.assertEqual(actual.status_code, 200, actual.get_json())
        id_horario = actual.get_json()["data"]["horario"]["id_horario"]

        guardar = self.client.patch(f"/api/horarios/{id_horario}/guardar-borrador")
        self.assertEqual(guardar.status_code, 200, guardar.get_json())

        id_usuario_empleado = self.usuario_empleado.id_usuario
        id_empleado = self.empleado.id_empleado
        db.session.remove()
        self.app_context.pop()
        self.app_context = self.app.app_context()
        self.app_context.push()
        self.client = self.app.test_client()
        self.authenticate(db.session.get(Usuario, id_usuario_empleado))
        perfil = self.client.get("/api/empleado/mi-perfil")
        self.assertEqual(perfil.status_code, 200, perfil.get_json())
        self.assertEqual(perfil.get_json()["data"]["id_empleado"], id_empleado)

        horario = self.client.get("/api/empleado/mi-horario")
        self.assertEqual(horario.status_code, 200, horario.get_json())
        self.assertIn("turnos", horario.get_json()["data"])

    def test_permisos_y_registro_completo(self):
        self.authenticate()

        creado = self.client.post(
            "/api/empleados/registrar-completo",
            json={
                "nombres": "Nueva",
                "apellidos": "Persona",
                "cedula": "1000000002",
                "telefono": "3000000001",
                "id_cargo": self.cargo.id_cargo,
                "id_area": self.area.id_area,
                "horas_contratadas": 40,
                "horas_maximas_semana": 48,
                "activo": True,
                "nombre_usuario": "nueva_persona",
                "correo_acceso": "nueva.persona@example.com",
                "password_temporal": "Demo1234!",
                "confirm_password": "Demo1234!",
                "solicitar_cambio_password": True,
            },
        )
        self.assertEqual(creado.status_code, 201, creado.get_json())

        permiso = self.client.post(
            "/api/permisos",
            json={
                "id_empleado": self.empleado.id_empleado,
                "tipo_permiso": "Cita médica",
                "fecha_inicio": "2026-07-02",
                "fecha_fin": "2026-07-02",
                "motivo": "Control",
            },
        )
        self.assertEqual(permiso.status_code, 201, permiso.get_json())
        id_permiso = permiso.get_json()["data"]["id_permiso"]

        listado = self.client.get("/api/permisos")
        self.assertEqual(listado.status_code, 200, listado.get_json())
        self.assertEqual(listado.get_json()["data"]["total"], 1)

        aprobado = self.client.patch(f"/api/permisos/{id_permiso}/aprobar")
        self.assertEqual(aprobado.status_code, 200, aprobado.get_json())
        self.assertEqual(aprobado.get_json()["data"]["estado"], "APROBADO")


if __name__ == "__main__":
    unittest.main()
