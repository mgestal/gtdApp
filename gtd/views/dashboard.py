"""Dashboard de KPIs y sus listados.

Completadas: cada cierre es un *evento* (ver :func:`completion_events_sql`):
- tareas puntuales: ``tasks.completed_at``;
- tareas periódicas: una fila de ``recurring_task_runs`` por ejecución;
- histórico anterior a ``recurring_task_runs``: ``tasks.last_completed_at`` de las
  periódicas sin ninguna ejecución registrada.
Todas las métricas de productividad (KPI, gráfica, proyectos, etiquetas, enfoque)
salen de esos eventos, así que cuadran entre sí.
"""
from __future__ import annotations

import math
from collections import Counter
from datetime import date, datetime, time, timedelta
from typing import Any, Dict, Iterable, List, Optional, Tuple

from flask import render_template, request

import gtd_roles as _gtd_roles_mod
from gtd.config import cfg_int
from gtd.utils import _today_madrid, coerce_int
from gtd.core import app
from gtd.db import q, q1
from gtd.roles import non_active_project_folder_ids, role_folder, role_tag_filter, role_tag_sql_names
from gtd.recurrence import recurring_effective_due_sql
from gtd.common import load_tags_map
from gtd import weekly_review as wr

PERIOD_CHOICES = (7, 30, 90)
MOVING_AVG_DAYS = 7
REVIEW_WARN_DAYS = 7

_EVENT_COLUMNS = (
    "t.id, t.title, t.location, t.notes, t.priority, t.recurrence_rule, t.max_occurrences, t.created_at, "
    "t.project_id, p.name AS project_name, fd.id AS folder_id, fd.name AS folder_name"
)
_EVENT_JOINS = (
    "LEFT JOIN projects p ON p.id=t.project_id "
    "LEFT JOIN folders fd ON fd.id=COALESCE(t.folder_id, p.folder_id) "
)
_RANGE = "{col} >= %s AND {col} < %s"


def completion_events_sql() -> str:
    """SELECT con un evento por cierre en ``[inicio, fin)``; espera 3 pares de parámetros.

    Columnas: las de la tarea + ``due_date`` (vencimiento que tenía al cerrarse),
    ``done_at`` y ``is_recurring``. El cierre final de una periódica que alcanza
    ``max_occurrences`` rellena ``completed_at`` *y* una fila en ``recurring_task_runs``
    con la misma hora; se cuenta solo como ejecución.
    """
    return (
        f"SELECT {_EVENT_COLUMNS}, t.due_date AS due_date, t.completed_at AS done_at, 0 AS is_recurring "
        f"FROM tasks t {_EVENT_JOINS}"
        "WHERE t.deleted_at IS NULL AND t.completed_at IS NOT NULL "
        f"AND {_RANGE.format(col='t.completed_at')} "
        "AND NOT EXISTS (SELECT 1 FROM recurring_task_runs rx "
        "WHERE rx.task_id=t.id AND rx.executed_at=t.completed_at) "
        "UNION ALL "
        f"SELECT {_EVENT_COLUMNS}, rr.previous_due_date AS due_date, rr.executed_at AS done_at, 1 AS is_recurring "
        f"FROM recurring_task_runs rr JOIN tasks t ON t.id=rr.task_id {_EVENT_JOINS}"
        "WHERE t.deleted_at IS NULL "
        f"AND {_RANGE.format(col='rr.executed_at')} "
        "UNION ALL "
        f"SELECT {_EVENT_COLUMNS}, NULL AS due_date, t.last_completed_at AS done_at, 1 AS is_recurring "
        f"FROM tasks t {_EVENT_JOINS}"
        "WHERE t.deleted_at IS NULL AND t.last_completed_at IS NOT NULL "
        f"AND {_RANGE.format(col='t.last_completed_at')} "
        "AND NOT EXISTS (SELECT 1 FROM recurring_task_runs rx WHERE rx.task_id=t.id)"
    )


def _day_start(d: date) -> datetime:
    return datetime.combine(d, time.min)


