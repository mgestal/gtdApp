"""No hay rutas de depuración que expongan el entorno (contraseñas, claves)."""
import unittest

import app as application


class NoDebugRoutesTests(unittest.TestCase):
    def test_debug_env_route_removed(self):
        rules = {rule.rule for rule in application.app.url_map.iter_rules()}
        self.assertNotIn("/debug/env", rules)
        self.assertNotIn("debug_env", application.app.view_functions)


if __name__ == "__main__":
    unittest.main()
