"""Editar tarea: «Convertir en proyecto» (POST /tasks/<id>/convert_to_project), como en Procesar Inbox."""
import unittest
from datetime import date, datetime

from flask import session

import app as application
from gtd.views import tasks as tasks_views
from tests.support import patch_all
from tests.test_inbox_process_project import NEXT_TAG_ID, TASK, FakeExec

EDIT_TASK = {**TASK, "folder_id": 2, "deleted_at": None}


class TaskConvertToProjectTests(unittest.TestCase):
    def _run(self, form, q1_results=None, existing_project=None):
        fake = FakeExec()
        data = {"name": TASK["title"], "next": "/today", **form}
        with application.app.test_request_context("/tasks/10/convert_to_project", method="POST", data=data), \
             patch_all("q1", side_effect=list(q1_results or [dict(EDIT_TASK)])), \
             patch_all("exec_sql", new=fake), \
             patch_all("find_project_by_name_active", return_value=existing_project), \
             patch_all("role_tag_id", return_value=NEXT_TAG_ID), \
             patch_all("next_project_task_sort_order", return_value=1), \
             patch_all("_mark_task_calendar_dirty") as dirty, \
             patch_all("commit") as commit, \
             patch_all("rollback") as rollback:
            response = tasks_views.task_convert_to_project(10)
            flashes = session.get("_flashes", [])
        return response, fake, commit, rollback, dirty, flashes

    def test_steps_create_project_in_folder_and_trash_original(self):
        response, fake, commit, _, dirty, flashes = self._run(
            {"folder_id": "3", "steps": "- Reservar hotel 15-12-2026\n* Comprar billetes"},
            q1_results=[dict(EDIT_TASK), {"id": 3}],
        )
        commit.assert_called_once()
        (_, project_params), = fake.find("INSERT INTO projects")
        self.assertEqual(project_params, ("Organizar viaje", "Ideas sueltas", 3))
        steps = fake.find("INSERT INTO tasks")
        self.assertEqual([p[:3] for _, p in steps],
                         [("Reservar hotel", 501, date(2026, 12, 15)), ("Comprar billetes", 501, None)])
        trash = [c for c in fake.find("UPDATE tasks") if "deleted_at=NOW()" in c[0]]
        self.assertEqual(trash[0][1], (0, 10))
        tag, = fake.find("INSERT IGNORE INTO task_tags")
        self.assertEqual(tag[1], (502, NEXT_TAG_ID))
        self.assertEqual(flashes[-1][0], "ok")
        self.assertIn("2 pasos", flashes[-1][1])
        self.assertEqual(response.location, "/projects/501")  # se abre el proyecto creado

    def test_without_steps_and_folder_moves_task_to_project_without_folder(self):
        _, fake, commit, _, _, _ = self._run({"folder_id": "", "steps": " \n"})
        commit.assert_called_once()
        (_, project_params), = fake.find("INSERT INTO projects")
        self.assertIsNone(project_params[2])
        move, = [c for c in fake.find("UPDATE tasks") if "project_id=%s" in c[0]]
        self.assertEqual(move[1], (501, 1, 10))
        tag, = fake.find("INSERT IGNORE INTO task_tags")
        self.assertEqual(tag[1], (10, NEXT_TAG_ID))

    def test_name_field_names_the_project(self):
        _, fake, _, _, _, _ = self._run({"name": "  Viaje a Roma ", "steps": ""})
        (_, project_params), = fake.find("INSERT INTO projects")
        self.assertEqual(project_params[0], "Viaje a Roma")

    def assert_rejected(self, result, message=None):
        response, fake, commit, _, _, flashes = result
        self.assertEqual(fake.calls, [])
        commit.assert_not_called()
        self.assertEqual(flashes[-1][0], "error")
        if message:
            self.assertIn(message, flashes[-1][1])
        self.assertEqual(response.location, "/tasks/10/edit?next=/today")

    def test_existing_active_project_name_is_rejected(self):
        self.assert_rejected(self._run({"steps": "Paso"}, existing_project=8), "Ya existe")

    def test_invalid_step_date_creates_nothing(self):
        self.assert_rejected(self._run({"steps": "Paso uno\nPaso dos 31-02-2026"}))

    def test_unknown_folder_is_rejected(self):
        self.assert_rejected(self._run({"folder_id": "99", "steps": ""}, q1_results=[dict(EDIT_TASK), None]))

    def test_completed_task_is_rejected(self):
        done = {**EDIT_TASK, "completed_at": datetime(2026, 11, 30, 10)}
        self.assert_rejected(self._run({"steps": ""}, q1_results=[done]), "completada")

    def test_deleted_task_is_not_found(self):
        with self.assertRaises(application.app.aborter.mapping[404]):
            self._run({"steps": ""}, q1_results=[None])

    def test_database_error_rolls_back(self):
        with application.app.test_request_context("/tasks/10/convert_to_project", method="POST",
                                                  data={"name": "Viaje", "steps": "Paso"}), \
             patch_all("q1", side_effect=[dict(EDIT_TASK)]), \
             patch_all("exec_sql", side_effect=Exception("Duplicate entry")), \
             patch_all("find_project_by_name_active", return_value=None), \
             patch_all("commit") as commit, \
             patch_all("rollback") as rollback:
            tasks_views.task_convert_to_project(10)
        rollback.assert_called_once()
        commit.assert_not_called()

    def test_edit_page_offers_conversion_only_for_open_tasks(self):
        with open("templates/task_edit.html", encoding="utf-8") as fh:
            source = fh.read()
        self.assertIn("url_for('task_convert_to_project', task_id=task.id)", source)
        self.assertIn("{% if not task.completed_at and not task.deleted_at %}", source)


if __name__ == "__main__":
    unittest.main()