def _range_params(start: date, end_exclusive: date) -> Tuple[Any, ...]:
    return (_day_start(start), _day_start(end_exclusive)) * 3


def load_completion_events(start: date, today: date) -> List[Dict[str, Any]]:
    return q(completion_events_sql(), _range_params(start, today + timedelta(days=1))) or []


def period_windows(today: date, period_days: int) -> Dict[str, date]:
    period_start = today - timedelta(days=period_days - 1)
    return {
        "monday": today - timedelta(days=today.weekday()),
        "first_of_month": today.replace(day=1),
        "period_start": period_start,
        "prev_start": period_start - timedelta(days=period_days),
    }


def events_window_start(today: date, period_days: int) -> date:
    """Primer día que hay que cargar para calcular todo (mes, periodo anterior y media móvil)."""
    w = period_windows(today, period_days)
    avg_start = w["period_start"] - timedelta(days=MOVING_AVG_DAYS - 1)
    return min(w["monday"], w["first_of_month"], w["prev_start"], avg_start)


def _as_date(v: Any) -> Optional[date]:
    if v is None:
        return None
    if isinstance(v, datetime):
        return v.date()
    if isinstance(v, date):
        return v
    return datetime.fromisoformat(str(v)).date()


def pct(part: int, whole: int) -> int:
    return int(round(part * 100 / whole)) if whole else 0


def delta_pct(current: int, previous: int) -> Optional[int]:
    """Variación porcentual frente al periodo anterior (None si no hay referencia)."""
    if not previous:
        return None
    return int(round((current - previous) * 100 / previous))


def aggregate_completions(events: Iterable[Dict[str, Any]], today: date, period_days: int) -> Dict[str, Any]:
    """Agrega los eventos de cierre en todos los contadores del dashboard (sin BD)."""
    w = period_windows(today, period_days)
    monday, first_of_month = w["monday"], w["first_of_month"]
    period_start, prev_start = w["period_start"], w["prev_start"]

    out: Dict[str, Any] = {
        "today": 0, "week": 0, "month": 0, "period": 0, "prev_period": 0,
        "period_oneoff": 0, "period_recurring": 0,
        "rescue_today": 0, "rescue_week": 0,
        "week_with_project": 0,
    }
    projects_today: set = set()
    lead_days: List[int] = []
    daily_oneoff: Counter = Counter()
    daily_recurring: Counter = Counter()
    weekday: Counter = Counter()
    by_project: Counter = Counter()
    project_names: Dict[Optional[int], str] = {}
    period_task_ids: List[int] = []

    for ev in events:
        d = _as_date(ev.get("done_at"))
        if d is None or d > today:
            continue
        recurring = bool(ev.get("is_recurring"))
        due = _as_date(ev.get("due_date"))
        overdue = due is not None and due < d
        project_id = ev.get("project_id")

        (daily_recurring if recurring else daily_oneoff)[d] += 1
        if d == today:
            out["today"] += 1
            projects_today.add(project_id or 0)
            out["rescue_today"] += int(overdue)
        if d >= monday:
            out["week"] += 1
            out["rescue_week"] += int(overdue)
            out["week_with_project"] += int(project_id is not None)
        if d >= first_of_month:
            out["month"] += 1
        if prev_start <= d < period_start:
            out["prev_period"] += 1
        if d >= period_start:
            out["period"] += 1
            weekday[d.weekday()] += 1
            by_project[project_id] += 1
            project_names[project_id] = ev.get("project_name") or "Inbox / sin proyecto"
            period_task_ids.append(int(ev["id"]))
            if recurring:
                out["period_recurring"] += 1
            else:
                out["period_oneoff"] += 1
                created = _as_date(ev.get("created_at"))
                if created is not None:
                    lead_days.append(max(0, (d - created).days))

    out["projects_today"] = len(projects_today)
    out["avg_lead_days"] = int(round(sum(lead_days) / len(lead_days))) if lead_days else 0
    out["week_project_share"] = pct(out["week_with_project"], out["week"])
    out["period_delta"] = delta_pct(out["period"], out["prev_period"])
    out["daily_oneoff"] = daily_oneoff
    out["daily_recurring"] = daily_recurring
    out["weekday"] = [weekday.get(i, 0) for i in range(7)]
    out["top_projects"] = [
        {"id": pid, "name": project_names[pid], "c": c}
        for pid, c in sorted(by_project.items(), key=lambda kv: (-kv[1], project_names[kv[0]].lower()))[:6]
    ]
    out["period_task_ids"] = period_task_ids
    return out


