"""Las tareas completadas mantienen los iconos de notas (📝) y ubicación (📍)."""
import unittest
from datetime import datetime

import app as application
from gtd.views import projects as projects_views
from tests.support import patch_all

DONE_TASK = {"id": 7, "title": "Hecha", "notes": "Una nota", "location": "Calle Mayor 1",
             "due_date": None, "due_time": None, "completed_at": datetime(2026, 12, 1, 10, 0),
             "recurrence_rule": None, "priority": None, "project_board_status": "done",
             "project_board_order": 7}


class CompletedTaskIconsTests(unittest.TestCase):
    def render(self, view, url, q1_value, q_side_effect):
        with application.app.test_request_context(url), \
             patch_all("q1", return_value=q1_value), \
             patch_all("q", side_effect=q_side_effect) as q, \
             patch_all("build_folder_breadcrumb", return_value=[]), \
             patch_all("load_tags_map", return_value={}), \
             patch_all("load_subtasks_map", return_value={}), patch_all("load_subtask_counts", return_value={}), \
             patch_all("render_template", side_effect=lambda name, **ctx: ctx):
            ctx = view()
        return ctx, q

    def test_project_completed_query_selects_location(self):
        def q(sql, params=()):
            return [DONE_TASK] if "completed_at IS NOT NULL" in sql and "ORDER BY completed_at" in sql else []
        project = {"id": 9, "name": "P", "description": "", "archived": 0, "archived_at": None,
                   "folder_id": None, "auto_promote_nextaction": 1, "board_visible": 0, "board_columns": None}
        _, q_mock = self.render(lambda: projects_views.project_detail(9), "/projects/9", project, q)
        done_sql = next(c.args[0] for c in q_mock.call_args_list if "ORDER BY completed_at" in c.args[0])
        self.assertIn("location", done_sql)


class CompletedTemplateIconsTests(unittest.TestCase):
    """Las tablas de «Tareas completadas» pintan 📝 y 📍 igual que las activas."""

    def section(self, template, loop):
        source = application.app.jinja_env.loader.get_source(application.app.jinja_env, template)[0]
        start = source.index(loop)
        return source[start:source.index("{% endfor %}\n        </tbody>", start)]

    def test_project_completed_section_has_icons(self):
        section = self.section("project_detail.html", "{% for t in done_tasks %}")
        self.assertIn("{% if t.notes %}", section)
        self.assertIn("{% if t.location %}", section)

    def test_folder_completed_section_has_icons(self):
        section = self.section("folder_detail.html", "{% for t in completed_tasks %}")
        self.assertIn("{% if t.notes %}", section)
        self.assertIn("{% if t.location %}", section)


if __name__ == "__main__":
    unittest.main()
