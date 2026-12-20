"""I0003: las columnas heredadas tasks.board_col y tasks.board_order se eliminan."""
import re
import unittest
from unittest.mock import MagicMock

import app  # noqa: F401
from gtd import schema
from gtd.config import BASE_DIR

LEGACY = re.compile(r"\bboard_(col|order)\b")


class DropLegacyColumnsTests(unittest.TestCase):
    def migration(self):
        found = [m for m in schema.discover_migrations() if m.name == "eliminar_columnas_tablero_heredadas"]
        self.assertEqual(len(found), 1)
        return found[0]

    def test_migration_drops_both_columns_idempotently(self):
        ctx = MagicMock()
        self.migration().load().upgrade(ctx)
        sql = " ".join(call.args[0] for call in ctx.exec_sql.call_args_list)
        self.assertIn("DROP COLUMN IF EXISTS board_col", sql)
        self.assertIn("DROP COLUMN IF EXISTS board_order", sql)

    def test_code_does_not_use_legacy_columns(self):
        paths = [p for pattern in ("gtd/**/*.py", "*.py", "templates/**/*.html", "static/*.js")
                 for p in BASE_DIR.glob(pattern)]
        for path in paths:
            with self.subTest(path=str(path.relative_to(BASE_DIR))):
                self.assertIsNone(LEGACY.search(path.read_text(encoding="utf-8")))


if __name__ == "__main__":
    unittest.main()
