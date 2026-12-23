"""Tests del dashboard de estadísticas (gtd/views/dashboard.py)."""
import unittest
from collections import Counter
from datetime import date, datetime, timedelta
from unittest.mock import patch

import app as application
from gtd.views import dashboard as d

TODAY = date(2026, 11, 25)  # miércoles; lunes = 23/11


def ev(task_id, done, recurring=False, due=None, created=None, project_id=None, project_name=None):
    return {
        "id": task_id, "done_at": done, "is_recurring": int(recurring), "due_date": due,
        "created_at": created, "project_id": project_id, "project_name": project_name,
    }


class CompletionEventsSqlTests(unittest.TestCase):
    def test_three_sources_with_one_range_each(self):
        sql = d.completion_events_sql()
        self.assertEqual(sql.count("UNION ALL"), 2)
        self.assertEqual(sql.count("%s"), 6)
        self.assertIn("rr.executed_at AS done_at", sql)
        self.assertIn("t.last_completed_at AS done_at", sql)

    def test_final_run_of_limited_recurring_is_not_counted_twice(self):
        sql = d.completion_events_sql()
        self.assertIn("rx.executed_at=t.completed_at", sql)

    def test_legacy_last_completed_only_without_runs(self):
        legacy_branch = d.completion_events_sql().split("UNION ALL")[2]
        self.assertIn("NOT EXISTS (SELECT 1 FROM recurring_task_runs rx WHERE rx.task_id=t.id)", legacy_branch)

    def test_range_params_are_whole_days(self):
        params = d._range_params(date(2026, 11, 1), date(2026, 11, 26))
        self.assertEqual(params, (datetime(2026, 11, 1), datetime(2026, 11, 26)) * 3)


class AggregateCompletionsTests(unittest.TestCase):
    def setUp(self):
        self.events = [
            # Rutina diaria ejecutada 3 veces esta semana: cuentan las 3.
            ev(1, datetime(2026, 11, 23, 8), recurring=True, due=date(2026, 11, 23), project_id=7, project_name="Casa"),
            ev(1, datetime(2026, 11, 24, 8), recurring=True, due=date(2026, 11, 23), project_id=7, project_name="Casa"),
            ev(1, datetime(2026, 11, 25, 8), recurring=True, due=date(2026, 11, 25), project_id=7, project_name="Casa"),
            # Puntual vencida cerrada hoy, creada hace 10 días.
            ev(2, datetime(2026, 11, 25, 12), due=date(2026, 11, 20), created=datetime(2026, 11, 15, 9)),
            # Puntual del día 2 (mes, periodo 30d) creada el mismo día.
            ev(3, datetime(2026, 11, 2, 10), created=datetime(2026, 11, 2, 9), project_id=8, project_name="Web"),
            # Periodo anterior (30d): 27/10 es el primer día del actual, 26/10 cae en el anterior.
            ev(4, datetime(2026, 10, 26, 10), created=datetime(2026, 10, 1)),
            # Futuro (reloj desajustado): se ignora.
            ev(5, datetime(2026, 11, 26, 10)),
        ]
        self.c = d.aggregate_completions(self.events, TODAY, 30)

    def test_window_counts(self):
        self.assertEqual(self.c["today"], 2)
        self.assertEqual(self.c["week"], 4)
        self.assertEqual(self.c["month"], 5)
        self.assertEqual(self.c["period"], 5)
        self.assertEqual(self.c["prev_period"], 1)
        self.assertEqual(self.c["period_delta"], 400)

    def test_recurring_split_and_lead_time_only_for_oneoff(self):
        self.assertEqual(self.c["period_recurring"], 3)
        self.assertEqual(self.c["period_oneoff"], 2)
        self.assertEqual(self.c["avg_lead_days"], 5)  # (10 + 0) / 2

    def test_overdue_rescue_includes_late_recurring_runs(self):
        self.assertEqual(self.c["rescue_today"], 1)
        self.assertEqual(self.c["rescue_week"], 2)  # rutina del 24 con vencimiento 23 + tarea 2

    def test_focus_numbers(self):
        self.assertEqual(self.c["projects_today"], 2)  # Casa + sin proyecto
        self.assertEqual(self.c["week_with_project"], 3)
        self.assertEqual(self.c["week_project_share"], 75)

    def test_daily_series_and_weekday_sum_match_period(self):
        series_total = sum(v for k, v in (self.c["daily_oneoff"] + self.c["daily_recurring"]).items()
                           if k >= date(2026, 10, 27))
        self.assertEqual(series_total, self.c["period"])
        self.assertEqual(sum(self.c["weekday"]), self.c["period"])
        self.assertEqual(self.c["weekday"][0], 2)  # lunes 23/11 y lunes 02/11

    def test_top_projects_sorted_by_count(self):
        self.assertEqual(
            [(p["id"], p["name"], p["c"]) for p in self.c["top_projects"]],
            [(7, "Casa", 3), (None, "Inbox / sin proyecto", 1), (8, "Web", 1)],
        )

    def test_period_task_ids_keep_one_entry_per_run(self):
        self.assertEqual(Counter(self.c["period_task_ids"]), Counter({1: 3, 2: 1, 3: 1}))

    def test_empty(self):
        c = d.aggregate_completions([], TODAY, 7)
        self.assertEqual((c["period"], c["avg_lead_days"], c["week_project_share"], c["period_delta"]), (0, 0, 0, None))
        self.assertEqual(c["weekday"], [0] * 7)


