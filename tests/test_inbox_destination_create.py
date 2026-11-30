"""Procesar Inbox: crear carpeta o proyecto desde la ventana «＋» (POST /api/inbox/destinations)."""
import unittest

import app as application
from gtd.views import inbox as inbox_views
from tests.support import patch_all


class CreateDestinationTests(unittest.TestCase):
    def _post(self, payload, q1_results=(), exec_result=42, exec_error=None):
        with application.app.test_request_context("/api/inbox/destinations", method="POST", json=payload), \
             patch_all("q1", side_effect=list(q1_results)) as query, \
             patch_all("exec_sql", return_value=exec_result, side_effect=exec_error) as execute, \
             patch_all("commit") as commit, \
             patch_all("rollback") as rollback:
            response = inbox_views.api_inbox_create_destination()
        response, status = response if isinstance(response, tuple) else (response, response.status_code)
        return response.get_json(), status, query, execute, commit, rollback

    def test_creates_folder_with_parent(self):
        data, status, _, execute, commit, _ = self._post(
            {"type": "folder", "name": "  Viajes  ", "parent_id": "3"},
            q1_results=[{"id": 3}, None])  # padre existe, sin duplicado
        self.assertEqual(status, 200)
        self.assertEqual(data, {"ok": True, "type": "folder", "value": "folder:42", "label": "📂 Viajes"})
        execute.assert_called_once_with("INSERT INTO folders(name, parent_id) VALUES(%s,%s)", ("Viajes", 3))
        commit.assert_called_once()

    def test_creates_root_folder(self):
        data, status, _, execute, _, _ = self._post({"type": "folder", "name": "Viajes", "parent_id": ""},
                                                    q1_results=[None])
        self.assertEqual(status, 200)
        self.assertEqual(execute.call_args.args[1], ("Viajes", None))

    def test_creates_project_in_folder(self):
        data, status, _, execute, commit, _ = self._post(
            {"type": "project", "name": "Mudanza", "parent_id": 3},
            q1_results=[{"id": 3}, None])
        self.assertEqual(status, 200)
        self.assertEqual(data, {"ok": True, "type": "project", "value": "project:42", "label": "💼 Mudanza"})
        execute.assert_called_once_with("INSERT INTO projects(name, folder_id) VALUES(%s,%s)", ("Mudanza", 3))
        commit.assert_called_once()

    def test_invalid_input_is_rejected_without_writing(self):
        cases = [
            ({"type": "tag", "name": "X"}, []),
            ({"type": "folder", "name": "   "}, []),
            ({"type": "project", "name": "X", "parent_id": "abc"}, []),
            ({"type": "project", "name": "X", "parent_id": 99}, [None]),  # carpeta inexistente
        ]
        for payload, q1_results in cases:
            with self.subTest(payload=payload):
                data, status, _, execute, commit, _ = self._post(payload, q1_results=q1_results)
                self.assertEqual(status, 400)
                self.assertFalse(data["ok"])
                self.assertTrue(data["error"])
                execute.assert_not_called()
                commit.assert_not_called()

    def test_duplicates_are_rejected(self):
        for payload in ({"type": "folder", "name": "Viajes"}, {"type": "project", "name": "Mudanza"}):
            with self.subTest(payload=payload):
                data, status, _, execute, _, _ = self._post(payload, q1_results=[{"id": 7}])
                self.assertEqual(status, 400)
                self.assertIn("Ya existe", data["error"])
                execute.assert_not_called()

    def test_project_duplicate_check_ignores_archived_and_deleted(self):
        _, _, query, _, _, _ = self._post({"type": "project", "name": "Mudanza"}, q1_results=[None])
        sql = query.call_args.args[0]
        self.assertIn("archived=0", sql)
        self.assertIn("deleted_at IS NULL", sql)

    def test_database_error_rolls_back(self):
        data, status, _, _, commit, rollback = self._post(
            {"type": "folder", "name": "Viajes"}, q1_results=[None], exec_error=RuntimeError("boom"))
        self.assertEqual(status, 500)
        self.assertFalse(data["ok"])
        commit.assert_not_called()
        rollback.assert_called_once()


if __name__ == "__main__":
    unittest.main()
