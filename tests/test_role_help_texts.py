"""I0005: los textos de ayuda usan el nombre canónico configurado de NextAction, no uno fijo."""
import re
import unittest

from gtd.config import BASE_DIR

FIXED_TAG_RE = re.compile(r"@NextAction\b|etiqueta NextAction|<code>NextAction</code>")


class RoleHelpTextsTests(unittest.TestCase):
    def test_templates_do_not_hardcode_the_next_action_tag(self):
        for path in sorted((BASE_DIR / "templates").rglob("*.html")):
            text = path.read_text(encoding="utf-8")
            with self.subTest(template=str(path.relative_to(BASE_DIR))):
                self.assertEqual(FIXED_TAG_RE.findall(text), [])

    def test_static_scripts_do_not_hardcode_the_next_action_tag(self):
        for path in sorted((BASE_DIR / "static").glob("*.js")):
            with self.subTest(script=path.name):
                self.assertNotIn("@NextAction", path.read_text(encoding="utf-8"))

    def test_config_passes_the_canonical_tag_to_scripts(self):
        base = (BASE_DIR / "templates" / "base.html").read_text(encoding="utf-8")
        self.assertIn('"nextActionTag": R_TAG.next_action', base)


if __name__ == "__main__":
    unittest.main()
