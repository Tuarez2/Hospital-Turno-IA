"""Pruebas para evitar credenciales antiguas en la documentación."""

import os
import unittest


ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = [
    os.path.join(ROOT_DIR, "README.md"),
    os.path.join(ROOT_DIR, "docs", "guia_demo.md"),
    os.path.join(ROOT_DIR, "docs", "api_endpoints.md"),
]


class DocumentationNoCredentialsTestCase(unittest.TestCase):
    def test_documentacion_no_contiene_credenciales_anteriores(self):
        forbidden = (
            "Admin" + "123!",
            "Empleado" + "123!",
        )
        for path in FILES:
            with self.subTest(path=os.path.relpath(path, ROOT_DIR)):
                content = open(path, encoding="utf-8").read()
                for item in forbidden:
                    self.assertNotIn(item, content)


if __name__ == "__main__":
    unittest.main()
