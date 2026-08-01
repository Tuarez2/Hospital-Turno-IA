"""Pruebas de integración ligera para fechas del dashboard frontend.

Este módulo pertenece a la capa de pruebas. Protege el comportamiento local de
fechas en JavaScript y la presencia de atributos accesibles en la plantilla del
dashboard.
"""

import json
import os
import shutil
import subprocess
import textwrap
import unittest


ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAIN_JS_PATH = os.path.join(ROOT_DIR, "static", "js", "main.js")
DASHBOARD_TEMPLATE_PATH = os.path.join(ROOT_DIR, "templates", "admin", "dashboard.html")


def read_main_js():
    """Lee el archivo JavaScript activo para extraer funciones bajo prueba."""

    with open(MAIN_JS_PATH, encoding="utf-8") as js_file:
        return js_file.read()


def read_dashboard_template():
    """Lee la plantilla activa del dashboard administrativo."""

    with open(DASHBOARD_TEMPLATE_PATH, encoding="utf-8") as template_file:
        return template_file.read()


def extract_function(source, name):
    """Extrae una función JavaScript completa sin ejecutar todo main.js."""

    markers = [f"async function {name}(", f"function {name}("]
    starts = [source.index(marker) for marker in markers if marker in source]
    if not starts:
        raise AssertionError(f"No se pudo extraer la funcion {name}")
    start = min(starts)
    next_markers = [
        source.find("\nasync function ", start + 1),
        source.find("\nfunction ", start + 1),
    ]
    ends = [index for index in next_markers if index != -1]
    return source[start:min(ends) if ends else len(source)]


class DashboardFrontendDateTestCase(unittest.TestCase):
    """Valida que la fecha operativa del dashboard no dependa de UTC."""

    def run_node(self, script):
        """Ejecuta snippets JavaScript en la zona horaria usada por el usuario."""

        node = shutil.which("node")
        if not node:
            self.skipTest("Node no esta disponible para ejecutar pruebas de frontend.")
        env = os.environ.copy()
        env["TZ"] = "America/Bogota"
        result = subprocess.run(
            [node, "-e", script],
            cwd=ROOT_DIR,
            env=env,
            text=True,
            capture_output=True,
            check=False,
        )
        if result.returncode != 0:
            self.fail(result.stderr or result.stdout)
        return result.stdout

    def test_dashboard_date_input_has_descriptive_id_and_name(self):
        dashboard_template = read_dashboard_template()

        self.assertIn('id="dashboard-date"', dashboard_template)
        self.assertIn('name="dashboard_date"', dashboard_template)
        self.assertIn("data-dashboard-date", dashboard_template)

    def test_obtener_fecha_local_uses_browser_local_day_in_utc_minus_5(self):
        main_js = read_main_js()
        helper_source = extract_function(main_js, "obtenerFechaLocal")
        today_source = extract_function(main_js, "todayISO")

        self.assertNotIn("toISOString", helper_source)
        self.assertNotIn("toISOString", today_source)
        self.assertNotIn("getUTC", helper_source)

        cases = [
            ("fecha local cerca de medianoche UTC-5", [2026, 6, 12, 23, 45], "2026-07-12"),
            ("la hora del dia no cambia el resultado", [2026, 6, 12, 0, 5], "2026-07-12"),
            ("cambio de mes", [2026, 6, 31, 23, 45], "2026-07-31"),
            ("cambio de anio", [2026, 11, 31, 23, 45], "2026-12-31"),
            ("anio bisiesto", [2028, 1, 29, 23, 45], "2028-02-29"),
        ]
        script = textwrap.dedent(
            f"""
            const assert = require("assert");
            {helper_source}
            {today_source}

            assert.strictEqual(new Date(2026, 6, 12).getTimezoneOffset(), 300);
            const cases = {json.dumps(cases)};
            for (const [label, parts, expected] of cases) {{
              const actual = obtenerFechaLocal(new Date(...parts));
              assert.strictEqual(actual, expected, label);
            }}

            const RealDate = Date;
            global.Date = class extends RealDate {{
              constructor(...args) {{
                if (!args.length) return new RealDate(2026, 6, 12, 23, 45);
                return new RealDate(...args);
              }}
              static now() {{ return new RealDate(2026, 6, 12, 23, 45).getTime(); }}
              static parse(value) {{ return RealDate.parse(value); }}
              static UTC(...args) {{ return RealDate.UTC(...args); }}
            }};
            assert.strictEqual(todayISO(), "2026-07-12");
            """
        )

        self.run_node(script)

    def test_dashboard_sends_selected_date_to_api_without_utc_conversion(self):
        main_js = read_main_js()
        script = textwrap.dedent(
            f"""
            const assert = require("assert");
            const requestedUrls = [];
            const dateInput = {{
              value: "2026-08-15",
              dataset: {{}},
              addEventListener(eventName, handler) {{
                assert.strictEqual(eventName, "change");
                this.changeHandler = handler;
              }},
            }};
            function qs(selector) {{
              return selector === "[data-dashboard-date]" ? dateInput : null;
            }}
            function qsa() {{ return []; }}
            async function apiGet(url) {{
              requestedUrls.push(url);
              return {{
                fecha_operativa: dateInput.value,
                empleados_activos: 0,
                turnos_dia: 0,
                cobertura_actual: null,
                conflictos: 0,
                turnos_hoy: [],
                alertas: [],
                resumen_operativo: [],
              }};
            }}
            function setKpis() {{}}
            function renderDashboardShifts() {{}}
            function escapeHtml(value) {{ return String(value ?? ""); }}
            function emptyState(text) {{ return text; }}
            {extract_function(main_js, "obtenerFechaLocal")}
            {extract_function(main_js, "todayISO")}
            {extract_function(main_js, "initDashboard")}

            (async () => {{
              await initDashboard();
              assert.strictEqual(requestedUrls[0], "/api/dashboard/resumen?fecha=2026-08-15");
              assert.strictEqual(dateInput.dataset.bound, "true");

              dateInput.value = "2026-12-31";
              await dateInput.changeHandler();
              assert.strictEqual(requestedUrls[1], "/api/dashboard/resumen?fecha=2026-12-31");
            }})().catch((error) => {{
              console.error(error);
              process.exit(1);
            }});
            """
        )

        self.run_node(script)


if __name__ == "__main__":
    unittest.main()
