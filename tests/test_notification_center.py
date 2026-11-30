import unittest
import os
import uuid
from datetime import date, datetime, time, timedelta
from unittest.mock import patch

import app as application
import pymysql
from flask import session
from reminders import utc_now
from tests.support import patch_all
from gtd import db
from gtd import schema
from gtd.views import admin as admin_views
from gtd.views import notifications as notifications_views


class NotificationCenterTests(unittest.TestCase):
    def test_group_channels_and_devices_by_occurrence(self):
        when = datetime(2026, 11, 11, 12, 0)
        common = {"reminder_id": 7, "task_id": 2, "title": "Tarea",
                  "scheduled_at_utc": when, "updated_at_utc": when, "read_at_utc": None,
                  "due_date": None, "due_time": None, "completed_at": None}
        rows = [{**common, "channel": "Telegram", "device": None},
                {**common, "channel": "Navegador", "device": "Móvil"},
                {**common, "channel": "Navegador", "device": "Portátil"},
                {**common, "scheduled_at_utc": datetime(2026, 11, 10, 12),
                 "read_at_utc": when, "channel": "Telegram", "device": None}]
        cfg = {"app": {"timezone": "Europe/Madrid", "notifications": {"history_days": 1}}}
        with application.app.test_request_context("/api/notifications", environ_overrides={"SCRIPT_NAME": "/gtd"}), \
             patch_all("load_config", return_value=cfg), \
             patch_all("utc_now", return_value=datetime(2026, 11, 12, 12)), \
             patch_all("q", return_value=rows) as query, \
             patch_all("bell_items", return_value=[]):  # sin avisos automáticos por etiqueta
            response = notifications_views.notification_history()
        items = response.get_json()["notifications"]
        self.assertEqual(len(items), 2)
        self.assertEqual(items[0]["channels"], ["Telegram", "Navegador: Móvil", "Navegador: Portátil"])
        self.assertEqual(items[0]["url"], "/gtd/tasks/2/edit")
        self.assertFalse(items[0]["read"])
        self.assertTrue(items[1]["read"])
        self.assertEqual(query.call_args.args[1], (when, when))
        self.assertEqual(response.headers["Cache-Control"], "no-store")

    def test_history_days_validation(self):
        self.assertEqual(notifications_views.notification_history_days({}), 1)
        for value in (0, 366, "1", True):
            with self.subTest(value=value), self.assertRaises(ValueError):
                notifications_views.notification_history_days({"app": {"notifications": {"history_days": value}}})

    def test_mark_read_requires_csrf_valid_data_and_sent_delivery(self):
        payload = {"reminder_id": 2, "scheduled_at": "2026-11-11T12:00:00"}
        with application.app.test_request_context("/api/notifications/read", method="POST", json=payload):
            with self.assertRaises(application.app.aborter.mapping[403]):
                notifications_views.notification_mark_read()
        headers = {"X-GTD-Notification-CSRF": "token"}
        for value in ("bad", "2026-11-11T12:00:00+00:00"):
            with application.app.test_request_context("/api/notifications/read", method="POST",
                    headers=headers, json={**payload, "scheduled_at": value}):
                session["notification_csrf"] = "token"
                response, status = notifications_views.notification_mark_read()
                self.assertEqual(status, 400)
        with application.app.test_request_context("/api/notifications/read", method="POST", headers=headers, json=payload), \
             patch_all("q1", return_value=None):
            session["notification_csrf"] = "token"
            response, status = notifications_views.notification_mark_read()
            self.assertEqual(status, 404)
        with application.app.test_request_context("/api/notifications/read", method="POST", headers=headers, json=payload), \
             patch_all("q1", return_value={"sent": 1}), \
             patch_all("exec_sql") as execute, \
             patch_all("commit") as commit:
            session["notification_csrf"] = "token"
            self.assertTrue(notifications_views.notification_mark_read().get_json()["ok"])
            self.assertEqual(execute.call_args.args[1][:2], (2, datetime(2026, 11, 11, 12)))
            commit.assert_called_once()

    def test_admin_history_setting_rejects_bad_values(self):
        for raw in ("0", "366", "1.5", ""):
            with self.subTest(raw=raw), application.app.test_request_context("/admin", method="POST", data={
                    "action": "save_notification_history", "history_days": raw}), \
                 patch_all("admin_required", return_value=True), \
                 patch_all("save_config") as save:
                admin_views.admin()
                save.assert_not_called()
        cfg = {"app": {"notifications": {}}}
        with application.app.test_request_context("/admin", method="POST", data={
                "action": "save_notification_history", "history_days": "12"}), \
             patch_all("admin_required", return_value=True), \
             patch_all("load_config", return_value=cfg), \
             patch_all("save_config") as save:
            admin_views.admin()
            self.assertEqual(cfg["app"]["notifications"]["history_days"], 12)
            save.assert_called_once_with(cfg)