class HelpersTests(unittest.TestCase):
    def test_top_tags_counts_each_completion(self):
        tags_map = {1: [{"id": 10, "name": "casa"}], 2: [{"id": 10, "name": "casa"}, {"id": 11, "name": "Admin"}]}
        self.assertEqual(
            d.top_tags([1, 1, 2, 3], tags_map),
            [{"id": 10, "name": "casa", "c": 3}, {"id": 11, "name": "Admin", "c": 1}],
        )

    def test_pct_and_delta(self):
        self.assertEqual(d.pct(1, 3), 33)
        self.assertEqual(d.pct(5, 0), 0)
        self.assertEqual(d.delta_pct(90, 100), -10)
        self.assertIsNone(d.delta_pct(5, 0))

    def test_nice_axis(self):
        self.assertEqual(d.nice_axis(0), (4, 1))
        self.assertEqual(d.nice_axis(3), (4, 1))
        self.assertEqual(d.nice_axis(9), (12, 3))

    def test_window_start_covers_month_previous_period_and_moving_average(self):
        self.assertEqual(d.events_window_start(TODAY, 7), date(2026, 11, 1))
        self.assertEqual(d.events_window_start(TODAY, 30), date(2026, 9, 27))

    def test_completed_list_ranges(self):
        self.assertEqual(d.completed_list_range("today", 30, TODAY)[0], TODAY)
        self.assertEqual(d.completed_list_range("week", 30, TODAY)[0], date(2026, 11, 23))
        self.assertEqual(d.completed_list_range("month", 30, TODAY)[0], date(2026, 11, 1))
        start, title, _ = d.completed_list_range("days", 7, TODAY)
        self.assertEqual(start, date(2026, 11, 19))
        self.assertIn("7 días", title)


class TrendChartTests(unittest.TestCase):
    def test_bars_axis_and_moving_average(self):
        start = TODAY - timedelta(days=6)
        oneoff = {start: 2, TODAY: 1}
        recurring = {TODAY: 4, start - timedelta(days=1): 7}  # día previo: solo para la media
        chart = d.build_trend_chart(oneoff, recurring, start, TODAY)
        self.assertEqual(len(chart["bars"]), 7)
        self.assertEqual(sum(b["total"] for b in chart["bars"]), 7)
        self.assertEqual(chart["max_day"], 5)
        self.assertEqual([t["label"] for t in chart["y_ticks"]], [0, 2, 4, 6, 8])
        self.assertEqual(chart["bars"][0]["avg"], round(9 / 7, 1))
        last = chart["bars"][-1]
        self.assertEqual((last["oneoff"], last["rec"]), (1, 4))
        self.assertAlmostEqual(last["oneoff_h"] + last["rec_h"], chart["axis_y"] - last["rec_y"], places=1)
        self.assertEqual(len(chart["avg_polyline"].split()), 7)


