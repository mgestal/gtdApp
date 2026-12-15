"""Recurrencias ampliadas: «cada N …», días de la semana y «cada primer lunes de mes»."""
import unittest
from datetime import date
from unittest.mock import MagicMock

import app as application
from gtd.quick_entry import extract_recurrence_from_quick, parse_quick_entry
from gtd.recurrence import next_due_date, parse_rrule
from gtd.views import tasks as tasks_views
from tests.support import patch_all

TODAY = date(2026, 12, 15)  # martes


class QuickEntryRecurrenceTests(unittest.TestCase):
    def setUp(self):
        self.today = patch_all("_today_madrid", return_value=TODAY)
        self.today.start()
        self.addCleanup(self.today.stop)

    def parse(self, text):
        return parse_quick_entry(text)

    def test_existing_patterns_unchanged(self):
        self.assertEqual(self.parse("Regar cada semana").recurrence, "FREQ=WEEKLY;INTERVAL=1")
        self.assertEqual(self.parse("Pagar cada mes").recurrence, "FREQ=MONTHLY;INTERVAL=1")
        self.assertEqual(self.parse("Fichar cada laboral").recurrence, "FREQ=WORKDAY;INTERVAL=1")

    def test_every_n_units(self):
        cases = {
            "Regar cada 3 días": "FREQ=DAILY;INTERVAL=3",
            "Regar cada 3 dias": "FREQ=DAILY;INTERVAL=3",
            "Regar cada 2 semanas": "FREQ=WEEKLY;INTERVAL=2",
            "Regar cada 2 meses": "FREQ=MONTHLY;INTERVAL=2",
            "Regar cada 2 años": "FREQ=YEARLY;INTERVAL=2",
            "Regar cada 1 semana": "FREQ=WEEKLY;INTERVAL=1",
        }
        for text, rule in cases.items():
            with self.subTest(text=text):
                entry = self.parse(text)
                self.assertEqual(entry.recurrence, rule)
                self.assertEqual(entry.title, "Regar")
                self.assertIsNone(entry.due_date)

    def test_weekdays(self):
        entry = self.parse("Gimnasio cada lunes y jueves")
        self.assertEqual(entry.recurrence, "FREQ=WEEKLY;INTERVAL=1;BYDAY=MO,TH")
        self.assertEqual(entry.title, "Gimnasio")
        # Sin fecha: la primera ocurrencia desde hoy (incluido).
        self.assertEqual(entry.due_date, date(2026, 12, 17))

    def test_weekday_list_with_commas_and_accents(self):
        entry = self.parse("Correr cada lunes, miércoles y viernes")
        self.assertEqual(entry.recurrence, "FREQ=WEEKLY;INTERVAL=1;BYDAY=MO,WE,FR")
        self.assertEqual(entry.title, "Correr")
        self.assertEqual(entry.due_date, date(2026, 12, 16))

    def test_single_weekday_today_is_first_occurrence(self):
        entry = self.parse("Revisar cada martes")
        self.assertEqual(entry.recurrence, "FREQ=WEEKLY;INTERVAL=1;BYDAY=TU")
        self.assertEqual(entry.due_date, TODAY)

    def test_every_n_weeks_on_weekday(self):
        entry = self.parse("Limpiar cada 2 semanas el lunes")
        self.assertEqual(entry.recurrence, "FREQ=WEEKLY;INTERVAL=2;BYDAY=MO")
        self.assertEqual(entry.title, "Limpiar")
        self.assertEqual(entry.due_date, date(2026, 12, 21))

    def test_nth_weekday_of_month(self):
        entry = self.parse("Informe cada primer lunes de mes")
        self.assertEqual(entry.recurrence, "FREQ=MONTHLY;INTERVAL=1;BYDAY=1MO")
        self.assertEqual(entry.title, "Informe")
        # El primer lunes de diciembre (7) ya pasó → el de enero.
        self.assertEqual(entry.due_date, date(2027, 1, 4))

    def test_ordinals(self):
        cases = {
            "X cada segundo martes del mes": "BYDAY=2TU",
            "X cada tercer miércoles de mes": "BYDAY=3WE",
            "X cada cuarto jueves de mes": "BYDAY=4TH",
            "X cada último viernes del mes": "BYDAY=-1FR",
            "X cada ultimo viernes de mes": "BYDAY=-1FR",
        }
        for text, byday in cases.items():
            with self.subTest(text=text):
                entry = self.parse(text)
                self.assertEqual(entry.recurrence, "FREQ=MONTHLY;INTERVAL=1;" + byday)
                self.assertEqual(entry.title, "X")

    def test_last_friday_this_month(self):
        self.assertEqual(self.parse("X cada último viernes de mes").due_date, date(2026, 12, 25))

    def test_explicit_date_wins(self):
        entry = self.parse("Gimnasio cada lunes *21-12")
        self.assertEqual(entry.due_date, date(2026, 12, 21))
        self.assertEqual(entry.recurrence, "FREQ=WEEKLY;INTERVAL=1;BYDAY=MO")

    def test_weekday_without_cada_is_still_a_date(self):
        entry = self.parse("Llamar lunes")
        self.assertIsNone(entry.recurrence)
        self.assertEqual(entry.due_date, date(2026, 12, 21))

    def test_quoted_text_is_literal(self):
        entry = self.parse('Leer "cada lunes y jueves"')
        self.assertIsNone(entry.recurrence)
        self.assertEqual(entry.title, "Leer cada lunes y jueves")

    def test_form_rule_wins_but_text_is_removed(self):
        rule, cleaned = extract_recurrence_from_quick("Regar cada 2 semanas", "FREQ=DAILY;INTERVAL=1")
        self.assertEqual(rule, "FREQ=DAILY;INTERVAL=1")
        self.assertEqual(cleaned, "Regar")


