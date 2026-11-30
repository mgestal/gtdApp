"""Procesar Inbox: destino en dos desplegables (tipo carpeta/proyecto y elemento)."""
import re
import unittest
from datetime import datetime

import app as application
from gtd.views import inbox as inbox_views
from tests.support import patch_all

TASK = {"id": 10, "title": "Organizar viaje", "notes": None, "location": None, "priority": None,
        "due_time": None, "recurrence_rule": None, "created_at": datetime(2026, 11, 1), "due_date": None}
FOLDERS = [{"id": 3, "name": "Casa"}, {"id": 4, "name": "Trabajo"}]
PROJECTS = [{"id": 8, "name": "Mudanza"}]


def fake_q(sql, params=()):
    if sql.startswith("SELECT id, name FROM folders"):
        return FOLDERS
    if sql.startswith("SELECT id, name FROM projects"):
        return PROJECTS
    return []


class InboxProcessDestinationTests(unittest.TestCase):
    def _render(self):
        with application.app.test_request_context("/inbox/process"), \
             patch_all("q", side_effect=fake_q), \
             patch_all("q1", side_effect=lambda sql, params=(): {"c": 1} if "COUNT(*)" in sql else dict(TASK)), \
             patch_all("load_tags_map", return_value={}), \
             patch_all("load_subtask_counts", return_value={}), \
             patch_all("role_folder_exists", return_value=True):
            return inbox_views.inbox_process()

    def test_destination_type_and_item_selects(self):
        html = self._render()
        type_select = re.search(r'<select[^>]*id="ipDestType".*?</select>', html, re.S)
        self.assertIsNotNone(type_select)
        # Sin opción «Sin destino»: carpeta (por defecto) y proyecto, en ese orden
        self.assertEqual(re.findall(r'<option value="([^"]*)"', type_select.group(0)), ["folder", "project"])

        item_select = re.search(r'<select[^>]*id="ipDestItem".*?</select>', html, re.S)
        self.assertIsNotNone(item_select)
        self.assertNotIn("ipDestList", html)  # ya no hay datalist mixto

        # Las opciones de cada tipo están disponibles para que el JS rellene el segundo desplegable
        for f in FOLDERS:
            self.assertRegex(html, rf'data-type="folder"[^>]*value="folder:{f["id"]}"[^>]*>📂 {f["name"]}<')
        for p in PROJECTS:
            self.assertRegex(html, rf'data-type="project"[^>]*value="project:{p["id"]}"[^>]*>💼 {p["name"]}<')
        # El valor enviado sigue siendo el campo destination (tipo:id)
        self.assertIn('name="destination"', html)

    def test_create_destination_dialog(self):
        html = self._render()
        self.assertRegex(html, r'<button[^>]*id="ipDestNew"')
        dialog = re.search(r'<dialog[^>]*id="ipNewDestDialog".*?</dialog>', html, re.S)
        self.assertIsNotNone(dialog)
        self.assertIn('data-url="/api/inbox/destinations"', dialog.group(0))
        for field in ("ipNewDestType", "ipNewDestName", "ipNewDestParent"):
            self.assertIn(f'id="{field}"', dialog.group(0))
        for f in FOLDERS:  # la carpeta padre / carpeta del proyecto se elige entre las existentes
            self.assertRegex(dialog.group(0), rf'<option value="{f["id"]}">📂 {f["name"]}</option>')


if __name__ == "__main__":
    unittest.main()