def _punctuality_block(delays: List[int]) -> Dict[str, Any]:
    on_time = sum(1 for x in delays if x == 0)
    return {
        "runs": len(delays),
        "on_time": on_time,
        "rate": pct(on_time, len(delays)),
        "avg_delay": round(sum(delays) / len(delays), 1) if delays else 0.0,
    }


def punctuality(runs: Iterable[Dict[str, Any]], today: date, period_days: int, limit: int = 10) -> Dict[str, Any]:
    """Puntualidad de las periódicas a partir de sus ejecuciones (sin BD).

    Una ejecución va a tiempo si su día es <= ``previous_due_date``; el retraso es
    la diferencia en días (0 si va a tiempo). Las ocurrencias saltadas no cuentan.
    La racha de cada tarea son sus ejecuciones a tiempo consecutivas, desde la más
    reciente hacia atrás y en todo el histórico. La tabla lista las tareas con
    alguna ejecución tarde en el periodo, de menos a más puntual.
    """
    w = period_windows(today, period_days)
    period_start, prev_start = w["period_start"], w["prev_start"]
    cur: List[int] = []
    prev: List[int] = []
    per_task: Dict[int, Dict[str, Any]] = {}

    for r in runs:
        done, due = _as_date(r.get("executed_at")), _as_date(r.get("previous_due_date"))
        if done is None or due is None or done > today:
            continue
        delay = max(0, (done - due).days)
        task = per_task.setdefault(int(r["task_id"]), {"title": r.get("title") or "", "history": [], "period": []})
        task["history"].append((r["executed_at"], delay))
        if done >= period_start:
            cur.append(delay)
            task["period"].append(delay)
        elif done >= prev_start:
            prev.append(delay)

    rows = []
    for task_id, task in per_task.items():
        block = _punctuality_block(task["period"])
        if not block["runs"] or block["on_time"] == block["runs"]:
            continue
        streak = 0
        for _, delay in sorted(task["history"], key=lambda h: h[0], reverse=True):
            if delay:
                break
            streak += 1
        rows.append({"task_id": task_id, "title": task["title"], **block, "streak": streak})
    rows.sort(key=lambda r: (r["rate"], -r["avg_delay"], r["title"].lower()))

    cur_block, prev_block = _punctuality_block(cur), _punctuality_block(prev)
    return {
        "cur": cur_block,
        "prev": prev_block,
        "rate_delta": cur_block["rate"] - prev_block["rate"] if prev_block["runs"] else None,
        "tasks": rows[:limit],
    }


def summarize_created(rows: Iterable[Dict[str, Any]], today: date, period_days: int) -> Dict[str, Any]:
    """Altas diarias (``d``, ``c``) → totales del periodo actual/anterior y desglose diario del actual."""
    w = period_windows(today, period_days)
    out: Dict[str, Any] = {"cur": 0, "prev": 0, "daily": Counter()}
    for r in rows:
        day, c = _as_date(r.get("d")), int(r.get("c") or 0)
        if day is None or day > today:
            continue
        if day >= w["period_start"]:
            out["cur"] += c
            out["daily"][day] += c
        elif day >= w["prev_start"]:
            out["prev"] += c
    return out


