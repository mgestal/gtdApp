import unittest
from datetime import date
from unittest.mock import patch

import app as application
from tests.support import patch_all
from gtd import quick_entry


class QuickEntryDateTests(unittest.TestCase):
    def test_numeric_dates_accept_slashes_with_or_without_star(self):
        with patch_all("_today_madrid", return_value=date(2026, 1, 1)):
            for entry in ("Tarea *22/10", "Tarea 22/10"):
                with self.subTest(entry=entry):
                    due_date, title = quick_entry.extract_due_date_from_quick(entry)
                    self.assertEqual(due_date, date(2026, 10, 22))
                    self.assertEqual(title, "Tarea")

    def test_numeric_dates_accept_slash_year(self):
        with patch_all("_today_madrid", return_value=date(2026, 1, 1)):
            due_date, title = quick_entry.extract_due_date_from_quick("Tarea *22/10/2027")

        self.assertEqual(due_date, date(2027, 10, 22))
        self.assertEqual(title, "Tarea")

    def test_numeric_date_does_not_mix_separators(self):
        with self.assertRaises(ValueError):
            quick_entry.parse_due_token("22-10/2027")

    def test_day_month_already_past_goes_to_next_year(self):
        with patch_all("_today_madrid", return_value=date(2026, 12, 24)):
            self.assertEqual(quick_entry.parse_due_token("08-01"), date(2027, 1, 8))
            self.assertEqual(quick_entry.parse_due_token("23/12"), date(2027, 12, 23))
            due_date, title = quick_entry.extract_due_date_from_quick("Pagar seguro *08-01")
        self.assertEqual(due_date, date(2027, 1, 8))
        self.assertEqual(title, "Pagar seguro")

    def test_day_month_today_or_later_stays_in_current_year(self):
        with patch_all("_today_madrid", return_value=date(2026, 12, 24)):
            self.assertEqual(quick_entry.parse_due_token("24-12"), date(2026, 12, 24))
            self.assertEqual(quick_entry.parse_due_token("31-12"), date(2026, 12, 31))

    def test_explicit_past_year_is_kept(self):
        with patch_all("_today_madrid", return_value=date(2026, 12, 24)):
            self.assertEqual(quick_entry.parse_due_token("08-01-2026"), date(2026, 1, 8))


if __name__ == "__main__":
    unittest.main()
