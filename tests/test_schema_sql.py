"""I0002: sql/esquema.sql crea el esquema completo y marca todas las migraciones como aplicadas."""
import re
import unittest

import app  # noqa: F401
from gtd import schema
from gtd.config import BASE_DIR

SCHEMA_SQL = BASE_DIR / "sql" / "esquema.sql"
# Código que crea tablas o columnas en tiempo de ejecución.
DDL_SOURCES = ["reminders.py", "browser_push.py", "auth.py", "gtd/gmail.py",
               "gtd/calendar_sync.py", "gtd/schema.py"]
TABLE_RE = re.compile(r"CREATE TABLE IF NOT EXISTS `?(\w+)`?", re.I)
COLUMN_RE = re.compile(r"ADD COLUMN IF NOT EXISTS `?(\w+)`?", re.I)
DROP_RE = re.compile(r"DROP COLUMN IF EXISTS `?(\w+)`?", re.I)
TRIGGER_RE = re.compile(r"CREATE TRIGGER `?(\w+)`?", re.I)


def ddl_text():
    paths = [BASE_DIR / p for p in DDL_SOURCES] + sorted((BASE_DIR / "migrations").glob("[0-9]*.py"))
    return "\n".join(p.read_text(encoding="utf-8") for p in paths)


class SchemaSqlTests(unittest.TestCase):
    def setUp(self):
        self.sql = SCHEMA_SQL.read_text(encoding="utf-8")
        self.tables = set(re.findall(r"CREATE TABLE (?:IF NOT EXISTS )?`?(\w+)`?", self.sql))

    def test_creates_every_table_created_at_runtime(self):
        for table in sorted(set(TABLE_RE.findall(ddl_text()))):
            with self.subTest(table=table):
                self.assertIn(table, self.tables)

    def test_has_every_column_added_by_migrations(self):
        for column in sorted(set(COLUMN_RE.findall(ddl_text())) - set(DROP_RE.findall(ddl_text()))):
            with self.subTest(column=column):
                self.assertRegex(self.sql, rf"(?m)^\s*`{column}`\s")

    def test_has_no_dropped_columns(self):
        for column in sorted(set(DROP_RE.findall(ddl_text()))):
            with self.subTest(column=column):
                self.assertNotRegex(self.sql, rf"(?m)^\s*`{column}`\s")

    def test_creates_every_trigger_created_by_migrations(self):
        """Si esquema.sql marca una migración como aplicada, debe crear también sus triggers."""
        for trigger in sorted(set(TRIGGER_RE.findall(ddl_text()))):
            with self.subTest(trigger=trigger):
                self.assertRegex(self.sql, rf"CREATE TRIGGER `?{trigger}`?\s")

    def test_marks_every_migration_as_applied(self):
        for migration in schema.discover_migrations():
            with self.subTest(migration=migration.label):
                self.assertIn(f"('{migration.version}','{migration.name}')", self.sql)


if __name__ == "__main__":
    unittest.main()