def weekly_balance(created_daily: Dict[date, int], closed_daily: Dict[date, int],
                   period_start: date, today: date) -> List[Dict[str, Any]]:
    """Creadas frente a cerradas por semana (lunes a domingo, recortada al periodo)."""
    weeks = []
    start = period_start
    while start <= today:
        end = min(start + timedelta(days=6 - start.weekday()), today)
        days = [start + timedelta(days=i) for i in range((end - start).days + 1)]
        created = sum(created_daily.get(x, 0) for x in days)
        closed = sum(closed_daily.get(x, 0) for x in days)
        weeks.append({"start": start, "end": end, "label": start.strftime("%d/%m"),
                      "created": created, "closed": closed, "net": created - closed})
        start = end + timedelta(days=1)
    vmax = max([max(w["created"], w["closed"]) for w in weeks] + [1])
    for w in weeks:
        w["created_pct"] = round(w["created"] * 100 / vmax, 1)
        w["closed_pct"] = round(w["closed"] * 100 / vmax, 1)
    return weeks


def top_tags(task_ids: List[int], tags_map: Dict[int, List[Dict[str, Any]]], limit: int = 10) -> List[Dict[str, Any]]:
    """Etiquetas más frecuentes en los cierres (una tarea periódica cuenta cada ejecución)."""
    counts: Counter = Counter()
    names: Dict[int, str] = {}
    for tid in task_ids:
        for tag in tags_map.get(tid, []):
            counts[tag["id"]] += 1
            names[tag["id"]] = tag["name"]
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], names[kv[0]].lower()))[:limit]
    return [{"id": tid, "name": names[tid], "c": c} for tid, c in ranked]


def nice_axis(vmax: int, steps: int = 4) -> Tuple[int, int]:
    """(máximo del eje, paso) con paso entero y al menos 1."""
    step = max(1, math.ceil(max(vmax, 1) / steps))
    return step * steps, step


def build_trend_chart(daily_oneoff: Dict[date, int], daily_recurring: Dict[date, int],
                      period_start: date, today: date) -> Dict[str, Any]:
    """Geometría SVG: barras apiladas (puntuales + periódicas) y media móvil de 7 días."""
    width, height = 920, 240
    pad_l, pad_r, pad_t, pad_b = 36, 8, 12, 34
    plot_w, plot_h = width - pad_l - pad_r, height - pad_t - pad_b
    n_days = (today - period_start).days + 1
    days = [period_start + timedelta(days=i) for i in range(n_days)]

    def total(d: date) -> int:
        return daily_oneoff.get(d, 0) + daily_recurring.get(d, 0)

    averages = []
    for d in days:
        window = [total(d - timedelta(days=k)) for k in range(MOVING_AVG_DAYS)]
        averages.append(sum(window) / MOVING_AVG_DAYS)

    vmax = max([total(d) for d in days] + [math.ceil(a) for a in averages] + [0])
    axis_max, step = nice_axis(vmax)
    axis_y = pad_t + plot_h
    slot = plot_w / n_days
    bar_w = max(1.0, slot * 0.72)

    def y_of(v: float) -> float:
        return round(axis_y - plot_h * v / axis_max, 2)

    bars = []
    avg_points = []
    for i, d in enumerate(days):
        oneoff, rec = daily_oneoff.get(d, 0), daily_recurring.get(d, 0)
        cx = pad_l + slot * (i + 0.5)
        y_oneoff = y_of(oneoff)
        y_total = y_of(oneoff + rec)
        bars.append({
            "x": round(cx - bar_w / 2, 2), "w": round(bar_w, 2),
            "oneoff_y": y_oneoff, "oneoff_h": round(axis_y - y_oneoff, 2),
            "rec_y": y_total, "rec_h": round(y_oneoff - y_total, 2),
            "oneoff": oneoff, "rec": rec, "total": oneoff + rec,
            "avg": round(averages[i], 1), "label": d.strftime("%d/%m"),
        })
        avg_points.append(f"{round(cx, 2)},{y_of(averages[i])}")

    tick_count = 5 if n_days <= 30 else 7
    tick_idx = sorted({int(round(i * (n_days - 1) / (tick_count - 1))) for i in range(tick_count)})
    return {
        "width": width, "height": height, "pad_l": pad_l, "right": width - pad_r, "axis_y": axis_y,
        "bars": bars,
        "avg_polyline": " ".join(avg_points),
        "y_ticks": [{"y": y_of(v), "label": v} for v in range(0, axis_max + 1, step)],
        "x_ticks": [{"x": round(pad_l + slot * (i + 0.5), 2), "label": bars[i]["label"]} for i in tick_idx],
        "max_day": max([b["total"] for b in bars] + [0]),
    }


