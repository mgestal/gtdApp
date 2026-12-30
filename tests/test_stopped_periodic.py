"""Periódica detenida: al quitar la recurrencia se conserva el acceso al historial de ejecuciones."""
import re
import unittest
from datetime import date, datetime
from pathlib import Path

import app as application
from gtd import context as context_module
from gtd.views import periodic as periodic_views
from tests.support import patch_all

ROOT = Path(__file__).resolve().parent.parent
STOPPED_SQL_MARK = "recurring_task_runs"


class BadgeTests(unittest.TestCase):
    def badge(self, task_id):
        def q(sql, params=()):
            if STOPPED_SQL_MARK in sql:
                return [{"task_id": 7}]
            return []
        with application.app.test_request_context("/folders/3"), \
             patch_all("q", side_effect=q) as q_mock, patch_all("load_folder_tree", return_value=[]):
            ctx = context_module.inject_common()
            html = str(ctx["stopped_periodic_badge"](task_id))
            str(ctx["stopped_periodic_badge"](task_id))
        queries = [c for c in q_mock.call_args_list if STOPPED_SQL_MARK in c.args[0]]
        return html, queries

    def test_stopped_task_has_history_pill(self):
        html, queries = self.badge(7)
        self.assertIn("⟲ historial", html)
        self.assertIn("/tasks/7/periodic-history", html)
        self.assertIn("next=", html)
        self.assertEqual(len(queries), 1)
        sql = queries[0].args[0]
        self.assertIn("recurrence_rule", sql)

    def test_other_task_has_no_pill(self):
        html, _ = self.badge(8)
        self.assertEqual(html, "")

    def test_every_task_row_has_stopped_periodic_badge(self):
        for path in sorted((ROOT / "templates").rglob("*.html")):
            if path.name == "task_edit.html":  # enlace propio junto al campo de recurrencia
                continue
            source = path.read_text(encoding="utf-8")
            reminders = re.findall(r"reminder_badge\((\w+)\.id\)", source)
            badges = re.findall(r"stopped_periodic_badge\((\w+)\.id\)", source)
            with self.subTest(template=path.name):
                self.assertEqual(sorted(reminders), sorted(badges))

    def test_task_edit_links_to_previous_runs(self):
        source = (ROOT / "templates" / "task_edit.html").read_text(encoding="utf-8")
        self.assertIn("stopped_periodic_badge(task.id)", source)


TASK = {"id": 7, "title": "Regar", "due_date": date(2027, 1, 5), "due_time": None, "recurrence_rule": None,
        "project_id": None, "project_name": None, "folder_id": None, "folder_name": None}
RUN = {"executed_at": datetime(2026, 12, 20, 9, 0), "previous_due_date": date(2026, 12, 20),
       "next_due_date": date(2026, 12, 27)}


class HistoryPageTests(unittest.TestCase):
    def call(self, total, render=False, rule=None):
        def q1(sql, params=()):
            if "COUNT(*)" in sql:
                return {"c": total}
            return dict(TASK, recurrence_rule=rule)
        captured = {}

        def fake_render(tpl, **ctx):
            captured.update(ctx)
            return "ok"
        patches = [patch_all("q1", side_effect=q1), patch_all("q", side_effect=lambda sql, params=(): [RUN] if total and "executed_at" in sql else []),
                   patch_all("flash")]
        if not render:
            patches.append(patch_all("render_template", side_effect=fake_render))
        with application.app.test_request_context("/tasks/7/periodic-history?next=/home"):
            for p in patches:
                p.start()
            try:
                result = periodic_views.task_periodic_history(7)
                if render:
                    result = str(result)
            finally:
                for p in reversed(patches):
                    p.stop()
        return result, captured

    def test_stopped_task_with_runs_shows_history(self):
        result, ctx = self.call(total=1)
        self.assertEqual(result, "ok")
        self.assertTrue(ctx["stopped"])
        self.assertEqual(ctx["runs"], [RUN])

    def test_never_periodic_task_is_redirected(self):
        result, ctx = self.call(total=0)
        self.assertEqual(result.status_code, 302)
        self.assertEqual(ctx, {})

    def test_stopped_page_is_read_only(self):
        with patch_all("load_folder_tree", return_value=[]):
            html, _ = self.call(total=1, render=True)
        self.assertIn("Ya no es periódica", html)
        self.assertNotIn("Deshacer última ejecución", html)
        self.assertIn("27-12-2026", html)

    def test_periodic_page_keeps_undo(self):
        with patch_all("load_folder_tree", return_value=[]):
            html, _ = self.call(total=1, render=True, rule="FREQ=WEEKLY;INTERVAL=1")
        self.assertIn("Deshacer última ejecución", html)
        self.assertNotIn("Ya no es periódica", html)


if __name__ == "__main__":
    unittest.main()
