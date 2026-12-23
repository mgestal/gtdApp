"""Festivos (Nager.Date + fechas manuales) en las recurrencias laborables, la marca y Admin."""
import json
import re
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import MagicMock, patch

import app as application
import send_reminders
from tests.support import patch_all
from gtd import context as context_module
from gtd import holidays
from gtd.config import BASE_DIR
from gtd.quick_entry import first_occurrence_date, parse_quick_entry
from gtd.recurrence import next_due_date, parse_rrule, recurrence_due_options
from gtd.views import admin as admin_views

NAGER_2026 = [
    {"date": "2026-01-01", "localName": "Año Nuevo", "counties": None},
    {"date": "2026-03-19", "localName": "San José", "counties": ["ES-GA", "ES-MC"]},
    {"date": "2026-05-02", "localName": "Fiesta de la Comunidad de Madrid", "counties": ["ES-MD"]},
    {"date": "2026-12-25", "localName": "Navidad", "counties": None},
]
CFG = {"app": {"holidays": {"country": "ES", "subdivision": "ES-GA",
                            "extra": [{"date": "2026-08-16", "name": "San Roque"}]}}}
WORKDAY = parse_rrule("FREQ=WORKDAY;INTERVAL=1")
REAL_FETCH_YEAR = holidays.fetch_year  # antes de que setUp la sustituya