def excluded_roles_label() -> str:
    """Nombres de las carpetas que no cuentan como proyectos activos (según roles GTD)."""
    return ", ".join(role_folder(r) for r in _gtd_roles_mod.NON_ACTIVE_PROJECT_FOLDER_ROLES)


def _active_scope_sql() -> Tuple[str, Tuple[Any, ...]]:
    """Expresión SQL: la tarea (alias t, proyecto p) no está en carpetas de roles excluidas."""
    excluded = tuple(sorted(non_active_project_folder_ids()))
    if not excluded:
        return "1=1", ()
    ph = ",".join(["%s"] * len(excluded))
    return (
        f"((t.folder_id IS NULL OR t.folder_id NOT IN ({ph})) "
        f"AND (t.project_id IS NULL OR p.folder_id IS NULL OR p.folder_id NOT IN ({ph})))",
        excluded + excluded,
    )


_RECURRING_SQL = "(t.recurrence_rule IS NOT NULL AND TRIM(t.recurrence_rule)<>'')"
_OPEN_TASKS_WHERE = (
    "WHERE t.completed_at IS NULL AND t.archived=0 AND t.deleted_at IS NULL "
    "AND (t.project_id IS NULL OR p.archived=0) "
)


def load_backlog(today: date) -> Dict[str, Any]:
    """Contadores de pendientes abiertas en una sola consulta."""
    scope_sql, scope_params = _active_scope_sql()
    recurring_due_join, effective_due_expr = recurring_effective_due_sql("t")
    row = q1(
        "SELECT "
        "SUM(x.in_scope) AS pending_active, "
        "SUM(x.is_inbox) AS inbox, "
        "MAX(CASE WHEN x.is_inbox=1 THEN DATEDIFF(%s, DATE(x.created_at)) END) AS inbox_oldest, "
        "SUM(CASE WHEN x.eff_due < %s THEN 1 ELSE 0 END) AS overdue, "
        "AVG(CASE WHEN x.in_scope=1 AND x.is_rec=0 THEN DATEDIFF(%s, DATE(x.created_at)) END) AS age_avg, "
        "MAX(CASE WHEN x.in_scope=1 AND x.is_rec=0 THEN DATEDIFF(%s, DATE(x.created_at)) END) AS age_max, "
        "SUM(CASE WHEN x.in_scope=1 AND x.project_id IS NULL THEN 1 ELSE 0 END) AS reactive, "
        "SUM(CASE WHEN x.in_scope=1 AND x.project_id IS NOT NULL THEN 1 ELSE 0 END) AS structured "
        "FROM ("
        f"SELECT t.project_id, t.created_at, {effective_due_expr} AS eff_due, "
        f"CASE WHEN {_RECURRING_SQL} THEN 1 ELSE 0 END AS is_rec, "
        "CASE WHEN t.project_id IS NULL AND t.folder_id IS NULL THEN 1 ELSE 0 END AS is_inbox, "
        f"CASE WHEN {scope_sql} THEN 1 ELSE 0 END AS in_scope "
        "FROM tasks t LEFT JOIN projects p ON p.id=t.project_id "
        f"{recurring_due_join}"
        f"{_OPEN_TASKS_WHERE}"
        ") x",
        (today, today, today, today) + scope_params,
    ) or {}

    def as_int(key: str) -> int:
        v = row.get(key)
        return int(round(float(v))) if v is not None else 0

    reactive, structured = as_int("reactive"), as_int("structured")
    return {
        "pending_active": as_int("pending_active"),
        "inbox": as_int("inbox"),
        "inbox_oldest": as_int("inbox_oldest"),
        "overdue": as_int("overdue"),
        "age_avg": as_int("age_avg"),
        "age_max": as_int("age_max"),
        "reactive": reactive,
        "structured": structured,
        "structured_share": pct(structured, reactive + structured),
    }


