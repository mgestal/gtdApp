"""Fecha límite de proyecto: avisos (sin bloquear), marca ⚠ en las tareas, revisión y feed ICS."""
import importlib
import re
import unittest
from datetime import date, datetime, timezone
from pathlib import Path
from unittest.mock import MagicMock

import app as application
from gtd import context as context_module
from gtd import deadlines
from gtd import weekly_review
from gtd.ics import build_ics
from gtd.views import projects as projects_views
from gtd.views import tasks as tasks_views
from tests.support import patch_all

TODAY = date(2026, 12, 30)
ROOT = Path(__file__).resolve().parent.parent
WARNING = "La fecha 15-01-2027 es posterior a la fecha límite del proyecto «Web» (10-01-2027)."


class LabelTests(unittest.TestCase):
    def test_labels(self):
        self.assertEqual(deadlines.deadline_label(None, TODAY), "")
        self.assertEqual(deadlines.deadline_label(TODAY, TODAY), "vence hoy")
        self.assertEqual(deadlines.deadline_label(date(2026, 12, 31), TODAY), "queda 1 día")
        self.assertEqual(deadlines.deadline_label(date(2027, 1, 4), TODAY), "quedan 5 días")
        self.assertEqual(deadlines.deadline_label(date(2026, 12, 29), TODAY), "vencida hace 1 día")
        self.assertEqual(deadlines.deadline_label(date(2026, 12, 27), TODAY), "vencida hace 3 días")


class WarningTests(unittest.TestCase):
    def warn(self, row):
        with patch_all("q1", return_value=row) as q1:
            msg = deadlines.deadline_warning(7)
        return msg, q1

    def test_after_deadline(self):
        msg, q1 = self.warn({"due_date": date(2027, 1, 15), "deadline": date(2027, 1, 10), "project_name": "Web"})
        self.assertEqual(msg, WARNING)
        sql = q1.call_args.args[0]
        self.assertIn("recurring_task_runs", sql)
        self.assertIn("p.deadline", sql)

    def test_on_or_before_deadline(self):
        self.assertIsNone(self.warn({"due_date": date(2027, 1, 10), "deadline": date(2027, 1, 10),
                                     "project_name": "Web"})[0])

    def test_without_deadline_or_date(self):
        self.assertIsNone(self.warn({"due_date": date(2027, 1, 15), "deadline": None, "project_name": "Web"})[0])
        self.assertIsNone(self.warn({"due_date": None, "deadline": date(2027, 1, 10), "project_name": "Web"})[0])
        self.assertIsNone(self.warn(None)[0])


class BadgeTests(unittest.TestCase):
    def badge(self, task_id):
        def q(sql, params=()):
            if "p.deadline" in sql:
                return [{"id": 7, "deadline": date(2027, 1, 10)}]
            return []
        with application.app.test_request_context("/"), \
             patch_all("_today_madrid", return_value=TODAY), \
             patch_all("q", side_effect=q) as q_mock, patch_all("load_folder_tree", return_value=[]):
            ctx = context_module.inject_common()
            html = str(ctx["deadline_badge"](task_id))
            html_again = str(ctx["deadline_badge"](task_id))
        queries = [c for c in q_mock.call_args_list if "p.deadline" in c.args[0]]
        return html, html_again, queries

    def test_task_after_deadline_has_badge(self):
        html, _, queries = self.badge(7)
        self.assertIn("task-deadline-badge", html)
        self.assertIn("10-01-2027", html)
        self.assertEqual(len(queries), 1)

    def test_lazy_single_query(self):
        _, _, queries = self.badge(7)
        self.assertEqual(len(queries), 1)

    def test_other_task_has_no_badge(self):
        self.assertEqual(self.badge(8)[0], "")

    def test_every_task_row_has_deadline_badge(self):
        for path in sorted((ROOT / "templates").rglob("*.html")):
            source = path.read_text(encoding="utf-8")
            reminders = re.findall(r"reminder_badge\((\w+)\.id\)", source)
            badges = re.findall(r"deadline_badge\((\w+)\.id\)", source)
            with self.subTest(template=path.name):
                self.assertEqual(sorted(reminders), sorted(badges))


