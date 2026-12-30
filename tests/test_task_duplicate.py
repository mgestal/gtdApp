"""Duplicar tarea: copia completa (etiquetas, fechas, subtareas, recurrencia y recordatorios futuros)."""
import unittest
from datetime import date, datetime, time
from pathlib import Path
from unittest.mock import MagicMock

import app as application
from gtd import tasks_ops
from gtd.views import tasks as tasks_views
from tests.support import patch_all

NOW_UTC = datetime(2026, 12, 30, 10, 0)
ROOT = Path(__file__).resolve().parent.parent

ORIGINAL = {
    "id": 5, "title": "Preparar informe", "notes": "Ver datos", "location": "Oficina",
    "due_date": date(2027, 1, 10), "due_time": time(9, 30), "start_date": date(2027, 1, 5),
    "recurrence_rule": None, "max_occurrences": None, "priority": 1,
    "project_id": 3, "folder_id": None, "completed_at": datetime(2026, 12, 1, 8, 0),
    "last_next_due_date": None, "deleted_at": None,
}
SUBTASKS = [{"title": "Paso 1", "description": "d", "due_date": date(2027, 1, 7),
             "completed_at": datetime(2026, 12, 2)},
            {"title": "Paso 2", "description": None, "due_date": None, "completed_at": None}]
REMINDERS = [
    # Futuro (relativo a la tarea): se copia
    {"kind": "relative", "fixed_at_utc": None, "offset_minutes": 30, "date_only_time": None,
     "send_telegram": 1, "send_browser": 0},
    # Fijo ya pasado: no se copia (el worker lo enviaría en el acto)
    {"kind": "fixed", "fixed_at_utc": datetime(2026, 12, 1, 9, 0), "offset_minutes": None,
     "date_only_time": None, "send_telegram": 1, "send_browser": 1},
    # Fijo futuro: se copia
    {"kind": "fixed", "fixed_at_utc": datetime(2027, 1, 9, 8, 0), "offset_minutes": None,
     "date_only_time": None, "send_telegram": 0, "send_browser": 1},
]


def fake_q(sql, params=()):
    if "FROM task_tags" in sql:
        return [{"tag_id": 11}, {"tag_id": 12}]
    if "FROM subtasks" in sql:
        return SUBTASKS
    if "FROM task_reminders" in sql:
        return REMINDERS
    return []


class DuplicateTaskOpsTests(unittest.TestCase):
    def run_dup(self, original=ORIGINAL, target=None):
        with patch_all("q1", return_value=dict(original)) as q1, patch_all("q", side_effect=fake_q), \
             patch_all("exec_sql", return_value=99) as exec_sql, \
             patch_all("next_project_task_sort_order", return_value=40):
            new_id = tasks_ops.duplicate_task(5, NOW_UTC, target=target)
        return new_id, exec_sql, q1

    def calls(self, exec_sql, prefix):
        return [c for c in exec_sql.call_args_list if c.args[0].lstrip().startswith(prefix)]

    def insert_values(self, exec_sql):
        call = self.calls(exec_sql, "INSERT INTO tasks")[0]
        cols = call.args[0].split("(", 1)[1].split(")", 1)[0].replace(" ", "").split(",")
        return dict(zip(cols, call.args[1]))

    def test_copies_task_fields_open(self):
        new_id, exec_sql, _ = self.run_dup()
        self.assertEqual(new_id, 99)
        values = self.insert_values(exec_sql)
        self.assertEqual(values["title"], "Preparar informe")
        self.assertEqual(values["notes"], "Ver datos")
        self.assertEqual(values["location"], "Oficina")
        self.assertEqual(values["due_date"], date(2027, 1, 10))
        self.assertEqual(values["due_time"], time(9, 30))
        self.assertEqual(values["start_date"], date(2027, 1, 5))
        self.assertEqual(values["priority"], 1)
        self.assertEqual(values["project_id"], 3)
        self.assertIsNone(values["folder_id"])
        self.assertEqual(values["sort_order"], 40)
        self.assertNotIn("completed_at", values)

    def test_original_query_reads_effective_date(self):
        _, _, q1 = self.run_dup()
        self.assertIn("recurring_task_runs", q1.call_args_list[0].args[0])
        self.assertIn("deleted_at IS NULL", q1.call_args_list[0].args[0])

    def test_periodic_uses_effective_date(self):
        periodic = dict(ORIGINAL, recurrence_rule="FREQ=WEEKLY;INTERVAL=1", max_occurrences=5,
                        due_date=date(2026, 11, 1), last_next_due_date=date(2027, 1, 3))
        _, exec_sql, _ = self.run_dup(periodic)
        values = self.insert_values(exec_sql)
        self.assertEqual(values["recurrence_rule"], "FREQ=WEEKLY;INTERVAL=1")
        self.assertEqual(values["max_occurrences"], 5)
        self.assertEqual(values["due_date"], date(2027, 1, 3))

    def test_copies_tags(self):
        _, exec_sql, _ = self.run_dup()
        tags = self.calls(exec_sql, "INSERT INTO task_tags")
        self.assertEqual([c.args[1] for c in tags], [(99, 11), (99, 12)])

    def test_copies_subtasks_uncompleted(self):
        _, exec_sql, _ = self.run_dup()
        subs = self.calls(exec_sql, "INSERT INTO subtasks")
        self.assertEqual(len(subs), 2)
        self.assertNotIn("completed_at", subs[0].args[0])
        self.assertEqual(subs[0].args[1], (99, "Paso 1", "d", date(2027, 1, 7)))

    def test_copies_only_future_reminders(self):
        _, exec_sql, _ = self.run_dup()
        rems = self.calls(exec_sql, "INSERT INTO task_reminders")
        self.assertEqual(len(rems), 2)
        kinds = [c.args[1][1] for c in rems]
        self.assertEqual(kinds, ["relative", "fixed"])
        self.assertIn(datetime(2027, 1, 9, 8, 0), rems[1].args[1])

    def test_target_folder(self):
        _, exec_sql, _ = self.run_dup(target=("folder", 8))
        values = self.insert_values(exec_sql)
        self.assertEqual(values["folder_id"], 8)
        self.assertIsNone(values["project_id"])
        self.assertIsNone(values["sort_order"])

    def test_target_project(self):
        _, exec_sql, _ = self.run_dup(dict(ORIGINAL, project_id=None, folder_id=8), target=("project", 4))
        values = self.insert_values(exec_sql)
        self.assertEqual(values["project_id"], 4)
        self.assertIsNone(values["folder_id"])
        self.assertEqual(values["sort_order"], 40)

    def test_missing_task(self):
        with patch_all("q1", return_value=None), patch_all("exec_sql") as exec_sql:
            self.assertIsNone(tasks_ops.duplicate_task(5, NOW_UTC))
        exec_sql.assert_not_called()


