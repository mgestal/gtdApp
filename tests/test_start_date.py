"""Fecha de inicio (start_date): token «>fecha», alta/edición y aviso «empieza el dd-mm»."""
import importlib
import re
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import MagicMock

import app as application
from gtd import context as context_module
from gtd.quick_entry import extract_start_date_from_quick, parse_quick_entry
from gtd.views import tasks as tasks_views
from tests.support import patch_all

TODAY = date(2026, 12, 15)  # martes
ROOT = Path(__file__).resolve().parent.parent


class StartTokenTests(unittest.TestCase):
    def setUp(self):
        self.today = patch_all("_today_madrid", return_value=TODAY)
        self.today.start()
        self.addCleanup(self.today.stop)

    def test_relative_days(self):
        entry = parse_quick_entry("Renovar DNI >+7")
        self.assertEqual(entry.start_date, date(2026, 12, 22))
        self.assertIsNone(entry.due_date)
        self.assertEqual(entry.title, "Renovar DNI")

    def test_start_and_due_together(self):
        entry = parse_quick_entry("Declaración >mañana *25-12")
        self.assertEqual(entry.start_date, date(2026, 12, 16))
        self.assertEqual(entry.due_date, date(2026, 12, 25))
        self.assertEqual(entry.title, "Declaración")

    def test_weekday_is_not_a_due_date(self):
        entry = parse_quick_entry("Llamar >lunes")
        self.assertEqual(entry.start_date, date(2026, 12, 21))
        self.assertIsNone(entry.due_date)

    def test_full_date(self):
        self.assertEqual(parse_quick_entry("X >10-01-2027").start_date, date(2027, 1, 10))
        self.assertEqual(parse_quick_entry("X >hoy").start_date, TODAY)

    def test_greater_than_inside_text_is_ignored(self):
        entry = parse_quick_entry("Comparar a > b")
        self.assertIsNone(entry.start_date)
        self.assertEqual(entry.title, "Comparar a > b")

    def test_quoted_is_literal(self):
        entry = parse_quick_entry('Leer ">+7"')
        self.assertIsNone(entry.start_date)
        self.assertEqual(entry.title, "Leer >+7")

    def test_invalid_date_raises(self):
        with self.assertRaises(ValueError):
            extract_start_date_from_quick("X >32-13")

    def test_url_is_literal(self):
        entry = parse_quick_entry("Ver https://example.com/a>+7")
        self.assertIsNone(entry.start_date)


def _insert_call(exec_sql):
    return next(c for c in exec_sql.call_args_list if c.args[0].lstrip().startswith("INSERT INTO tasks"))