class PunctualityTests(unittest.TestCase):
    """Puntualidad de las periódicas: ejecución a tiempo si DATE(executed_at) <= previous_due_date."""

    @staticmethod
    def rr(task_id, executed, due, title=None):
        return {"task_id": task_id, "title": title or f"T{task_id}",
                "executed_at": executed, "previous_due_date": due}

    def test_period_rate_and_average_delay(self):
        runs = [
            self.rr(1, datetime(2026, 11, 25, 9), date(2026, 11, 25)),   # a tiempo
            self.rr(1, datetime(2026, 11, 24, 23), date(2026, 11, 25)),  # adelantada: a tiempo
            self.rr(2, datetime(2026, 11, 23, 8), date(2026, 11, 20)),   # 3 días tarde
            self.rr(2, datetime(2026, 11, 20, 8), date(2026, 11, 19)),   # 1 día tarde
        ]
        p = d.punctuality(runs, TODAY, 7)
        self.assertEqual(p["cur"], {"runs": 4, "on_time": 2, "rate": 50, "avg_delay": 1.0})

    def test_delta_in_points_against_previous_period(self):
        runs = [
            self.rr(1, datetime(2026, 11, 25, 9), date(2026, 11, 25)),
            self.rr(1, datetime(2026, 11, 17, 9), date(2026, 11, 16)),  # periodo anterior, tarde
            self.rr(1, datetime(2026, 11, 16, 9), date(2026, 11, 16)),  # periodo anterior, a tiempo
        ]
        p = d.punctuality(runs, TODAY, 7)
        self.assertEqual(p["prev"]["rate"], 50)
        self.assertEqual(p["rate_delta"], 50)

    def test_without_previous_runs_there_is_no_delta(self):
        p = d.punctuality([self.rr(1, datetime(2026, 11, 25, 9), date(2026, 11, 25))], TODAY, 7)
        self.assertIsNone(p["rate_delta"])
        self.assertEqual(d.punctuality([], TODAY, 7)["cur"], {"runs": 0, "on_time": 0, "rate": 0, "avg_delay": 0.0})

    def test_runs_outside_both_periods_are_ignored_for_rate(self):
        p = d.punctuality([self.rr(1, datetime(2026, 10, 1, 9), date(2026, 9, 1))], TODAY, 7)
        self.assertEqual(p["cur"]["runs"], 0)
        self.assertEqual(p["prev"]["runs"], 0)

    def test_streak_counts_consecutive_on_time_runs_from_latest(self):
        runs = [
            self.rr(1, datetime(2026, 11, 25, 9), date(2026, 11, 25)),
            self.rr(1, datetime(2026, 11, 24, 9), date(2026, 11, 24)),
            self.rr(1, datetime(2026, 11, 23, 9), date(2026, 11, 21)),  # tarde: corta la racha
            self.rr(1, datetime(2026, 10, 1, 9), date(2026, 10, 1)),    # fuera del periodo, no cuenta
        ]
        rows = d.punctuality(runs, TODAY, 7)["tasks"]
        self.assertEqual(rows[0]["streak"], 2)

    def test_task_table_lists_least_punctual_first_and_skips_fully_punctual(self):
        runs = [
            self.rr(1, datetime(2026, 11, 25, 9), date(2026, 11, 25), "Siempre"),
            self.rr(2, datetime(2026, 11, 25, 9), date(2026, 11, 24), "A veces"),
            self.rr(2, datetime(2026, 11, 23, 9), date(2026, 11, 23), "A veces"),
            self.rr(3, datetime(2026, 11, 25, 9), date(2026, 11, 20), "Nunca"),
        ]
        rows = d.punctuality(runs, TODAY, 7)["tasks"]
        self.assertEqual([r["title"] for r in rows], ["Nunca", "A veces"])
        self.assertEqual(rows[0], {"task_id": 3, "title": "Nunca", "runs": 1, "on_time": 0,
                                   "rate": 0, "avg_delay": 5.0, "streak": 0})
        self.assertEqual(rows[1]["rate"], 50)

    def test_task_table_is_limited(self):
        runs = [self.rr(i, datetime(2026, 11, 25, 9), date(2026, 11, 24)) for i in range(1, 15)]
        self.assertEqual(len(d.punctuality(runs, TODAY, 7, limit=10)["tasks"]), 10)


