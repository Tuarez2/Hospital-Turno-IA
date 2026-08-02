"""Pruebas ligeras para correcciones visuales y de accesibilidad del frontend."""

import os
import re
import sys
import unittest


sys.path.insert(0, ROOT_DIR := os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import Config
from database.connection import db
from models.rol import Rol
from models.usuario import Usuario


def read(path):
    with open(os.path.join(ROOT_DIR, path), encoding="utf-8") as file:
        return file.read()


class FrontendVisualAuditTestCase(unittest.TestCase):
    def test_admin_sidebar_incluye_usuarios_y_enlaces_aria_current(self):
        sidebar = read("templates/partials/admin_sidebar.html")
        self.assertIn('url_for("frontend.usuarios")', sidebar)
        self.assertIn('aria-current="page"', sidebar)

    def test_toast_es_anunciado_a_tecnologias_asistivas(self):
        toast = read("templates/partials/toast.html")
        self.assertIn('role="status"', toast)
        self.assertIn('aria-live="polite"', toast)
        self.assertIn('aria-atomic="true"', toast)

    def test_layout_empleado_no_carga_paneles_admin_y_arranca_visible(self):
        layout = read("templates/layouts/base_employee.html")
        self.assertNotIn('partials/panels.html', layout)
        self.assertIn('class="data-ready"', layout)

    def test_login_tiene_fallback_visible_y_mensaje_noscript(self):
        login = read("templates/auth/login.html")
        self.assertIn('class="min-h-screen data-ready"', login)
        self.assertIn("<noscript>", login)

    def test_disponibilidad_usa_fecha_explicita_y_no_dia_derivado(self):
        template = read("templates/admin/disponibilidad.html")
        script = read("static/js/main.js")
        service = read("services/disponibilidad_service.py")
        self.assertIn("data-availability-field=\"date\"", template)
        self.assertNotIn("data-availability-field=\"day\"", template)
        self.assertIn("[data-availability-field='date']", script)
        self.assertIn('data-date="${item.fecha}"', script)
        self.assertIn('"fecha",', service)
        self.assertIn('datetime.strptime(value, "%Y-%m-%d").date()', service)

    def test_preferencias_muestra_solo_campos_que_realmente_se_guardan(self):
        template = read("templates/admin/preferencias.html")
        service = read("services/preferencia_service.py")
        self.assertNotIn("Día libre", template)
        self.assertNotIn("Día preferido", template)
        self.assertNotIn("data-preference-field=\"day\"", template)
        self.assertNotIn("data-preference-field=\"note\"", template)
        self.assertIn("Preferir turno", template)
        for field in ("id_empleado", "id_turno", "tipo_preferencia", "peso"):
            self.assertIn(f'"{field}"', service)

    def test_horarios_tiene_labels_kpi_dinamicos(self):
        template = read("templates/admin/horarios.html")
        script = read("static/js/main.js")
        self.assertIn("data-schedule-kpi-label", template)
        self.assertIn("function setScheduleKpiLabels", script)

    def test_mi_perfil_actualiza_avatar_y_mailto(self):
        template = read("templates/empleado/mi_perfil.html")
        script = read("static/js/main.js")
        self.assertIn("data-profile-avatar", template)
        self.assertIn("data-profile-contact-mail", template)
        self.assertIn("data-profile-access-mail", template)
        self.assertIn("profileMail.href", script)
        self.assertIn("accessMail.href", script)

    def test_modales_empleado_y_permisos_tienen_semantica_dialogo(self):
        profile = read("templates/empleado/mi_perfil.html")
        permisos = read("templates/empleado/mis_permisos.html")
        self.assertIn('role="dialog"', profile)
        self.assertIn('aria-modal="true"', profile)
        self.assertIn('role="dialog"', permisos)
        self.assertIn('aria-modal="true"', permisos)

    def test_main_js_usa_fecha_explicita_en_disponibilidad_y_await_en_modales(self):
        script = read("static/js/main.js")
        self.assertIn("fecha: getValue(\"[data-availability-field='date']\")", script)
        self.assertNotIn("nextDayISO(getValue(\"[data-availability-field='day']\"))", script)
        self.assertIn("await openModal(\"modal-reset-password\", { trigger: button })", script)
        self.assertIn("await closeModal(qs(\"#modal-empleado\"), { force: true })", script)
        self.assertNotRegex(script, r"(?<!await\s)openModal\(\"modal-reset-password\"")

    def test_renderizado_de_fecha_no_desplaza_dia_en_utc_menos_5(self):
        script = read("static/js/main.js")
        self.assertIn('data-date="${item.fecha}"', script)
        self.assertIn("formatDateLabel(item.fecha)", script)


class EmployeePagesRenderTestCase(unittest.TestCase):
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
        self.rol = Rol(nombre="Empleado", activo=True)
        self.user = Usuario(
            nombre_usuario="empleado_visual",
            correo="empleado.visual@example.com",
            rol=self.rol,
            activo=True,
        )
        self.user.set_password("SecurePass123")
        db.session.add_all([self.rol, self.user])
        db.session.commit()
        self.client = self.app.test_client()
        with self.client.session_transaction() as session:
            session["_user_id"] = self.user.get_id()
            session["_fresh"] = True

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        self.app_context.pop()

    def _assert_page(self, path):
        response = self.client.get(path)
        html = response.get_data(as_text=True)
        ids = re.findall(r'id="([^"]+)"', html)
        duplicates = sorted({item for item in ids if ids.count(item) > 1})
        self.assertEqual(response.status_code, 200)
        self.assertIn("Portal empleado", html)
        self.assertIn("global-dialog-confirm", html)
        self.assertIn("global-dialog-prompt", html)
        self.assertNotIn("panel-empleado-detalle", html)
        self.assertEqual(duplicates, [])

    def test_renderiza_mi_horario_sin_paneles_admin_ni_ids_duplicados(self):
        self._assert_page("/empleado/mi-horario")

    def test_renderiza_mi_perfil_sin_paneles_admin_ni_ids_duplicados(self):
        self._assert_page("/empleado/mi-perfil")

    def test_renderiza_mis_permisos_sin_paneles_admin_ni_ids_duplicados(self):
        self._assert_page("/empleado/mis-permisos")


if __name__ == "__main__":
    unittest.main()