def load_inventory() -> Dict[str, int]:
    """Papelera, archivadas y proyectos activos/archivados."""
    excluded = tuple(sorted(non_active_project_folder_ids()))
    projects_filter = ""
    if excluded:
        projects_filter = "AND (folder_id IS NULL OR folder_id NOT IN (" + ",".join(["%s"] * len(excluded)) + ")) "
    row = q1(
        "SELECT "
        "(SELECT COUNT(*) FROM tasks WHERE deleted_at IS NOT NULL) AS trash_tasks, "
        "(SELECT COUNT(*) FROM tasks WHERE archived=1 AND deleted_at IS NULL) AS archived_tasks, "
        "(SELECT COUNT(*) FROM projects WHERE archived=1 AND deleted_at IS NULL) AS archived_projects, "
        "(SELECT COUNT(*) FROM projects WHERE archived=0 AND deleted_at IS NULL "
        f"{projects_filter}) AS active_projects",
        excluded,
    ) or {}
    return {k: int(row.get(k) or 0) for k in ("trash_tasks", "archived_tasks", "archived_projects", "active_projects")}


def load_created_oneoff(today: date, period_days: int) -> Dict[str, Any]:
    """Tareas puntuales (nunca periódicas) creadas en el periodo actual y en el anterior.

    Devuelve ``cur``, ``prev`` y ``daily`` (altas por día del periodo actual).
    """
    w = period_windows(today, period_days)
    rows = q(
        "SELECT DATE(t.created_at) AS d, COUNT(*) AS c "
        "FROM tasks t "
        "WHERE t.deleted_at IS NULL AND t.created_at >= %s AND t.created_at < %s "
        f"AND NOT {_RECURRING_SQL} "
        "AND NOT EXISTS (SELECT 1 FROM recurring_task_runs rx WHERE rx.task_id=t.id) "
        "GROUP BY DATE(t.created_at)",
        (_day_start(w["prev_start"]), _day_start(today + timedelta(days=1))),
    ) or []
    return summarize_created(rows, today, period_days)


def load_recurring_runs() -> List[Dict[str, Any]]:
    """Ejecuciones de periódicas no borradas (todo el histórico: la racha lo necesita)."""
    return q(
        "SELECT rr.task_id, t.title, rr.executed_at, rr.previous_due_date "
        "FROM recurring_task_runs rr JOIN tasks t ON t.id=rr.task_id "
        "WHERE t.deleted_at IS NULL AND rr.previous_due_date IS NOT NULL"
    ) or []


def load_habits_today(today: date) -> Dict[str, int]:
    recurring_due_join, effective_due_expr = recurring_effective_due_sql("t")
    row = q1(
        "SELECT "
        "(SELECT COUNT(*) FROM tasks t LEFT JOIN projects p ON p.id=t.project_id "
        f"{recurring_due_join}"
        f"WHERE {_RECURRING_SQL} AND t.archived=0 AND t.deleted_at IS NULL "
        "AND (t.project_id IS NULL OR p.archived=0) "
        f"AND {effective_due_expr}=%s) AS due_today, "
        "(SELECT COUNT(*) FROM recurring_task_runs rr JOIN tasks t ON t.id=rr.task_id "
        "LEFT JOIN projects p ON p.id=t.project_id "
        "WHERE rr.previous_due_date=%s AND rr.executed_at >= %s AND rr.executed_at < %s "
        "AND t.archived=0 AND t.deleted_at IS NULL "
        "AND (t.project_id IS NULL OR p.archived=0)) AS done_today",
        (today, today, _day_start(today), _day_start(today + timedelta(days=1))),
    ) or {}
    done = int(row.get("done_today") or 0)
    planned = done + int(row.get("due_today") or 0)
    return {"done": done, "planned": planned, "rate": pct(done, planned)}


