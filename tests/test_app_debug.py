"""Pruebas de arranque seguro y activación explícita de debug."""

import os
import sys
import unittest


sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import Config


APP_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "app.py",
)


class AppDebugTestCase(unittest.TestCase):
    def test_debug_desactivado_si_no_existe_variable(self):
        previous = os.environ.pop("FLASK_DEBUG", None)
        try:
            self.assertFalse(Config.flask_debug_enabled())
        finally:
            if previous is not None:
                os.environ["FLASK_DEBUG"] = previous

    def test_app_no_fija_debug_true_en_arranque_directo(self):
        source = open(APP_PATH, encoding="utf-8").read()
        self.assertNotIn("debug=True", source)

    def test_debug_acepta_valores_validos_para_activar_o_desactivar(self):
        cases = {
            "true": True,
            "1": True,
            "yes": True,
            "si": True,
            "false": False,
            "0": False,
            "no": False,
        }
        previous = os.environ.get("FLASK_DEBUG")
        try:
            for value, expected in cases.items():
                with self.subTest(value=value):
                    os.environ["FLASK_DEBUG"] = value
                    self.assertEqual(Config.flask_debug_enabled(), expected)
        finally:
            if previous is None:
                os.environ.pop("FLASK_DEBUG", None)
            else:
                os.environ["FLASK_DEBUG"] = previous

    def test_valores_invalidos_no_activan_debug(self):
        previous = os.environ.get("FLASK_DEBUG")
        try:
            for value in ("maybe", "debug", "on-demand", "verdadero?"):
                with self.subTest(value=value):
                    os.environ["FLASK_DEBUG"] = value
                    self.assertFalse(Config.flask_debug_enabled())
        finally:
            if previous is None:
                os.environ.pop("FLASK_DEBUG", None)
            else:
                os.environ["FLASK_DEBUG"] = previous


if __name__ == "__main__":
    unittest.main()