class NextDueDateTests(unittest.TestCase):
    def nxt(self, rule, current):
        return next_due_date(current, parse_rrule(rule))

    def test_weekly_byday_interval_one(self):
        self.assertEqual(self.nxt("FREQ=WEEKLY;INTERVAL=1;BYDAY=MO,TH", date(2026, 12, 17)), date(2026, 12, 21))

    def test_weekly_byday_interval_two(self):
        rule = "FREQ=WEEKLY;INTERVAL=2;BYDAY=MO,TH"
        self.assertEqual(self.nxt(rule, date(2026, 12, 14)), date(2026, 12, 17))
        self.assertEqual(self.nxt(rule, date(2026, 12, 17)), date(2026, 12, 28))
        self.assertEqual(self.nxt("FREQ=WEEKLY;INTERVAL=2;BYDAY=MO", date(2026, 12, 14)), date(2026, 12, 28))

    def test_monthly_nth_weekday(self):
        self.assertEqual(self.nxt("FREQ=MONTHLY;INTERVAL=1;BYDAY=1MO", date(2027, 1, 4)), date(2027, 2, 1))
        self.assertEqual(self.nxt("FREQ=MONTHLY;INTERVAL=2;BYDAY=1MO", date(2027, 1, 4)), date(2027, 3, 1))
        self.assertEqual(self.nxt("FREQ=MONTHLY;INTERVAL=1;BYDAY=2TU", date(2026, 12, 8)), date(2027, 1, 12))

    def test_monthly_last_weekday(self):
        self.assertEqual(self.nxt("FREQ=MONTHLY;INTERVAL=1;BYDAY=-1FR", date(2026, 12, 25)), date(2027, 1, 29))

    def test_monthly_nth_weekday_later_this_month(self):
        # Fecha anterior a la ocurrencia del mes: la ocurrencia de ese mismo mes.
        self.assertEqual(self.nxt("FREQ=MONTHLY;INTERVAL=1;BYDAY=1MO", date(2026, 12, 1)), date(2026, 12, 7))

    def test_monthly_without_byday_unchanged(self):
        self.assertEqual(self.nxt("FREQ=MONTHLY;INTERVAL=1", date(2026, 12, 15)), date(2027, 1, 15))
        self.assertEqual(self.nxt("FREQ=MONTHLY;BYMONTHDAY=1;INTERVAL=1", date(2026, 12, 1)), date(2027, 1, 1))


class TaskEditRecurrenceTests(unittest.TestCase):
    """Editar tarea reconoce los patrones nuevos en el título."""

    def run_edit(self, title):
        task = {"id": 5, "title": "Regar", "notes": None, "location": None, "due_date": None, "due_time": None,
                "start_date": None, "project_id": None, "folder_id": None, "recurrence_rule": None,
                "max_occurrences": None, "priority": None, "completed_at": None, "archived": 0, "deleted_at": None}
        with application.app.test_request_context("/tasks/5/edit", method="POST", data={"title": title, "next": "/"}), \
             patch_all("_today_madrid", return_value=TODAY), \
             patch_all("q1", side_effect=lambda sql, params=(): task if "FROM tasks" in sql else {"total": 0, "done": 0}), \
             patch_all("q", return_value=[]), \
             patch_all("exec_sql") as exec_sql, patch_all("commit"), patch_all("rollback"), \
             patch_all("flash"), patch_all("_mark_task_calendar_dirty", new=MagicMock()):
            tasks_views.task_edit(5)
        return next(c for c in exec_sql.call_args_list if c.args[0].lstrip().startswith("UPDATE tasks SET title"))

    def test_edit_weekday_sets_first_occurrence(self):
        update = self.run_edit("Gimnasio cada lunes y jueves")
        self.assertIn("FREQ=WEEKLY;INTERVAL=1;BYDAY=MO,TH", update.args[1])
        self.assertIn(date(2026, 12, 17), update.args[1])
        self.assertIn("Gimnasio", update.args[1])

    def test_edit_title_with_every_two_weeks(self):
        task = {"id": 5, "title": "Regar", "notes": None, "location": None, "due_date": None, "due_time": None,
                "start_date": None, "project_id": None, "folder_id": None, "recurrence_rule": None,
                "max_occurrences": None, "priority": None, "completed_at": None, "archived": 0, "deleted_at": None}
        form = {"title": "Regar cada 2 semanas", "next": "/"}
        with application.app.test_request_context("/tasks/5/edit", method="POST", data=form), \
             patch_all("_today_madrid", return_value=TODAY), \
             patch_all("q1", side_effect=lambda sql, params=(): task if "FROM tasks" in sql else {"total": 0, "done": 0}), \
             patch_all("q", return_value=[]), \
             patch_all("exec_sql") as exec_sql, patch_all("commit"), patch_all("rollback"), \
             patch_all("flash"), patch_all("_mark_task_calendar_dirty", new=MagicMock()):
            tasks_views.task_edit(5)
        update = next(c for c in exec_sql.call_args_list if c.args[0].lstrip().startswith("UPDATE tasks SET title"))
        self.assertIn("FREQ=WEEKLY;INTERVAL=2", update.args[1])
        self.assertIn("Regar", update.args[1])


if __name__ == "__main__":
    unittest.main()