class DuplicateRoutesTests(unittest.TestCase):
    def test_form_route_redirects_to_copy(self):
        with application.app.test_request_context("/tasks/5/duplicate", method="POST", data={"next": "/folders/2"}), \
             patch_all("duplicate_task", return_value=99) as dup, patch_all("commit"), patch_all("rollback"), \
             patch_all("flash") as flash, patch_all("_mark_task_calendar_dirty", new=MagicMock()), \
             patch_all("deadline_warning", return_value=None):
            resp = tasks_views.task_duplicate(5)
        self.assertEqual(dup.call_args.args[0], 5)
        self.assertIsNone(dup.call_args.kwargs.get("target"))
        self.assertIn("/tasks/99/edit", resp.location)
        self.assertIn("next=", resp.location)
        flash.assert_called()

    def test_form_route_missing_task(self):
        with application.app.test_request_context("/tasks/5/duplicate", method="POST"), \
             patch_all("duplicate_task", return_value=None), patch_all("commit"), patch_all("rollback"):
            with self.assertRaises(Exception) as ctx:
                tasks_views.task_duplicate(5)
        self.assertEqual(getattr(ctx.exception, "code", None), 404)

    def api(self, body, dup_return=99, target_row=None):
        with application.app.test_request_context("/api/tasks/5/duplicate", method="POST", json=body), \
             patch_all("duplicate_task", return_value=dup_return) as dup, \
             patch_all("q1", return_value=target_row), patch_all("commit"), patch_all("rollback"), \
             patch_all("_mark_task_calendar_dirty", new=MagicMock()), \
             patch_all("deadline_warning", return_value=None), \
             patch_all("inject_sidebar_counts", return_value={"sidebar_counts": {"inbox": 2}}):
            resp = tasks_views.api_task_duplicate(5)
        resp, status = resp if isinstance(resp, tuple) else (resp, 200)
        return resp.get_json(), status, dup

    def test_api_duplicate_to_folder(self):
        data, status, dup = self.api({"target_type": "folder", "target_id": 8}, target_row={"id": 8})
        self.assertEqual(status, 200)
        self.assertEqual(data["task_id"], 99)
        self.assertEqual(data["counts"], {"inbox": 2})
        self.assertEqual(dup.call_args.kwargs["target"], ("folder", 8))

    def test_api_invalid_target(self):
        _, status, dup = self.api({"target_type": "folder", "target_id": 8}, target_row=None)
        self.assertEqual(status, 400)
        dup.assert_not_called()

    def test_api_missing_task(self):
        _, status, _ = self.api({"target_type": "folder", "target_id": 8}, dup_return=None, target_row={"id": 8})
        self.assertEqual(status, 404)


class DuplicateTemplateTests(unittest.TestCase):
    def test_edit_has_duplicate_button(self):
        source = (ROOT / "templates" / "task_edit.html").read_text(encoding="utf-8")
        self.assertIn("url_for('task_duplicate', task_id=task.id)", source)

    def test_base_exposes_duplicate_url(self):
        source = (ROOT / "templates" / "base.html").read_text(encoding="utf-8")
        self.assertIn("\"task_duplicate\": url_for('api_task_duplicate', task_id=0)", source)


if __name__ == "__main__":
    unittest.main()
