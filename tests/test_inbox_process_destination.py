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

    def test_destination_type_and_item_inputs(self):
        html = self._render()
        type_select = re.search(r'<select[^>]*id="ipDestType".*?</select>', html, re.S)
        self.assertIsNotNone(type_select)
        # Sin opción «Sin destino»: carpeta (por defecto) y proyecto, en ese orden
        self.assertEqual(re.findall(r'<option value="([^"]*)"', type_select.group(0)), ["folder", "project"])

        # Ahora ipDestItem es un input con autocompletado en lugar de select
        self.assertIn('id="ipDestItem"', html)
        self.assertIn('class="input ip-dest-input"', html)
        
        # Verificar que hay un campo hidden para enviar el valor real
        self.assertIn('id="ipDestValue"', html)
        self.assertIn('name="destination"', html)
        
        # Verificar que el dropdown existe
        self.assertIn('id="ipDestDropdown"', html)
        self.assertIn('class="ip-dest-dropdown"', html)

        # Las carpetas y proyectos deben estar en el HTML como datos para el JavaScript
        # Verificar que están en el script como datos en la variable allData
        for f in FOLDERS:
            self.assertIn(f'folder:{f["id"]}', html)
            self.assertIn(f'📂 {f["name"]}', html)
        for p in PROJECTS:
            self.assertIn(f'project:{p["id"]}', html)
            self.assertIn(f'💼 {p["name"]}', html)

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