class HolidayCacheCase(unittest.TestCase):
    """Caché en un archivo temporal y configuración fija; ninguna llamada de red real."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "holidays.json"
        self.path.write_text(json.dumps({"ES": {"2026": [
            {"date": h["date"], "name": h["localName"], "counties": h["counties"]} for h in NAGER_2026]}}),
            encoding="utf-8")
        for patcher in (patch.object(holidays, "HOLIDAYS_PATH", self.path),
                        patch_all("load_config", return_value=CFG),
                        patch.object(holidays, "fetch_year", side_effect=AssertionError("sin red"))):
            patcher.start()
            self.addCleanup(patcher.stop)


class IsHolidayTests(HolidayCacheCase):
    def test_national_regional_and_manual_dates(self):
        self.assertEqual(holidays.holiday_name(date(2026, 1, 1)), "Año Nuevo")
        self.assertEqual(holidays.holiday_name(date(2026, 3, 19)), "San José")
        self.assertEqual(holidays.holiday_name(date(2026, 8, 16)), "San Roque")
        self.assertTrue(holidays.is_holiday(date(2026, 12, 25)))

    def test_other_regions_and_normal_days_are_not_holidays(self):
        self.assertFalse(holidays.is_holiday(date(2026, 5, 2)))
        self.assertFalse(holidays.is_holiday(date(2026, 12, 24)))

    def test_missing_year_only_uses_manual_dates_and_never_fetches(self):
        self.assertFalse(holidays.is_holiday(date(2027, 1, 1)))

    def test_without_country_only_manual_dates(self):
        cfg = {"app": {"holidays": {"country": "", "extra": [{"date": "2026-08-16", "name": "San Roque"}]}}}
        with patch_all("load_config", return_value=cfg):
            self.assertFalse(holidays.is_holiday(date(2026, 1, 1)))
            self.assertTrue(holidays.is_holiday(date(2026, 8, 16)))

    def test_defaults_are_spain_and_galicia(self):
        self.assertEqual(holidays.holiday_settings({})["country"], "ES")
        self.assertEqual(holidays.holiday_settings({})["subdivision"], "ES-GA")


class RefreshTests(HolidayCacheCase):
    def test_refresh_downloads_and_writes_cache(self):
        with patch.object(holidays, "fetch_year", return_value=[
                {"date": "2027-01-01", "name": "Año Nuevo", "counties": None}]) as fetch:
            errors = holidays.refresh_holidays([2027])
        self.assertEqual(errors, [])
        fetch.assert_called_once_with(2027, "ES")
        cache = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertIn("2026", cache["ES"])
        self.assertEqual(cache["ES"]["2027"][0]["date"], "2027-01-01")

    def test_refresh_error_keeps_old_cache(self):
        with patch.object(holidays, "fetch_year", side_effect=OSError("sin conexión")):
            errors = holidays.refresh_holidays([2026])
        self.assertEqual(len(errors), 1)
        self.assertTrue(holidays.is_holiday(date(2026, 12, 25)))

    def test_ensure_cached_only_fetches_missing_years(self):
        with patch.object(holidays, "fetch_year", return_value=[]) as fetch:
            holidays.ensure_cached([2026, 2027])
        fetch.assert_called_once_with(2027, "ES")

    def test_fetch_year_parses_nager(self):
        response = MagicMock(status_code=200)
        response.json.return_value = NAGER_2026
        with patch.object(holidays.requests, "get", return_value=response) as get:
            rows = REAL_FETCH_YEAR(2026, "ES")
        self.assertIn("/PublicHolidays/2026/ES", get.call_args.args[0])
        self.assertEqual(rows[1], {"date": "2026-03-19", "name": "San José", "counties": ["ES-GA", "ES-MC"]})


class WorkdayRecurrenceTests(HolidayCacheCase):
    def test_next_workday_skips_holidays_when_given(self):
        # Jueves 24-12 → viernes 25 es Navidad → lunes 28.
        self.assertEqual(next_due_date(date(2026, 12, 24), WORKDAY, holidays.is_holiday), date(2026, 12, 28))

    def test_without_holidays_behaviour_is_unchanged(self):
        self.assertEqual(next_due_date(date(2026, 12, 24), WORKDAY), date(2026, 12, 25))

    def test_completing_a_workday_task_skips_holidays(self):
        options = recurrence_due_options(date(2026, 12, 24), WORKDAY, date(2026, 12, 24))
        self.assertEqual(options["default_due"], date(2026, 12, 28))

    def test_first_occurrence_of_workday_rule(self):
        rule = "FREQ=WORKDAY;INTERVAL=1"
        self.assertEqual(first_occurrence_date(rule, date(2026, 12, 23), holidays.is_holiday), date(2026, 12, 23))
        self.assertEqual(first_occurrence_date(rule, date(2026, 12, 25), holidays.is_holiday), date(2026, 12, 28))
        self.assertEqual(first_occurrence_date(rule, date(2026, 12, 26), holidays.is_holiday), date(2026, 12, 28))

    def test_quick_entry_workday_without_date_gets_first_workday(self):
        with patch_all("_today_madrid", return_value=date(2026, 12, 25)):
            entry = parse_quick_entry("Fichar cada laboral")
        self.assertEqual((entry.title, entry.due_date), ("Fichar", date(2026, 12, 28)))


class HolidayBadgeTests(HolidayCacheCase):
    def badge(self, task_id):
        def q(sql, params=()):
            if "holiday" in sql:
                return [{"id": 7, "due": date(2026, 12, 25)}]
            return []
        with application.app.test_request_context("/"), \
             patch_all("_today_madrid", return_value=date(2026, 12, 20)), \
             patch_all("q", side_effect=q) as q_mock, \
             patch_all("load_folder_tree", return_value=[]):
            ctx = context_module.inject_common()
            html = str(ctx["holiday_badge"](task_id))
        sql = [c for c in q_mock.call_args_list if "holiday" in c.args[0]]
        return html, sql

    def test_task_due_on_holiday_has_badge(self):
        html, sql = self.badge(7)
        self.assertIn("task-holiday-badge", html)
        self.assertIn("Navidad", html)
        self.assertEqual(len(sql), 1)
        self.assertIn(date(2026, 12, 25), sql[0].args[1])
        self.assertNotIn(date(2026, 1, 1), sql[0].args[1])  # solo festivos desde hoy

    def test_other_task_has_no_badge(self):
        html, _ = self.badge(8)
        self.assertEqual(html, "")

    def test_every_start_badge_has_holiday_badge(self):
        for path in sorted((BASE_DIR / "templates").rglob("*.html")):
            source = path.read_text(encoding="utf-8")
            with self.subTest(template=path.name):
                self.assertEqual(sorted(re.findall(r"start_badge\((\w+)\.id\)", source)),
                                 sorted(re.findall(r"holiday_badge\((\w+)\.id\)", source)))

    def test_css_has_holiday_badge(self):
        self.assertIn(".task-holiday-badge", (BASE_DIR / "static" / "style.css").read_text(encoding="utf-8"))


class AdminHolidaysTests(HolidayCacheCase):
    def post(self, form, admin=True):
        saved = {}
        with application.app.test_request_context("/admin/holidays", method="POST", data=form), \
             patch_all("admin_required", return_value=admin), \
             patch_all("save_config", side_effect=lambda cfg: saved.update(cfg)), \
             patch.object(holidays, "refresh_holidays", return_value=[]) as refresh:
            response = admin_views.admin_holidays()
        return response, saved, refresh

    def test_panel_registered(self):
        self.assertIn("holidays", admin_views.ADMIN_PANEL_KEYS)
        template = (BASE_DIR / "templates" / "admin.html").read_text(encoding="utf-8")
        self.assertIn('data-admin-panel="holidays"', template)
        self.assertIn("url_for('admin_holidays')", template)

    def test_requires_admin(self):
        response, saved, refresh = self.post({"action": "save"}, admin=False)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(saved, {})
        refresh.assert_not_called()

    def test_save_settings_and_refresh(self):
        response, saved, refresh = self.post({
            "action": "save", "country": "es", "subdivision": "es-ga",
            "extra": "16-08-2026 San Roque\n2026-09-08 Virxe do Rosario\n\n"})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(saved["app"]["holidays"], {
            "country": "ES", "subdivision": "ES-GA",
            "extra": [{"date": "2026-08-16", "name": "San Roque"},
                      {"date": "2026-09-08", "name": "Virxe do Rosario"}]})
        refresh.assert_called_once()

    def test_invalid_manual_date_saves_nothing(self):
        _, saved, refresh = self.post({"action": "save", "country": "ES", "subdivision": "",
                                       "extra": "31-02-2026 Imposible"})
        self.assertEqual(saved, {})
        refresh.assert_not_called()

    def test_refresh_action(self):
        _, saved, refresh = self.post({"action": "refresh"})
        self.assertEqual(saved, {})
        refresh.assert_called_once()


class CronTests(unittest.TestCase):
    def test_send_reminders_keeps_current_and_next_year_cached(self):
        with patch.object(send_reminders, "ensure_schema_updates"), \
             patch.object(send_reminders, "load_config", return_value={}), \
             patch.object(send_reminders, "_today_madrid", return_value=date(2026, 12, 23)), \
             patch.object(send_reminders, "run_worker", return_value={"failed": 0}), \
             patch.object(send_reminders, "run_role_alerts", return_value={"failed": 0}), \
             patch.object(send_reminders, "db"), \
             patch.object(holidays, "ensure_cached", return_value=[]) as ensure:
            send_reminders.main()
        ensure.assert_called_once_with([2026, 2027])


if __name__ == "__main__":
    unittest.main()