def load_waiting(today: date) -> Dict[str, Any]:
    """Pendientes con la etiqueta del rol «waiting» (EnEspera) y la más antigua."""
    tag_filter, tag_params = role_tag_filter("waiting")
    row = q1(
        "SELECT COUNT(*) AS c, MAX(DATEDIFF(%s, DATE(t.created_at))) AS oldest "
        "FROM tasks t LEFT JOIN projects p ON p.id=t.project_id "
        f"{_OPEN_TASKS_WHERE}{tag_filter}",
        (today,) + tuple(tag_params),
    ) or {}
    names = role_tag_sql_names("waiting")
    tag = q1(
        "SELECT id, name FROM tags WHERE LOWER(name) IN (" + ",".join(["%s"] * len(names)) + ") ORDER BY id LIMIT 1",
        tuple(names),
    )
    return {
        "count": int(row.get("c") or 0),
        "oldest": int(row["oldest"]) if row.get("oldest") is not None else 0,
        "tag_id": int(tag["id"]) if tag else None,
        "tag_name": tag["name"] if tag else None,
    }


def load_gtd_health(today: date) -> Dict[str, Any]:
    state = wr.load_state(today)
    return {
        "review_days": state.days_since_last,
        "review_in_progress": state.in_progress,
        "review_warn": state.days_since_last is None or state.days_since_last > REVIEW_WARN_DAYS,
        "without_next_action": len(wr.projects_without_next_action()),
        "stalled": len(wr.stalled_projects()),
        "stalled_days": wr.stalled_project_days(),
    }


@app.route("/dashboard")
def dashboard():
    today = _today_madrid()
    period_days = coerce_int(request.args.get("days", 30), default=30, min_v=7, max_v=180)
    w = period_windows(today, period_days)

    events = load_completion_events(events_window_start(today, period_days), today)
    comp = aggregate_completions(events, today, period_days)
    tags_map = load_tags_map(sorted(set(comp["period_task_ids"])))
    tags = top_tags(comp["period_task_ids"], tags_map)
    chart = build_trend_chart(comp["daily_oneoff"], comp["daily_recurring"], w["period_start"], today)

    created = load_created_oneoff(today, period_days)
    close_rate = pct(comp["period_oneoff"], created["cur"])
    net_flow = created["cur"] - comp["period_oneoff"]
    balance = weekly_balance(created["daily"], comp["daily_oneoff"], w["period_start"], today)

    weekday_max = max(comp["weekday"] + [1])
    weekday_rows = [
        {"label": label, "c": c, "pct": round(c * 100 / weekday_max, 1)}
        for label, c in zip(("Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"), comp["weekday"])
    ]

    return render_template(
        "dashboard.html",
        period_days=period_days,
        period_choices=PERIOD_CHOICES,
        comp=comp,
        backlog=load_backlog(today),
        inventory=load_inventory(),
        habits=load_habits_today(today),
        waiting=load_waiting(today),
        health=load_gtd_health(today),
        close_rate=close_rate,
        net_flow=net_flow,
        created_period=created["cur"],
        weekly_balance=balance,
        punctuality=punctuality(load_recurring_runs(), today, period_days),
        chart=chart,
        weekday_rows=weekday_rows,
        project_max=max([p["c"] for p in comp["top_projects"]] + [1]),
        top_tags=tags,
        excluded_label=excluded_roles_label(),
    )


