"""Feed ICS de solo lectura (/api/extension/calendar.ics?token=…)."""
import unittest
from datetime import date, datetime, time, timedelta, timezone
from unittest.mock import patch

import app as application
import auth
from gtd.ics import build_ics
from tests.support import patch_all

NOW = datetime(2026, 12, 15, 10, 0, tzinfo=timezone.utc)


def task(**kw):
    base = {"id": 12, "title": "Llamar", "notes": None, "due_date": date(2026, 12, 20), "due_time": None}
    base.update(kw)
    return base


class BuildIcsTests(unittest.TestCase):
    def lines(self, tasks, **kw):
        return build_ics(tasks, NOW, **kw).split("\r\n")

    def test_calendar_envelope(self):
        text = build_ics([], NOW)
        self.assertTrue(text.startswith("BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:"))
        self.assertTrue(text.endswith("END:VCALENDAR\r\n"))
        self.assertNotIn("\n", text.replace("\r\n", ""))

    def test_all_day_event(self):
        lines = self.lines([task()])
        self.assertIn("BEGIN:VEVENT", lines)
        self.assertIn("UID:task-12@gtdapp", lines)
        self.assertIn("DTSTAMP:20261215T100000Z", lines)
        self.assertIn("DTSTART;VALUE=DATE:20261220", lines)
        self.assertIn("DTEND;VALUE=DATE:20261221", lines)
        self.assertIn("SUMMARY:Llamar", lines)

    def test_timed_event_in_utc_winter(self):
        lines = self.lines([task(due_time=time(9, 15))])
        self.assertIn("DTSTART:20261220T081500Z", lines)
        self.assertIn("DTEND:20261220T084500Z", lines)

    def test_timed_event_summer_and_timedelta(self):
        # pymysql devuelve TIME como timedelta
        lines = self.lines([task(due_date=date(2026, 7, 1), due_time=timedelta(hours=9, minutes=15))])
        self.assertIn("DTSTART:20260701T071500Z", lines)

    def test_escaping(self):
        lines = self.lines([task(title="a, b; c\\d", notes="línea 1\nlínea 2")])
        self.assertIn("SUMMARY:a\\, b\\; c\\\\d", lines)
        self.assertIn("DESCRIPTION:línea 1\\nlínea 2", lines)

    def test_url(self):
        lines = self.lines([task()], task_url=lambda t: f"https://x/tasks/{t['id']}/edit")
        self.assertIn("URL:https://x/tasks/12/edit", lines)

    def test_long_lines_are_folded(self):
        text = build_ics([task(title="ñ" * 100)], NOW)
        for line in text.split("\r\n"):
            self.assertLessEqual(len(line.encode("utf-8")), 75)
        unfolded = text.replace("\r\n ", "")
        self.assertIn("SUMMARY:" + "ñ" * 100, unfolded)


class FeedRouteTests(unittest.TestCase):
    def setUp(self):
        self.client = application.app.test_client()
        # Sin BD real: ni login, ni migraciones, ni autosync de Calendar, ni consultas sueltas.
        for p in (patch.object(auth, "get_auth_cfg", return_value={}), patch_all("ensure_schema_updates"),
                  patch_all("maybe_run_calendar_autosync")):
            p.start()
            self.addCleanup(p.stop)

    def test_requires_token(self):
        with patch_all("q1", return_value=None), patch_all("q", return_value=[]):
            resp = self.client.get("/api/extension/calendar.ics")
        self.assertEqual(resp.status_code, 401)

    def test_invalid_token(self):
        with patch_all("q1", return_value=None), patch_all("q", return_value=[]):
            resp = self.client.get("/api/extension/calendar.ics?token=malo")
        self.assertEqual(resp.status_code, 401)

    def test_valid_token_returns_calendar(self):
        rows = [task(), task(id=13, title="Reunión", due_time=timedelta(hours=9))]
        with patch_all("q1", return_value={"user_id": 1, "active": 1}), \
             patch_all("exec_sql"), patch_all("commit"), \
             patch_all("q", side_effect=lambda sql, params=(): (
                 [{"id": 3, "name": "Web", "deadline": date(2027, 1, 10)}] if "FROM projects" in sql else rows)) as q:
            resp = self.client.get("/api/extension/calendar.ics?token=bueno")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.mimetype, "text/calendar")
        body = resp.get_data(as_text=True)
        self.assertIn("SUMMARY:Llamar", body)
        self.assertIn("SUMMARY:Reunión", body)
        self.assertIn("/tasks/12/edit", body.replace("\r\n ", ""))
        sql = next(c.args[0] for c in q.call_args_list if "FROM tasks" in c.args[0])
        for fragment in ("completed_at IS NULL", "deleted_at IS NULL", "archived=0", "recurring_task_runs"):
            self.assertIn(fragment, sql)
        # Fecha límite de proyectos activos como evento de día completo
        projects_sql = next(c.args[0] for c in q.call_args_list if "FROM projects" in c.args[0])
        for fragment in ("deadline IS NOT NULL", "archived=0", "deleted_at IS NULL"):
            self.assertIn(fragment, projects_sql)
        self.assertIn("SUMMARY:Fecha límite: Web", body)
        self.assertIn("/projects/3", body.replace("\r\n ", ""))


if __name__ == "__main__":
    unittest.main()