class NotificationTaskDateAndClearTests(unittest.TestCase):
    """Fecha de la tarea en cada aviso y borrado (ocultación) de las notificaciones leídas."""

    def history(self, rows, alerts=()):
        cfg = {"app": {"timezone": "Europe/Madrid", "notifications": {"history_days": 1}}}
        with application.app.test_request_context("/api/notifications"), \
             patch_all("load_config", return_value=cfg), \
             patch_all("utc_now", return_value=datetime(2026, 11, 12, 12)), \
             patch_all("q", return_value=rows) as query, \
             patch_all("bell_items", return_value=list(alerts)):
            items = notifications_views.notification_history().get_json()["notifications"]
        return items, query.call_args.args[0]

    def test_history_includes_task_date_and_excludes_dismissed(self):
        base = {"task_id": 2, "title": "Tarea", "updated_at_utc": datetime(2026, 11, 12, 9),
                "read_at_utc": None, "channel": "Telegram", "device": None, "completed_at": None}
        rows = [{**base, "reminder_id": 1, "scheduled_at_utc": datetime(2026, 11, 12, 9),
                 "due_date": date(2026, 11, 28), "due_time": timedelta(hours=10)},
                {**base, "reminder_id": 2, "scheduled_at_utc": datetime(2026, 11, 12, 8),
                 "due_date": date(2026, 11, 29), "due_time": None},
                {**base, "reminder_id": 3, "scheduled_at_utc": datetime(2026, 11, 12, 7),
                 "due_date": None, "due_time": None}]
        items, sql = self.history(rows)
        self.assertEqual({i["reminder_id"]: i["task_date"] for i in items},
                         {1: "28-11-2026 10:00", 2: "29-11-2026", 3: None})
        self.assertEqual(sql.count("nr.dismissed_at_utc IS NULL"), 2)

    def test_alert_shows_only_task_title_and_task_date(self):
        alert = {"id": 11, "task_id": 5, "label": "👀 EnSeguimiento", "title": "Llamar al gestor",
                 "read_at_utc": None, "channels": ["App"], "updated_at_utc": datetime(2026, 11, 12, 9),
                 "due_date": date(2026, 11, 12), "due_time": time(10, 30), "completed_at": None}
        items, _ = self.history([], [alert])
        self.assertEqual(items[0]["title"], "Llamar al gestor")
        self.assertEqual(items[0]["task_date"], "12-11-2026 10:30")

    def test_items_expose_task_completion_toggle(self):
        """Cada aviso permite marcar la tarea como realizada desde la campana."""
        row = {"reminder_id": 1, "task_id": 2, "title": "Tarea", "scheduled_at_utc": datetime(2026, 11, 12, 9),
               "updated_at_utc": datetime(2026, 11, 12, 9), "read_at_utc": None, "channel": "Telegram",
               "device": None, "due_date": None, "due_time": None, "completed_at": None}
        alert = {"id": 11, "task_id": 5, "title": "Llamar", "read_at_utc": None, "channels": ["App"],
                 "updated_at_utc": datetime(2026, 11, 12, 8), "due_date": None, "due_time": None,
                 "completed_at": datetime(2026, 11, 12, 10)}
        items, sql = self.history([row], [alert])
        by_task = {i["task_id"]: i for i in items}
        self.assertEqual(by_task[2]["toggle_url"], "/tasks/2/toggle")
        self.assertFalse(by_task[2]["completed"])
        self.assertEqual(by_task[5]["toggle_url"], "/tasks/5/toggle")
        self.assertTrue(by_task[5]["completed"])
        self.assertEqual(sql.count("t.completed_at"), 2)

    def clear(self, headers):
        with application.app.test_request_context("/api/notifications/clear", method="POST", headers=headers), \
             patch_all("utc_now", return_value=datetime(2026, 11, 12, 12)), \
             patch_all("exec_sql") as execute, patch_all("commit") as commit:
            session["notification_csrf"] = "token"
            response = notifications_views.notification_clear()
        return response, execute, commit

    def test_clear_requires_csrf(self):
        with self.assertRaises(application.app.aborter.mapping[403]):
            self.clear({"X-GTD-Notification-CSRF": "bad"})

    def test_clear_hides_only_read_notifications(self):
        response, execute, commit = self.clear({"X-GTD-Notification-CSRF": "token"})
        self.assertEqual(response.get_json(), {"ok": True})
        sqls = [call.args[0] for call in execute.call_args_list]
        self.assertEqual(len(sqls), 2)
        self.assertIn("UPDATE notification_reads SET dismissed_at_utc", sqls[0])
        self.assertIn("UPDATE role_alert_deliveries SET dismissed_at_utc", sqls[1])
        self.assertIn("read_at_utc IS NOT NULL", sqls[1])
        for call in execute.call_args_list:
            self.assertIn("dismissed_at_utc IS NULL", call.args[0])
            self.assertEqual(call.args[1][0], datetime(2026, 11, 12, 12))
        commit.assert_called_once()

    def test_migration_adds_dismissed_columns(self):
        migration = next(m for m in schema.discover_migrations() if m.version == "0005")
        ctx = type("Ctx", (), {"sql": [], "exec_sql": lambda self, sql, *a: self.sql.append(sql)})()
        migration.load().upgrade(ctx)
        joined = " ".join(ctx.sql)
        self.assertIn("notification_reads", joined)
        self.assertIn("role_alert_deliveries", joined)
        self.assertEqual(joined.count("dismissed_at_utc"), 2)