class TaskRoutesWarnTests(unittest.TestCase):
    """Crear, editar, posponer y mover avisan (flash «warning») sin bloquear."""

    def run_post(self, view, url, form, q1=None):
        with application.app.test_request_context(url, method="POST", data=form), \
             patch_all("_today_madrid", return_value=TODAY), \
             patch_all("q1", side_effect=q1 or (lambda sql, params=(): None)), patch_all("q", return_value=[]), \
             patch_all("exec_sql", return_value=11), patch_all("commit"), patch_all("rollback"), \
             patch_all("flash") as flash, patch_all("_mark_task_calendar_dirty", new=MagicMock()), \
             patch_all("deadline_warning", return_value=WARNING) as warn:
            view()
        return flash, warn

    def assert_warned(self, flash, warn, task_id):
        warn.assert_called_with(task_id)
        flash.assert_any_call(WARNING, "warning")

    def test_task_create(self):
        flash, warn = self.run_post(tasks_views.task_create, "/tasks/create", {"quick": "Algo *15-01-2027", "project_id": "3"})
        self.assert_warned(flash, warn, 11)

    def test_quick_add(self):
        flash, warn = self.run_post(tasks_views.task_quick_add, "/tasks/quick_add", {"quick": "Algo *15-01-2027", "project_id": "3"})
        self.assert_warned(flash, warn, 11)

    def test_task_edit(self):
        task = {"id": 5, "title": "T", "notes": None, "location": None, "due_date": None, "due_time": None,
                "start_date": None, "project_id": 3, "folder_id": None, "recurrence_rule": None,
                "max_occurrences": None, "priority": None, "completed_at": None, "archived": 0, "deleted_at": None}
        flash, warn = self.run_post(lambda: tasks_views.task_edit(5), "/tasks/5/edit",
                                    {"title": "T", "due_date": "2027-01-15", "project_id": "3", "next": "/"},
                                    q1=lambda sql, params=(): task if "FROM tasks" in sql else {"total": 0, "done": 0})
        self.assert_warned(flash, warn, 5)

    def test_postpone(self):
        flash, warn = self.run_post(lambda: tasks_views.task_postpone(5), "/tasks/5/postpone", {"mode": "week"},
                                    q1=lambda sql, params=(): {"id": 5, "due_date": date(2027, 1, 9)})
        self.assert_warned(flash, warn, 5)

    def test_api_move_returns_warning(self):
        with application.app.test_request_context("/api/tasks/5/move", method="POST",
                                                  json={"target_type": "project", "target_id": 3}), \
             patch_all("q1", return_value={"id": 3}), patch_all("exec_sql"), patch_all("commit"), \
             patch_all("rollback"), patch_all("next_project_task_sort_order", return_value=1), \
             patch_all("deadline_warning", return_value=WARNING), \
             patch_all("inject_sidebar_counts", return_value={"sidebar_counts": {}}):
            resp = tasks_views.api_task_move(5)
        self.assertEqual(resp.get_json()["warning"], WARNING)


class InboxProcessWarnTests(unittest.TestCase):
    def test_schedule_into_project_warns(self):
        task = {"id": 10, "title": "T", "notes": None, "completed_at": None, "due_date": None,
                "recurrence_rule": None, "max_occurrences": None, "project_id": None, "folder_id": None,
                "archived": 0, "last_next_due_date": None}
        from gtd.views import inbox as inbox_views
        form = {"action": "schedule", "due_date": "2027-01-15", "destination": "project:3"}
        with application.app.test_request_context("/inbox/process/10", method="POST", data=form), \
             patch_all("q1", return_value=task), patch_all("q", return_value=[]), \
             patch_all("exec_sql"), patch_all("commit"), patch_all("rollback"), \
             patch_all("next_project_task_sort_order", return_value=1), \
             patch_all("_mark_task_calendar_dirty", new=MagicMock()), \
             patch_all("flash") as flash, patch_all("deadline_warning", return_value=WARNING) as warn:
            inbox_views.inbox_process_action(10)
        warn.assert_called_with(10)
        flash.assert_any_call(WARNING, "warning")


