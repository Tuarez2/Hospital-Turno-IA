"""Pruebas de integración entre frontend renderizado y API MVP.

Este módulo pertenece a la capa de pruebas. Recorre flujos administrativos y de
empleado que atraviesan vistas, endpoints y persistencia.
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
from models.empleado import Empleado
from models.horario import Horario
from models.horario_detalle import HorarioDetalle
from models.requerimiento_turno import RequerimientoTurno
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
        self.rol_planificador = Rol(nombre="Planificador", activo=True)
        self.rol_empleado = Rol(nombre="Empleado", activo=True)
        self.admin = Usuario(
            rol=self.rol_admin,
            nombre_usuario="admin_mvp",
            correo="admin.mvp@example.com",
            activo=True,
        )
        self.admin.set_password("AdminPass123")
        self.usuario_empleado = Usuario(
            rol=self.rol_empleado,
            nombre_usuario="empleado_mvp",
            correo="empleado.mvp@example.com",
            activo=True,
        )
        self.usuario_empleado.set_password("EmpleadoPass123")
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
                self.rol_planificador,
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

    def test_dashboard_generador_horarios_y_portal_empleado(self):
        self.authenticate()

        me = self.client.get("/api/auth/me")
        self.assertEqual(me.status_code, 200, me.get_json())
        self.assertNotIn("modo_" + "de" + "mo", me.get_json()["data"])
        self.assertNotIn("semana_sugerida_" + "de" + "mo", me.get_json()["data"])

        dashboard = self.client.get("/api/dashboard/resumen")
        self.assertEqual(dashboard.status_code, 200, dashboard.get_json())
        dashboard_data = dashboard.get_json()["data"]
        self.assertIn("empleados_activos", dashboard_data)
        self.assertIn("cobertura_mensaje", dashboard_data)
        self.assertIn("conflictos_mensaje", dashboard_data)
        self.assertIn("turnos_hoy_mensaje", dashboard_data)
        self.assertIn("resumen_operativo", dashboard_data)

        estado_ia = self.client.get(f"/api/ia/estado?id_area={self.area.id_area}")
        self.assertEqual(estado_ia.status_code, 200, estado_ia.get_json())
        self.assertEqual(
            estado_ia.get_json()["data"]["totales"]["empleados_activos"],
            1,
        )

        preview = self.client.post(
            "/api/ia/generar-horario",
            json={
                "fecha_inicio": "2026-07-01",
                "fecha_fin": "2026-07-07",
                "id_area": self.area.id_area,
                "guardar_resultado": False,
                "tamano_poblacion": 6,
                "generaciones": 3,
                "probabilidad_mutacion": 0.1,
                "elite_size": 1,
                "semilla_random": 42,
            },
        )
        self.assertEqual(preview.status_code, 200, preview.get_json())
        self.assertFalse(preview.get_json()["data"]["guardado"])

        guardar = self.client.post(
            "/api/ia/generar-horario",
            json={
                "fecha_inicio": "2026-07-01",
                "fecha_fin": "2026-07-07",
                "id_area": self.area.id_area,
                "guardar_resultado": True,
                "tamano_poblacion": 6,
                "generaciones": 3,
                "probabilidad_mutacion": 0.1,
                "elite_size": 1,
                "semilla_random": 42,
            },
        )
        self.assertEqual(guardar.status_code, 200, guardar.get_json())
        self.assertTrue(guardar.get_json()["data"]["guardado"])
        self.assertIn("id_horario", guardar.get_json()["data"])
        id_horario = guardar.get_json()["data"]["id_horario"]

        horario_guardado = self.client.get(f"/api/horarios/{id_horario}")
        self.assertEqual(horario_guardado.status_code, 200, horario_guardado.get_json())
        horario_data = horario_guardado.get_json()["data"]
        self.assertEqual(horario_data["id_horario"], id_horario)
        self.assertEqual(horario_data["id_area"], self.area.id_area)
        self.assertEqual(horario_data["estado"], "GENERADO")
        self.assertEqual(
            len(horario_data["detalles"]),
            len(guardar.get_json()["data"]["asignaciones"]),
        )
        self.assertEqual(
            len(horario_data["asignaciones"]),
            len(guardar.get_json()["data"]["asignaciones"]),
        )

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
        self.assertEqual(horario.get_json()["data"]["turnos"], [])
        self.assertEqual(
            horario.get_json()["data"]["mensaje"],
            "Aún no tienes horarios publicados.",
        )

        horario_model = db.session.get(Horario, id_horario)
        horario_model.estado = "APROBADO"
        db.session.commit()

        self.authenticate(db.session.get(Usuario, id_usuario_empleado))
        horario_publicado = self.client.get("/api/empleado/mi-horario")
        self.assertEqual(horario_publicado.status_code, 200, horario_publicado.get_json())
        self.assertGreater(len(horario_publicado.get_json()["data"]["turnos"]), 0)

    def test_empleado_puede_cambiar_password_con_hash(self):
        self.authenticate(self.usuario_empleado)

        incorrecta = self.client.post(
            "/api/empleado/cambiar-password",
            json={
                "password_actual": "NoEsLaActual123",
                "password_nueva": "NuevaPass123",
                "confirm_password": "NuevaPass123",
            },
        )
        self.assertEqual(incorrecta.status_code, 400)
        self.assertEqual(incorrecta.get_json()["error_code"], "INVALID_CURRENT_PASSWORD")

        response = self.client.post(
            "/api/empleado/cambiar-password",
            json={
                "password_actual": "EmpleadoPass123",
                "password_nueva": "NuevaPass123",
                "confirm_password": "NuevaPass123",
            },
        )
        self.assertEqual(response.status_code, 200, response.get_json())

        usuario = db.session.get(Usuario, self.usuario_empleado.id_usuario)
        self.assertTrue(usuario.check_password("NuevaPass123"))
        self.assertFalse(usuario.check_password("EmpleadoPass123"))
        self.assertNotEqual(usuario.password_hash, "NuevaPass123")

    def test_roles_y_usuarios_administrativos(self):
        self.authenticate()

        roles = self.client.get("/api/roles")
        self.assertEqual(roles.status_code, 200, roles.get_json())
        nombres_roles = {item["nombre"] for item in roles.get_json()["data"]["roles"]}
        self.assertIn("Administrador", nombres_roles)
        self.assertIn("Planificador", nombres_roles)
        self.assertIn("Empleado", nombres_roles)

        creado = self.client.post(
            "/api/usuarios",
            json={
                "nombre_usuario": "planificador_test",
                "correo": "planificador.test@example.com",
                "id_rol": self.rol_planificador.id_rol,
                "password": "Planificador123",
                "activo": True,
            },
        )
        self.assertEqual(creado.status_code, 201, creado.get_json())
        usuario_data = creado.get_json()["data"]
        self.assertNotIn("password_hash", usuario_data)
        self.assertEqual(usuario_data["rol"]["nombre"], "Planificador")
        id_usuario = usuario_data["id_usuario"]

        listado = self.client.get("/api/usuarios")
        self.assertEqual(listado.status_code, 200, listado.get_json())
        self.assertNotIn("password_hash", str(listado.get_json()["data"]))

        reset = self.client.patch(
            f"/api/usuarios/{id_usuario}/reset-password",
            json={"nueva_password": "NuevaClave123"},
        )
        self.assertEqual(reset.status_code, 200, reset.get_json())
        usuario = db.session.get(Usuario, id_usuario)
        self.assertTrue(usuario.check_password("NuevaClave123"))
        self.assertNotEqual(usuario.password_hash, "NuevaClave123")

        desactivado = self.client.patch(f"/api/usuarios/{id_usuario}/desactivar")
        self.assertEqual(desactivado.status_code, 200, desactivado.get_json())
        self.assertFalse(db.session.get(Usuario, id_usuario).activo)

        self_desactivate = self.client.patch(
            f"/api/usuarios/{self.admin.id_usuario}/desactivar"
        )
        self.assertEqual(self_desactivate.status_code, 400)
        self.assertEqual(
            self_desactivate.get_json()["error_code"],
            "SELF_DEACTIVATION_NOT_ALLOWED",
        )

        empleado_suelto = self.client.post(
            "/api/usuarios",
            json={
                "nombre_usuario": "empleado_suelto",
                "correo": "empleado.suelto@example.com",
                "id_rol": self.rol_empleado.id_rol,
                "password": "Empleado123",
                "activo": True,
            },
        )
        self.assertEqual(empleado_suelto.status_code, 400)
        self.assertEqual(
            empleado_suelto.get_json()["error_code"],
            "EMPLOYEE_USER_REQUIRES_EMPLOYEE_PROFILE",
        )

        rol_empleado_sin_ficha = self.client.put(
            f"/api/usuarios/{id_usuario}",
            json={"id_rol": self.rol_empleado.id_rol},
        )
        self.assertEqual(rol_empleado_sin_ficha.status_code, 400)
        self.assertEqual(
            rol_empleado_sin_ficha.get_json()["error_code"],
            "EMPLOYEE_ROLE_REQUIRES_EMPLOYEE_PROFILE",
        )

    def test_desactivar_empleado_desactiva_usuario_asociado(self):
        self.authenticate()

        response = self.client.patch(
            f"/api/empleados/{self.empleado.id_empleado}/estado",
            json={"activo": False},
        )
        self.assertEqual(response.status_code, 200, response.get_json())
        self.assertFalse(db.session.get(Empleado, self.empleado.id_empleado).activo)
        self.assertFalse(
            db.session.get(Usuario, self.usuario_empleado.id_usuario).activo
        )

    def test_generador_ia_frontend_usa_endpoint_real(self):
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        with open(os.path.join(root, "static", "js", "main.js"), encoding="utf-8") as js_file:
            main_js = js_file.read()
        with open(
            os.path.join(root, "templates", "admin", "generador_ia.html"),
            encoding="utf-8",
        ) as template_file:
            generador_template = template_file.read()
        with open(
            os.path.join(root, "templates", "admin", "horarios.html"),
            encoding="utf-8",
        ) as template_file:
            horarios_template = template_file.read()
        with open(
            os.path.join(root, "templates", "admin", "dashboard.html"),
            encoding="utf-8",
        ) as template_file:
            dashboard_template = template_file.read()
        with open(
            os.path.join(root, "templates", "admin", "permisos.html"),
            encoding="utf-8",
        ) as template_file:
            permisos_template = template_file.read()
        with open(
            os.path.join(root, "templates", "admin", "requerimientos.html"),
            encoding="utf-8",
        ) as template_file:
            requerimientos_template = template_file.read()
        with open(
            os.path.join(root, "templates", "partials", "modal_empleado.html"),
            encoding="utf-8",
        ) as template_file:
            empleado_modal = template_file.read()

        frontend_code = main_js + generador_template + horarios_template + dashboard_template + permisos_template + empleado_modal
        self.assertIn("/api/ia/generar-horario", main_js)
        self.assertIn("/api/ia/estado", main_js)
        self.assertIn("/api/horarios/existente", main_js)
        self.assertIn("SCHEDULE_ALREADY_EXISTS", main_js)
        self.assertIn("scheduleListQuery", main_js)
        self.assertIn("apiGet(`/api/horarios?${query.toString()}`)", main_js)
        self.assertIn("/admin/horarios?id_horario=", main_js)
        self.assertIn("id_area", main_js)
        self.assertIn("[data-ai-area]", main_js)
        self.assertNotIn("data-ai-" + "de" + "mo-badge", generador_template)
        self.assertNotIn("Modo " + "de" + "mo", generador_template)
        self.assertNotIn("semana_sugerida_" + "de" + "mo", main_js)
        self.assertIn("currentIsoWeek", main_js)
        self.assertNotIn('type="week" value="2026-W30"', generador_template)
        self.assertIn("/cancelar", main_js)
        self.assertIn("[data-ai-existing-cancel]", main_js)
        self.assertIn("/resolver-conflicto", main_js)
        self.assertIn("renderSchedulesList", main_js)
        self.assertIn("scheduleIdFromQuery", main_js)
        self.assertIn("new URLSearchParams(window.location.search)", main_js)
        self.assertIn("apiGet(`/api/horarios/${idHorario}`)", main_js)
        self.assertIn("Primero guarda la propuesta generada por IA.", main_js)
        self.assertNotIn("/api/generador-ia/generar-borrador", frontend_code)
        self.assertNotIn("/api/horarios/borrador-actual", main_js)
        self.assertNotIn("/api/horarios/generar", frontend_code)
        self.assertIn("No hay horarios vigentes.", main_js)
        self.assertIn("No hay horarios anteriores.", main_js)
        self.assertIn("No hay horarios anulados.", main_js)
        self.assertIn("No hay horarios registrados.", main_js)
        self.assertIn("apiGet(`/api/permisos/${id}`)", main_js)
        self.assertIn("modal-permiso-detalle", permisos_template)
        self.assertIn("Estado actual del sistema", dashboard_template)
        self.assertNotIn('data-requirement-field="date"', requerimientos_template)
        self.assertIn('data-requirement-filter="cargo"', requerimientos_template)
        self.assertNotIn('data-requirement-filter="date_start"', requerimientos_template)
        self.assertNotIn('data-requirement-filter="date_end"', requerimientos_template)
        self.assertNotIn("fecha: getValue(\"[data-requirement-field='date']\")", main_js)
        self.assertIn('tipo_requerimiento: "GLOBAL"', main_js)
        self.assertIn("/api/requerimientos/resumen", main_js)
        self.assertIn("/api/ia/guardar-borrador", main_js)
        self.assertNotIn("No existen generaciones IA registradas todavía.", generador_template)
        self.assertIn("Genera una propuesta para visualizar aquí el resumen de cobertura, conflictos y asignaciones.", generador_template)
        self.assertIn("renderTurnosCycle", main_js)
        self.assertIn("No hay turnos activos configurados.", main_js)
        self.assertIn("dashboardVisibleEmployees", main_js)
        self.assertIn("empleados.slice(0, 3)", main_js)
        self.assertIn("data-requirement-show-more", requerimientos_template)
        self.assertIn("apiState.requirementsVisible", main_js)
        self.assertIn("data-user-search", main_js)
        self.assertIn("Cuenta del sistema", main_js)
        self.assertIn("data-schedule-filter", horarios_template)
        self.assertIn("toggleScheduleTurnDetail", main_js)
        self.assertIn("data-schedule-turn-detail", main_js)
        self.assertIn("closeAllModals", main_js)
        self.assertIn("closeAllPanels", main_js)
        self.assertIn('event.key !== "Escape"', main_js)
        self.assertIn('discardButton.classList.toggle("hidden", mode !== "draft")', main_js)
        self.assertIn("Anular", horarios_template)
        self.assertNotIn("fecha: todayISO(),", main_js)
        self.assertNotIn("showPendingFeature", main_js)
        self.assertNotIn("Esta acción no está conectada", frontend_code)
        self.assertNotIn("Sin acción disponible", frontend_code)
        self.assertNotIn("forcePasswordChange", frontend_code)
        self.assertNotIn("solicitar_cambio_password", frontend_code)

    def test_dashboard_calcula_cobertura_y_turnos_desde_datos_reales(self):
        self.authenticate()
        hoy = date.today()

        sin_requerimientos = self.client.get("/api/dashboard/resumen")
        self.assertEqual(sin_requerimientos.status_code, 200, sin_requerimientos.get_json())
        data = sin_requerimientos.get_json()["data"]
        self.assertIsNone(data["cobertura_actual"])
        self.assertEqual(data["cobertura_estado"], "sin_requerimientos")
        self.assertEqual(data["turnos_hoy_mensaje"], "Sin horario generado para la fecha seleccionada.")

        requerimiento = RequerimientoTurno(
            fecha=hoy,
            id_turno=self.turno.id_turno,
            id_cargo=self.cargo.id_cargo,
            id_area=self.area.id_area,
            cantidad_requerida=1,
            activo=True,
        )
        db.session.add(requerimiento)
        db.session.commit()

        sin_horario = self.client.get("/api/dashboard/resumen")
        self.assertEqual(sin_horario.status_code, 200, sin_horario.get_json())
        data = sin_horario.get_json()["data"]
        self.assertEqual(data["cobertura_estado"], "sin_horario")
        self.assertEqual(data["cobertura_mensaje"], "No hay horario generado para la fecha seleccionada.")
        self.assertEqual(data["conflictos"], 1)

        horario = Horario(
            nombre="Horario operativo actual",
            fecha_inicio=hoy,
            fecha_fin=hoy,
            id_area=self.area.id_area,
            estado="GENERADO",
            activo=True,
            creado_por=self.admin.id_usuario,
        )
        db.session.add(horario)
        db.session.commit()
        detalle = HorarioDetalle(
            id_horario=horario.id_horario,
            fecha=hoy,
            id_turno=self.turno.id_turno,
            id_empleado=self.empleado.id_empleado,
            id_cargo=self.cargo.id_cargo,
            id_area=self.area.id_area,
            creado_por=self.admin.id_usuario,
        )
        db.session.add(detalle)
        db.session.commit()

        con_turno = self.client.get("/api/dashboard/resumen")
        self.assertEqual(con_turno.status_code, 200, con_turno.get_json())
        data = con_turno.get_json()["data"]
        self.assertEqual(data["cobertura_actual"], 100)
        self.assertEqual(data["cobertura_estado"], "completa")
        self.assertEqual(data["conflictos_estado"], "sin_conflictos")
        self.assertEqual(data["turnos_dia"], 1)
        self.assertEqual(data["turnos_hoy"][0]["cantidad_asignada"], 1)
        self.assertIn("empleados", data["turnos_hoy"][0])
        self.assertIn("Empleado MVP", data["turnos_hoy"][0]["empleados_resumen"])
        self.assertEqual(data["turnos_hoy"][0]["hora_inicio"], "07:00")
        self.assertEqual(data["turnos_hoy"][0]["hora_fin"], "15:00")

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
                "password_temporal": "TempPass123!",
                "confirm_password": "TempPass123!",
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

        detalle = self.client.get(f"/api/permisos/{id_permiso}")
        self.assertEqual(detalle.status_code, 200, detalle.get_json())
        self.assertEqual(detalle.get_json()["data"]["id_permiso"], id_permiso)
        self.assertEqual(detalle.get_json()["data"]["tipo"], "Cita médica")
        self.assertIn("empleado", detalle.get_json()["data"])

        aprobado = self.client.patch(f"/api/permisos/{id_permiso}/aprobar")
        self.assertEqual(aprobado.status_code, 200, aprobado.get_json())
        self.assertEqual(aprobado.get_json()["data"]["estado"], "APROBADO")


if __name__ == "__main__":
    unittest.main()