class WeeklyBalanceTests(unittest.TestCase):
    def test_created_rows_split_in_current_and_previous_period(self):
        rows = [{"d": date(2026, 11, 25), "c": 2}, {"d": date(2026, 11, 19), "c": 3},
                {"d": date(2026, 11, 18), "c": 1}]
        created = d.summarize_created(rows, TODAY, 7)
        self.assertEqual(created["cur"], 5)   # periodo 19/11–25/11
        self.assertEqual(created["prev"], 1)
        self.assertEqual(created["daily"], {date(2026, 11, 25): 2, date(2026, 11, 19): 3})

    def test_weeks_start_on_monday_and_are_clipped_to_the_period(self):
        created = Counter({date(2026, 11, 19): 3, date(2026, 11, 25): 2})
        closed = Counter({date(2026, 11, 22): 1, date(2026, 11, 23): 4})
        weeks = d.weekly_balance(created, closed, date(2026, 11, 19), TODAY)
        self.assertEqual([(w["start"], w["end"]) for w in weeks],
                         [(date(2026, 11, 19), date(2026, 11, 22)), (date(2026, 11, 23), TODAY)])
        self.assertEqual([(w["created"], w["closed"], w["net"]) for w in weeks], [(3, 1, 2), (2, 4, -2)])

    def test_sums_match_period_totals_and_bars_are_scaled(self):
        created = Counter({TODAY - timedelta(days=i): 1 for i in range(30)})
        closed = Counter({TODAY: 6})
        weeks = d.weekly_balance(created, closed, TODAY - timedelta(days=29), TODAY)
        self.assertEqual(sum(w["created"] for w in weeks), 30)
        self.assertEqual(sum(w["closed"] for w in weeks), 6)
        self.assertEqual(len(weeks), 5)
        self.assertEqual(max(max(w["created_pct"], w["closed_pct"]) for w in weeks), 100.0)


class DashboardRouteTests(unittest.TestCase):
    def test_context_is_consistent(self):
        events = [ev(1, datetime(2026, 11, 25, 8), recurring=True, project_id=7, project_name="Casa"),
                  ev(2, datetime(2026, 11, 24, 8), created=datetime(2026, 11, 20))]
        stubs = {
            "_today_madrid": lambda: TODAY,
            "load_completion_events": lambda start, today: events,
            "load_tags_map": lambda ids: {1: [{"id": 3, "name": "rutina"}]},
            "load_created_oneoff": lambda today, days: {"cur": 4, "prev": 2, "daily": Counter({TODAY: 4})},
            "load_recurring_runs": lambda: [
                {"task_id": 1, "title": "Regar", "executed_at": datetime(2026, 11, 25, 8),
                 "previous_due_date": date(2026, 11, 24)},
            ],
            "load_backlog": lambda today: {"inbox": 0},
            "load_inventory": lambda: {},
            "load_habits_today": lambda today: {},
            "load_waiting": lambda today: {},
            "load_gtd_health": lambda today: {},
            "excluded_roles_label": lambda: "Sometime",
        }
        with application.app.test_request_context("/dashboard?days=7"), \
             patch.multiple(d, **stubs), patch.object(d, "render_template", side_effect=lambda tpl, **ctx: ctx):
            ctx = d.dashboard()
        self.assertEqual(ctx["period_days"], 7)
        self.assertEqual(ctx["comp"]["period"], 2)
        self.assertEqual(sum(b["total"] for b in ctx["chart"]["bars"]), 2)
        self.assertEqual(ctx["close_rate"], 25)  # 1 puntual cerrada / 4 creadas
        self.assertEqual(ctx["net_flow"], 3)
        self.assertEqual(ctx["top_tags"], [{"id": 3, "name": "rutina", "c": 1}])
        self.assertEqual(ctx["punctuality"]["cur"]["runs"], 1)
        self.assertEqual(ctx["punctuality"]["tasks"][0]["title"], "Regar")
        self.assertEqual(sum(w["created"] for w in ctx["weekly_balance"]), 4)
        self.assertEqual(sum(w["closed"] for w in ctx["weekly_balance"]), 1)

    def test_completed_list_pager_keeps_days(self):
        with application.app.test_request_context("/dashboard/completed?period=days&days=90"), \
             patch.object(d, "_today_madrid", lambda: TODAY), \
             patch.object(d, "q1", return_value={"c": 0}), patch.object(d, "q", return_value=[]) as q, \
             patch.object(d, "render_template", side_effect=lambda tpl, **ctx: ctx):
            ctx = d.dashboard_completed()
        self.assertEqual(ctx["pager_args"], {"period": "days", "days": 90})
        self.assertEqual(q.call_args[0][1][0], datetime(2026, 8, 28))

    def test_overdue_list_filters_by_effective_due(self):
        with application.app.test_request_context("/dashboard/overdue"), \
             patch.object(d, "_today_madrid", lambda: TODAY), \
             patch.object(d, "q1", return_value={"c": 0}) as q1, patch.object(d, "q", return_value=[]), \
             patch.object(d, "render_template", side_effect=lambda tpl, **ctx: ctx):
            ctx = d.dashboard_overdue()
        self.assertEqual(ctx["list_endpoint"], "dashboard_overdue")
        self.assertIn("< %s", q1.call_args[0][0])
        self.assertEqual(q1.call_args[0][1], (TODAY,))


if __name__ == "__main__":
    unittest.main()
