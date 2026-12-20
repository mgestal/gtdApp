"""I0004: el JS común vive en static/ y base.html solo pasa datos (window.GTD_CONFIG)."""
import re
import unittest

import app as application
from gtd.config import BASE_DIR

BASE = (BASE_DIR / "templates" / "base.html").read_text(encoding="utf-8")
STATIC_SCRIPTS = ("base_dialogs.js", "sidebar.js", "drag_drop.js", "shortcuts.js", "pwa.js")
INLINE_RE = re.compile(r"<script>(.*?)</script>", re.S)
CONFIG_LINE_RE = re.compile(r"^\s*(//.*|window\.[A-Za-z_]+\s*=\s*.+;)?\s*$")


class BaseTemplateScriptsTests(unittest.TestCase):
    def test_inline_scripts_only_set_configuration(self):
        for body in INLINE_RE.findall(BASE):
            for line in body.splitlines():
                with self.subTest(line=line.strip()):
                    self.assertRegex(line, CONFIG_LINE_RE)

    def test_static_scripts_exist_and_are_versioned(self):
        for name in STATIC_SCRIPTS:
            with self.subTest(script=name):
                self.assertTrue((BASE_DIR / "static" / name).is_file())
                self.assertRegex(BASE, rf"filename='{re.escape(name)}', v=\d+")

    def test_config_has_urls_for_scripts(self):
        self.assertIn("window.GTD_CONFIG", BASE)
        for endpoint in ("api_task_add_tag", "api_task_remove_tag", "api_task_move", "api_project_move",
                         "api_folder_move", "api_sidebar_tags_task_visibility", "service_worker",
                         "projects", "next_actions", "inbox_process", "kanban"):
            with self.subTest(endpoint=endpoint):
                self.assertIn(f"url_for('{endpoint}'", BASE)


class ReviewFiltersPageTests(unittest.TestCase):
    def test_page_is_a_template_with_its_own_route(self):
        self.assertFalse((BASE_DIR / "static" / "review_filters.html").exists())
        self.assertTrue((BASE_DIR / "templates" / "review_filters.html").is_file())
        rule = {r.endpoint: r.rule for r in application.app.url_map.iter_rules()}
        self.assertEqual(rule.get("review_filters"), "/review/filtros")

    def test_links_use_the_route(self):
        for rel in ("templates/review.html", "templates/manual/index.html"):
            text = (BASE_DIR / rel).read_text(encoding="utf-8")
            with self.subTest(template=rel):
                self.assertNotIn("review_filters.html", text)
                self.assertIn("url_for('review_filters')", text)


if __name__ == "__main__":
    unittest.main()