@unittest.skipUnless(os.environ.get("GTD_REMINDER_TEST_SOCKET"), "requires an isolated MariaDB test database")
class NotificationCenterDatabaseTests(unittest.TestCase):
    def setUp(self):
        socket = os.environ["GTD_REMINDER_TEST_SOCKET"]

        def connect():
            return pymysql.connect(unix_socket=socket, user="root", database="reminder_test",
                                   charset="utf8mb4", cursorclass=pymysql.cursors.DictCursor)

        self.connect = connect
        self.patches = [
            patch_all("get_db_conn", side_effect=connect),
            patch_all("load_config", return_value={"app": {"timezone": "Europe/Madrid"}}),
            patch_all("maybe_run_calendar_autosync"),
        ]
        for item in self.patches:
            item.start()
        schema._schema_bootstrapped = False
        with application.app.app_context():
            schema.ensure_schema_updates()
            db.db().close()
        self.conn = connect()
        self.now = utc_now().replace(microsecond=0)
        with self.conn.cursor() as cur:
            cur.execute("INSERT INTO tasks(title) VALUES('Prueba campana')")
            self.task_id = cur.lastrowid
            cur.execute("INSERT INTO tags(name) VALUES(%s)", ("location-test-" + uuid.uuid4().hex,))
            self.tag_id = cur.lastrowid
            cur.execute("INSERT INTO task_tags(task_id,tag_id) VALUES(%s,%s)", (self.task_id, self.tag_id))
            cur.execute("INSERT INTO tag_locations(tag_id,latitude,longitude,radius_m) VALUES(%s,42,-8,200)", (self.tag_id,))
            cur.execute("INSERT INTO task_reminders(task_id,kind,created_at_utc) VALUES(%s,'fixed',%s)",
                        (self.task_id, self.now))
            self.reminder_id = cur.lastrowid
            cur.execute("INSERT INTO reminder_deliveries(reminder_id,scheduled_at_utc,status,updated_at_utc) "
                        "VALUES(%s,%s,'sent',%s)", (self.reminder_id, self.now, self.now))
            cur.execute("INSERT INTO push_subscriptions(endpoint_hash,endpoint,p256dh,auth_key,device_name,"
                        "scope_path,origin,created_at_utc,updated_at_utc) VALUES(%s,'test','test','test',"
                        "'Móvil','/','https://example.test',%s,%s)", (uuid.uuid4().hex, self.now, self.now))
            self.subscription_id = cur.lastrowid
            cur.execute("INSERT INTO push_occurrences(reminder_id,scheduled_at_utc,status) VALUES(%s,%s,'initialized')",
                        (self.reminder_id, self.now))
            occurrence_id = cur.lastrowid
            cur.execute("INSERT INTO push_deliveries(occurrence_id,subscription_id,status,updated_at_utc) "
                        "VALUES(%s,%s,'sent',%s)", (occurrence_id, self.subscription_id, self.now))
        self.conn.commit()

    def tearDown(self):
        with self.conn.cursor() as cur:
            cur.execute("DELETE FROM tasks WHERE id=%s", (self.task_id,))
            cur.execute("DELETE FROM tags WHERE id=%s", (self.tag_id,))
            cur.execute("DELETE FROM push_subscriptions WHERE id=%s", (self.subscription_id,))
        self.conn.commit()
        self.conn.close()
        for item in reversed(self.patches):
            item.stop()

    def test_grouping_and_shared_read_state_with_real_database(self):
        first = application.app.test_client()
        second = application.app.test_client()
        with first.session_transaction() as session:
            session["notification_csrf"] = "test-token"
        with patch_all("push_test_within_hours", return_value=True):
            locations = first.get("/api/location-alerts").get_json()["locations"]
        self.assertIn(self.task_id, next(item for item in locations if item["id"] == self.tag_id)["task_ids"])
        items = first.get("/api/notifications").get_json()["notifications"]
        item = next(item for item in items if item["reminder_id"] == self.reminder_id)
        self.assertCountEqual(item["channels"], ["Telegram", "Navegador: Móvil"])
        self.assertFalse(item["read"])
        response = first.post("/api/notifications/read", headers={"X-GTD-Notification-CSRF": "test-token"},
                              json={"reminder_id": self.reminder_id, "scheduled_at": item["scheduled_at"]})
        self.assertEqual(response.status_code, 200)
        items = second.get("/api/notifications").get_json()["notifications"]
        self.assertTrue(next(item for item in items if item["reminder_id"] == self.reminder_id)["read"])


if __name__ == "__main__":
    unittest.main()
