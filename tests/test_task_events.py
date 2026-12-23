"""Registro de eventos de tareas (task_events) con triggers de BD: tabla, triggers y esquema."""
import re
import unittest
from unittest.mock import MagicMock

import app  # noqa: F401
from gtd import schema
from gtd.config import BASE_DIR

TRIGGERS = ("trg_task_events_tasks_ai", "trg_task_events_tasks_au", "trg_task_events_runs_ai")


def migration_sql():
    found = [m for m in schema.discover_migrations() if m.name == "registro_eventos_tareas"]
    assert len(found) == 1, "falta la migración registro_eventos_tareas"
    ctx = MagicMock()
    found[0].load().upgrade(ctx)
    return [" ".join(call.args[0].split()) for call in ctx.exec_sql.call_args_list]


def trigger_body(statements, name):
    return next(s for s in statements if s.startswith(f"CREATE TRIGGER {name} "))


class TaskEventsMigrationTests(unittest.TestCase):
    def setUp(self):
        self.sql = migration_sql()

    def test_creates_table_with_cascade_and_indexes(self):
        table = next(s for s in self.sql if "CREATE TABLE IF NOT EXISTS task_events" in s)
        self.assertIn("FOREIGN KEY (task_id) REFERENCES tasks(id) ON DELETE CASCADE", table)
        self.assertIn("KEY idx_task_events_task (task_id, created_at)", table)
        self.assertIn("KEY idx_task_events_type (event_type, created_at)", table)

    def test_triggers_are_recreated_idempotently(self):
        for name in TRIGGERS:
            with self.subTest(trigger=name):
                drop = self.sql.index(f"DROP TRIGGER IF EXISTS {name}")
                create = self.sql.index(trigger_body(self.sql, name))
                self.assertLess(drop, create)

    def test_insert_logs_created_with_location(self):
        body = trigger_body(self.sql, "trg_task_events_tasks_ai")
        self.assertIn("AFTER INSERT ON tasks", body)
        self.assertIn("'created'", body)
        self.assertIn("'inbox'", body)

    def test_update_logs_core_events_with_null_safe_comparisons(self):
        body = trigger_body(self.sql, "trg_task_events_tasks_au")
        self.assertIn("AFTER UPDATE ON tasks", body)
        for event in ("'moved'", "'due_changed'", "'completed'", "'reopened'"):
            with self.subTest(event=event):
                self.assertIn(event, body)
        self.assertIn("NOT (OLD.due_date <=> NEW.due_date)", body)
        self.assertIn("OLD.completed_at IS NULL AND NEW.completed_at IS NOT NULL", body)
        self.assertIn("OLD.completed_at IS NOT NULL AND NEW.completed_at IS NULL", body)
        self.assertNotRegex(body, r"OLD\.\w+ (!=|<>) NEW\.")  # sin comparaciones que fallan con NULL

    def test_recurring_run_logs_run(self):
        body = trigger_body(self.sql, "trg_task_events_runs_ai")
        self.assertIn("AFTER INSERT ON recurring_task_runs", body)
        self.assertIn("'run'", body)
        self.assertIn("NEW.previous_due_date", body)
        self.assertIn("NEW.next_due_date", body)

    def test_triggers_only_use_existing_columns(self):
        """Un nombre de columna erróneo no falla al crear el trigger, sino en cada UPDATE de tareas."""
        dump = (BASE_DIR / "sql" / "esquema.sql").read_text(encoding="utf-8")

        def columns(table):
            block = re.search(rf"CREATE TABLE IF NOT EXISTS `{table}` \((.*?)\n\)", dump, re.S).group(1)
            return set(re.findall(r"^\s*`(\w+)`", block, re.M))

        known = {"tasks": columns("tasks"), "recurring_task_runs": columns("recurring_task_runs")}
        for name, table in (("trg_task_events_tasks_ai", "tasks"), ("trg_task_events_tasks_au", "tasks"),
                            ("trg_task_events_runs_ai", "recurring_task_runs")):
            used = set(re.findall(r"\b(?:OLD|NEW)\.(\w+)", trigger_body(self.sql, name)))
            with self.subTest(trigger=name):
                self.assertTrue(used)
                self.assertLessEqual(used, known[table])


if __name__ == "__main__":
    unittest.main()