class ProjectEditTests(unittest.TestCase):
    def edit(self, form, over=0):
        proj = {"id": 3, "name": "Web", "description": None, "folder_id": None, "archived": 0,
                "auto_promote_nextaction": None, "deadline": None}

        def q1(sql, params=()):
            if "COUNT" in sql:
                return {"c": over}
            return proj
        with application.app.test_request_context("/projects/3/edit", method="POST", data=form), \
             patch_all("q1", side_effect=q1), patch_all("q", return_value=[]), \
             patch_all("exec_sql") as exec_sql, patch_all("commit"), patch_all("rollback"), \
             patch_all("flash") as flash:
            projects_views.project_edit(3)
        update = next(c for c in exec_sql.call_args_list if c.args[0].startswith("UPDATE projects"))
        return update, flash

    def test_saves_deadline(self):
        update, _ = self.edit({"name": "Web", "deadline": "2027-01-10"})
        self.assertIn("deadline=%s", update.args[0])
        self.assertIn(date(2027, 1, 10), update.args[1])

    def test_empty_clears(self):
        update, _ = self.edit({"name": "Web", "deadline": ""})
        cols = [c.strip() for c in update.args[0].split("SET", 1)[1].split("WHERE")[0].split(",")]
        self.assertIsNone(update.args[1][cols.index("deadline=%s")])

    def test_warns_about_tasks_after_deadline(self):
        _, flash = self.edit({"name": "Web", "deadline": "2027-01-10"}, over=2)
        messages = [c.args for c in flash.call_args_list if len(c.args) > 1 and c.args[1] == "warning"]
        self.assertTrue(messages)
        self.assertIn("2 tareas", messages[0][0])

    def test_edit_form_has_field(self):
        source = (ROOT / "templates" / "project_edit.html").read_text(encoding="utf-8")
        self.assertIn('name="deadline"', source)

    def test_detail_and_list_show_deadline(self):
        for name in ("project_detail.html", "projects.html"):
            source = (ROOT / "templates" / name).read_text(encoding="utf-8")
            with self.subTest(template=name):
                self.assertIn("deadline_label(", source)

    def test_detail_and_list_select_deadline(self):
        source = (ROOT / "gtd" / "views" / "projects.py").read_text(encoding="utf-8")
        self.assertIn("p.description, p.deadline", source)
        self.assertIn("SELECT id, name, description, deadline, archived", source)


class ReviewTests(unittest.TestCase):
    def test_deadline_alerts(self):
        rows = [{"id": 1, "name": "A", "folder_name": None, "deadline": date(2026, 12, 28), "pending": 2},
                {"id": 2, "name": "B", "folder_name": "F", "deadline": date(2027, 1, 4), "pending": 0}]
        with patch_all("q", return_value=rows) as q:
            result = weekly_review.projects_deadline_alerts(TODAY)
        sql, params = q.call_args.args
        self.assertIn("p.deadline IS NOT NULL", sql)
        self.assertIn("p.deadline <= %s", sql)
        self.assertIn(date(2027, 1, 6), params)
        self.assertEqual([r["days_left"] for r in result], [-2, 5])

    def test_review_template_lists_alerts(self):
        source = (ROOT / "templates" / "review.html").read_text(encoding="utf-8")
        self.assertIn("{% for p in deadline_projects %}", source)


class IcsDeadlineTests(unittest.TestCase):
    def test_project_deadline_event(self):
        now = datetime(2026, 12, 30, 10, 0, tzinfo=timezone.utc)
        text = build_ics([], now, deadlines=[{"id": 3, "name": "Web", "deadline": date(2027, 1, 10)}],
                         project_url=lambda p: f"https://x/projects/{p['id']}")
        lines = text.split("\r\n")
        self.assertIn("UID:project-3-deadline@gtdapp", lines)
        self.assertIn("DTSTART;VALUE=DATE:20270110", lines)
        self.assertIn("DTEND;VALUE=DATE:20270111", lines)
        self.assertIn("SUMMARY:Fecha límite: Web", lines)
        self.assertIn("URL:https://x/projects/3", lines)


class MigrationTests(unittest.TestCase):
    def test_migration_adds_deadline(self):
        module = importlib.import_module("migrations.0009_fecha_limite_proyectos")
        ctx = MagicMock()
        module.upgrade(ctx)
        sql = " ".join(c.args[0] for c in ctx.exec_sql.call_args_list)
        self.assertIn("ALTER TABLE projects ADD COLUMN IF NOT EXISTS deadline DATE", sql)


if __name__ == "__main__":
    unittest.main()