class CreateAndEditTests(unittest.TestCase):
    def common_patches(self):
        return [patch_all("_today_madrid", return_value=TODAY), patch_all("q1", return_value=None),
                patch_all("q", return_value=[]), patch_all("commit"), patch_all("rollback"), patch_all("flash"),
                patch_all("_mark_task_calendar_dirty", new=MagicMock())]

    def run_view(self, view, url, form):
        patches = self.common_patches()
        exec_sql = patch_all("exec_sql", return_value=11)
        with application.app.test_request_context(url, method="POST", data=form):
            for p in patches:
                p.start()
            mock = exec_sql.start()
            try:
                view()
            finally:
                exec_sql.stop()
                for p in reversed(patches):
                    p.stop()
        return mock

    def test_task_create_stores_start_date(self):
        exec_sql = self.run_view(tasks_views.task_create, "/tasks/create", {"quick": "Renovar DNI >+7"})
        call = _insert_call(exec_sql)
        self.assertIn("start_date", call.args[0])
        self.assertIn(date(2026, 12, 22), call.args[1])

    def test_quick_add_stores_start_date(self):
        exec_sql = self.run_view(tasks_views.task_quick_add, "/tasks/quick_add",
                                 {"quick": "Paso >lunes", "folder_id": "3"})
        call = _insert_call(exec_sql)
        self.assertIn("start_date", call.args[0])
        self.assertIn(date(2026, 12, 21), call.args[1])

    def run_edit(self, form):
        task = {"id": 5, "title": "T", "notes": None, "location": None, "due_date": None, "due_time": None,
                "start_date": date(2026, 12, 20), "project_id": None, "folder_id": None, "recurrence_rule": None,
                "max_occurrences": None, "priority": None, "completed_at": None, "archived": 0, "deleted_at": None}
        with application.app.test_request_context("/tasks/5/edit", method="POST", data=dict(form, next="/")), \
             patch_all("_today_madrid", return_value=TODAY), \
             patch_all("q1", side_effect=lambda sql, params=(): task if "FROM tasks" in sql else {"total": 0, "done": 0}), \
             patch_all("q", return_value=[]), \
             patch_all("exec_sql") as exec_sql, patch_all("commit"), patch_all("rollback"), \
             patch_all("flash"), patch_all("_mark_task_calendar_dirty", new=MagicMock()):
            tasks_views.task_edit(5)
        return next(c for c in exec_sql.call_args_list if c.args[0].lstrip().startswith("UPDATE tasks SET title"))

    def test_edit_form_field(self):
        update = self.run_edit({"title": "T", "start_date": "2027-01-10"})
        self.assertIn("start_date=%s", update.args[0])
        self.assertIn(date(2027, 1, 10), update.args[1])

    def test_edit_token_in_title(self):
        update = self.run_edit({"title": "T >+3"})
        self.assertIn(date(2026, 12, 18), update.args[1])
        self.assertIn("T", update.args[1])

    def test_edit_empty_field_clears(self):
        update = self.run_edit({"title": "T", "start_date": ""})
        params = update.args[1]
        start_index = [p.strip() for p in update.args[0].split("SET", 1)[1].split("WHERE")[0].split(",")].index("start_date=%s")
        self.assertIsNone(params[start_index])

    def test_edit_select_reads_start_date(self):
        with application.app.test_request_context("/tasks/5/edit"), \
             patch_all("q1", return_value=None) as q1, patch_all("q", return_value=[]), patch_all("flash"):
            try:
                tasks_views.task_edit(5)
            except Exception:
                pass
        self.assertIn("start_date", q1.call_args_list[0].args[0])


class StartBadgeTests(unittest.TestCase):
    def badge(self, task_id):
        def q(sql, params=()):
            if "start_date" in sql:
                return [{"id": 7, "start_date": date(2026, 12, 22)}]
            return []
        with application.app.test_request_context("/"), \
             patch_all("_today_madrid", return_value=TODAY), \
             patch_all("q", side_effect=q) as q_mock, \
             patch_all("load_folder_tree", return_value=[]):
            ctx = context_module.inject_common()
            html = str(ctx["start_badge"](task_id))
        start_sql = next(c for c in q_mock.call_args_list if "start_date" in c.args[0])
        return html, start_sql

    def test_future_start_shows_badge(self):
        html, sql = self.badge(7)
        self.assertIn("task-start-badge", html)
        self.assertIn("empieza el 22-12", html)
        self.assertIn("start_date >", sql.args[0])
        self.assertIn(TODAY, sql.args[1])

    def test_other_task_has_no_badge(self):
        html, _ = self.badge(8)
        self.assertEqual(html, "")


class TemplatesTests(unittest.TestCase):
    def test_every_reminder_badge_has_start_badge(self):
        for path in sorted((ROOT / "templates").rglob("*.html")):
            source = path.read_text(encoding="utf-8")
            reminders = re.findall(r"reminder_badge\((\w+)\.id\)", source)
            starts = re.findall(r"start_badge\((\w+)\.id\)", source)
            with self.subTest(template=path.name):
                self.assertEqual(sorted(reminders), sorted(starts))

    def test_edit_form_has_start_date_field(self):
        source = (ROOT / "templates" / "task_edit.html").read_text(encoding="utf-8")
        self.assertIn('name="start_date"', source)

    def test_css_dims_not_started_rows(self):
        css = (ROOT / "static" / "style.css").read_text(encoding="utf-8")
        self.assertIn(".task-start-badge", css)
        self.assertIn(":has(.task-start-badge)", css)


class MigrationTests(unittest.TestCase):
    def test_migration_adds_column_and_index(self):
        module = importlib.import_module("migrations.0006_fecha_inicio")
        ctx = MagicMock()
        module.upgrade(ctx)
        sql = " ".join(c.args[0] for c in ctx.exec_sql.call_args_list)
        self.assertIn("ADD COLUMN IF NOT EXISTS start_date DATE", sql)
        self.assertIn("idx_tasks_start_date", sql)
        self.assertIn("IF NOT EXISTS idx_tasks_start_date", sql)


if __name__ == "__main__":
    unittest.main()
