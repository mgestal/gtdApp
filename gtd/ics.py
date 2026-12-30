"""Feed iCalendar (RFC 5545) de solo lectura con las tareas pendientes con fecha."""
from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone
from typing import Any, Callable, Dict, Iterable, List, Optional
from zoneinfo import ZoneInfo

MADRID = ZoneInfo("Europe/Madrid")
TIMED_EVENT_MINUTES = 30


def _escape(text: str) -> str:
    return (text.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
            .replace("\r\n", "\\n").replace("\n", "\\n"))


def _fold(line: str) -> List[str]:
    """Parte la línea en trozos de ≤75 octetos (las continuaciones empiezan por espacio)."""
    parts, current, limit = [], "", 75
    for char in line:
        if len((current + char).encode("utf-8")) > limit:
            parts.append(current)
            current, limit = " ", 75
        current += char
    parts.append(current)
    return parts


def _as_time(value: Any) -> Optional[time]:
    if value is None or isinstance(value, time):
        return value
    if isinstance(value, timedelta):  # pymysql devuelve TIME como timedelta
        seconds = int(value.total_seconds()) % 86400
        return time(seconds // 3600, seconds % 3600 // 60)
    return None


def _utc(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def _event(task: Dict[str, Any], stamp: str, task_url: Optional[Callable[[Dict[str, Any]], str]]) -> List[str]:
    due: date = task["due_date"]
    lines = ["BEGIN:VEVENT", f"UID:task-{task['id']}@gtdapp", f"DTSTAMP:{stamp}"]
    due_time = _as_time(task.get("due_time"))
    if due_time is None:
        lines += [f"DTSTART;VALUE=DATE:{due:%Y%m%d}", f"DTEND;VALUE=DATE:{due + timedelta(days=1):%Y%m%d}"]
    else:
        start = datetime.combine(due, due_time, tzinfo=MADRID)
        lines += [f"DTSTART:{_utc(start)}", f"DTEND:{_utc(start + timedelta(minutes=TIMED_EVENT_MINUTES))}"]
    lines.append("SUMMARY:" + _escape(task.get("title") or ""))
    if task.get("notes"):
        lines.append("DESCRIPTION:" + _escape(task["notes"]))
    if task_url:
        lines.append("URL:" + task_url(task))
    lines.append("END:VEVENT")
    return lines


def _deadline_event(project: Dict[str, Any], stamp: str,
                    project_url: Optional[Callable[[Dict[str, Any]], str]]) -> List[str]:
    day: date = project["deadline"]
    lines = ["BEGIN:VEVENT", f"UID:project-{project['id']}-deadline@gtdapp", f"DTSTAMP:{stamp}",
             f"DTSTART;VALUE=DATE:{day:%Y%m%d}", f"DTEND;VALUE=DATE:{day + timedelta(days=1):%Y%m%d}",
             "SUMMARY:" + _escape(f"Fecha límite: {project.get('name') or ''}")]
    if project_url:
        lines.append("URL:" + project_url(project))
    lines.append("END:VEVENT")
    return lines


def build_ics(tasks: Iterable[Dict[str, Any]], now: datetime,
              task_url: Optional[Callable[[Dict[str, Any]], str]] = None,
              deadlines: Iterable[Dict[str, Any]] = (),
              project_url: Optional[Callable[[Dict[str, Any]], str]] = None) -> str:
    """Calendario con un evento por tarea (``due_date`` = fecha efectiva) y por fecha límite de proyecto.

    Tarea sin hora → evento de día completo; con hora (Europe/Madrid) → 30 min, en UTC.
    Fecha límite (``deadlines``: id, name, deadline) → evento de día completo.
    """
    stamp = _utc(now)
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//GTD App//Tareas//ES",
             "CALSCALE:GREGORIAN", "X-WR-CALNAME:GTD App"]
    for task in tasks:
        lines += _event(task, stamp, task_url)
    for project in deadlines:
        lines += _deadline_event(project, stamp, project_url)
    lines.append("END:VCALENDAR")
    return "".join(part + "\r\n" for line in lines for part in _fold(line))