def _paging(total: int) -> Tuple[int, int, int, int]:
    per_page = cfg_int(["app", "pagination", "search_per_page"], default=25, min_v=5, max_v=500)
    page = coerce_int(request.args.get("page", 1), default=1, min_v=1, max_v=10 ** 6)
    pages = max(1, (total + per_page - 1) // per_page)
    page = min(page, pages)
    return page, pages, per_page, (page - 1) * per_page


def completed_list_range(period: str, days: int, today: date) -> Tuple[date, str, str]:
    """(inicio, título, subtítulo) del listado de completadas."""
    w = period_windows(today, days)
    if period == "week":
        return w["monday"], "Tareas realizadas esta semana", f"Desde {w['monday'].strftime('%d-%m-%Y')}"
    if period == "month":
        return w["first_of_month"], "Tareas realizadas este mes", f"Desde {w['first_of_month'].strftime('%d-%m-%Y')}"
    if period == "days":
        return (w["period_start"], f"Tareas realizadas en los últimos {days} días",
                f"Desde {w['period_start'].strftime('%d-%m-%Y')}")
    return today, "Tareas realizadas hoy", today.strftime("%d-%m-%Y")


@app.route("/dashboard/completed")
def dashboard_completed():
    period = (request.args.get("period") or "today").strip().lower()
    if period not in ("today", "week", "month", "days"):
        period = "today"
    days = coerce_int(request.args.get("days", 30), default=30, min_v=7, max_v=180)
    today = _today_madrid()
    start, title, subtitle = completed_list_range(period, days, today)
    params = _range_params(start, today + timedelta(days=1))
    events_sql = completion_events_sql()

    total_row = q1(f"SELECT COUNT(*) AS c FROM ({events_sql}) ev", params)
    total = int(total_row["c"]) if total_row else 0
    page, pages, per_page, offset = _paging(total)

    rows = q(
        f"SELECT ev.*, ev.done_at AS completed_at FROM ({events_sql}) ev "
        "ORDER BY ev.done_at DESC, ev.id DESC LIMIT %s OFFSET %s",
        params + (per_page, offset),
    )
    task_ids = sorted({r["id"] for r in rows})
    pager_args: Dict[str, Any] = {"period": period}
    if period == "days":
        pager_args["days"] = days

    return render_template(
        "dashboard_completed.html",
        period=period,
        pager_args=pager_args,
        title=title,
        subtitle=subtitle,
        rows=rows,
        tags_map=load_tags_map(task_ids) if task_ids else {},
        total=total,
        page=page,
        pages=pages,
        per_page=per_page,
    )


def _pending_list(view: str):
    """Listado paginado de pendientes: ``active`` (sin carpetas de roles) u ``overdue`` (vencidas)."""
    recurring_due_join, effective_due_expr = recurring_effective_due_sql("t")
    today = _today_madrid()
    from_sql = "FROM tasks t LEFT JOIN projects p ON p.id=t.project_id " + recurring_due_join
    if view == "overdue":
        filter_sql, filter_params = f"AND {effective_due_expr} < %s ", (today,)
        title = "Tareas vencidas"
        subtitle = f"Pendientes con fecha anterior a hoy ({today.strftime('%d-%m-%Y')})"
        endpoint = "dashboard_overdue"
    else:
        scope_sql, filter_params = _active_scope_sql()
        filter_sql = f"AND {scope_sql} "
        title = "Tareas pendientes activas"
        subtitle = f"Excluye {excluded_roles_label()} (incluye subcarpetas)"
        endpoint = "dashboard_pending_active"

    total_row = q1("SELECT COUNT(*) AS c " + from_sql + _OPEN_TASKS_WHERE + filter_sql, filter_params)
    total = int(total_row["c"]) if total_row else 0
    page, pages, per_page, offset = _paging(total)

    rows = q(
        f"SELECT t.id, t.title, t.location, t.notes, {effective_due_expr} AS due_date, t.due_time, t.priority, t.created_at, "
        "p.name AS project_name, p.id AS project_id, "
        "fd.name AS folder_name, fd.id AS folder_id "
        + from_sql
        + "LEFT JOIN folders fd ON fd.id=COALESCE(t.folder_id, p.folder_id) "
        + _OPEN_TASKS_WHERE
        + filter_sql
        + f"ORDER BY ({effective_due_expr} IS NULL) ASC, {effective_due_expr} ASC, (t.due_time IS NULL) ASC, t.due_time ASC, t.id DESC "
        + "LIMIT %s OFFSET %s",
        filter_params + (per_page, offset),
    )
    task_ids = [r["id"] for r in rows]

    return render_template(
        "dashboard_pending_active.html",
        title=title,
        subtitle=subtitle,
        list_endpoint=endpoint,
        rows=rows,
        tags_map=load_tags_map(task_ids) if task_ids else {},
        total=total,
        page=page,
        pages=pages,
        per_page=per_page,
    )


@app.route("/dashboard/pending-active")
def dashboard_pending_active():
    return _pending_list("active")


@app.route("/dashboard/overdue")
def dashboard_overdue():
    return _pending_list("overdue")
