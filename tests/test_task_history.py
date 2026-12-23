"""Tests del bloque «Historial» de Editar tarea (gtd/task_history.py)."""
import unittest
from datetime import datetime
from unittest.mock import patch

import app as application
from gtd import task_history as th
from gtd.views import tasks as task_views

T0 = datetime(2026, 12, 24, 10, 0, 0)


def ev(event_type, old=None, new=None, at=T0, id_=1):
    return {"id": id_, "event_type": event_type, "old_value": old, "new_value": new, "created_at": at}


NAMES = {"projects": {5: "Casa"}, "folders": {3: "Algún día"}}


def texts(events, names=NAMES):
    return [r["text"] for r in th.describe_events(events, names["projects"], names["folders"])]


class DescribeEventsTests(unittest.TestCase):
    def test_created_and_moved_use_location_names(self):
        self.assertEqual(texts([ev("created", new="inbox")]), ["Creada en Inbox"])
        self.assertEqual(texts([ev("moved", "inbox", "p:5")]), ["Movida de Inbox a proyecto «Casa»"])
        self.assertEqual(texts([ev("moved", "p:5", "f:3")]), ["Movida de proyecto «Casa» a carpeta «Algún día»"])

    def test_unknown_location_ids_are_marked_as_deleted(self):
        self.assertEqual(texts([ev("moved", "p:9", "f:8")]),
                         ["Movida de proyecto #9 (borrado) a carpeta #8 (borrada)"])

    def test_due_changes(self):
        self.assertEqual(texts([ev("due_changed", None, "2026-12-28")]), ["Fecha fijada: 28-12-2026"])
        self.assertEqual(texts([ev("due_changed", "2026-12-28", None)]), ["Fecha quitada (era 28-12-2026)"])
        self.assertEqual(texts([ev("due_changed", "2026-12-24", "2026-12-28")]),
                         ["Aplazada del 24-12-2026 al 28-12-2026 (+4 días)"])
        self.assertEqual(texts([ev("due_changed", "2026-12-24", "2026-12-25")]),
                         ["Aplazada del 24-12-2026 al 25-12-2026 (+1 día)"])
        self.assertEqual(texts([ev("due_changed", "2026-12-28", "2026-12-24")]),
                         ["Adelantada del 28-12-2026 al 24-12-2026"])

    def test_completed_reopened_and_runs(self):
        self.assertEqual(texts([ev("completed", new="2026-12-24 10:00:00")]), ["Completada"])
        self.assertEqual(texts([ev("reopened", old="2026-12-24 10:00:00")]), ["Reabierta"])
        self.assertEqual(texts([ev("run", "2026-12-24", "2026-12-31")]),
                         ["Hecha la de 24-12-2026; la siguiente vence el 31-12-2026"])
        self.assertEqual(texts([ev("run", "2026-12-24", None)]),
                         ["Hecha la de 24-12-2026; era la última repetición"])

    def test_due_change_of_a_run_is_folded_into_the_run(self):
        events = [
            ev("run", "2026-12-24", "2026-12-31", at=T0, id_=2),
            ev("due_changed", "2026-12-24", "2026-12-31", at=T0, id_=1),
        ]
        self.assertEqual(texts(events), ["Hecha la de 24-12-2026; la siguiente vence el 31-12-2026"])

    def test_final_run_hides_its_completed_event(self):
        events = [ev("run", "2026-12-24", None, id_=2), ev("completed", new="2026-12-24 10:00:00", id_=1)]
        self.assertEqual(texts(events), ["Hecha la de 24-12-2026; era la última repetición"])

    def test_unrelated_due_change_is_kept(self):
        events = [
            ev("run", "2026-12-24", "2026-12-31", at=T0, id_=2),
            ev("due_changed", "2026-12-31", "2027-01-07", at=datetime(2026, 12, 26, 9), id_=3),
        ]
        self.assertEqual(len(texts(events)), 2)

    def test_rows_keep_time_and_kind(self):
        rows = th.describe_events([ev("completed", new="x")], {}, {})
        self.assertEqual(rows[0]["at"], T0)
        self.assertEqual(rows[0]["kind"], "completed")

    def test_unknown_type_is_shown_raw(self):
        self.assertEqual(texts([ev("tagged", "a", "b")]), ["tagged: a → b"])


class LoadTaskHistoryTests(unittest.TestCase):
    def test_resolves_names_of_referenced_projects_and_folders(self):
        events = [ev("moved", "p:5", "f:3")]
        calls = []

        def fake_q(sql, params=()):
            calls.append((sql, params))
            if "FROM task_events" in sql:
                return events
            if "FROM projects" in sql:
                return [{"id": 5, "name": "Casa"}]
            if "FROM folders" in sql:
                return [{"id": 3, "name": "Algún día"}]
            return []

        with patch.object(th, "q", side_effect=fake_q):
            rows = th.load_task_history(42)
        self.assertEqual(rows[0]["text"], "Movida de proyecto «Casa» a carpeta «Algún día»")
        self.assertEqual(calls[0][1][0], 42)
        self.assertIn((5,), [c[1] for c in calls])
        self.assertIn((3,), [c[1] for c in calls])

    def test_without_events_runs_a_single_query(self):
        with patch.object(th, "q", return_value=[]) as q:
            self.assertEqual(th.load_task_history(42), [])
        self.assertEqual(q.call_count, 1)


class TaskEditRendersHistoryTests(unittest.TestCase):
    def test_task_edit_passes_history_to_template(self):
        task = {"id": 42, "title": "T", "notes": None, "location": None, "due_date": None, "due_time": None,
                "start_date": None, "project_id": None, "folder_id": None, "recurrence_rule": None,
                "max_occurrences": None, "priority": None, "completed_at": None, "archived": 0, "deleted_at": None}
        history = [{"at": T0, "kind": "created", "text": "Creada en Inbox"}]
        with application.app.test_request_context("/tasks/42/edit"), \
             patch.object(task_views, "q1", side_effect=lambda sql, p=(): task if "FROM tasks" in sql else {"total": 0, "done": 0}), \
             patch.object(task_views, "q", return_value=[]), \
             patch.object(task_views, "load_task_history", return_value=history) as load, \
             patch.object(task_views, "render_template", side_effect=lambda tpl, **ctx: ctx):
            ctx = task_views.task_edit(42)
        load.assert_called_once_with(42)
        self.assertEqual(ctx["history"], history)


if __name__ == "__main__":
    unittest.main()
