"""Historial de una tarea en texto legible a partir de ``task_events`` (bloque de Editar tarea).

Los eventos los escriben triggers de BD (migración 0008). Al ejecutar una periódica
se registran también el cambio de fecha (y, en la última repetición, el completado);
aquí se pliegan en el evento ``run`` para no repetir la misma acción.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any, Dict, Iterable, List, Optional

from gtd.db import q

HISTORY_LIMIT = 100
_RUN_WINDOW = timedelta(minutes=1)


def _fmt_date(value: Any) -> str:
    return datetime.strptime(str(value)[:10], "%Y-%m-%d").strftime("%d-%m-%Y")


def _as_date(value: Any) -> date:
    return datetime.strptime(str(value)[:10], "%Y-%m-%d").date()


def _location(value: Optional[str], projects: Dict[int, str], folders: Dict[int, str]) -> str:
    if not value or value == "inbox":
        return "Inbox"
    kind, _, raw_id = value.partition(":")
    try:
        ref = int(raw_id)
    except ValueError:
        return value
    if kind == "p":
        return f"proyecto «{projects[ref]}»" if ref in projects else f"proyecto #{ref} (borrado)"
    if kind == "f":
        return f"carpeta «{folders[ref]}»" if ref in folders else f"carpeta #{ref} (borrada)"
    return value


def _due_text(old: Any, new: Any) -> str:
    if old is None:
        return f"Fecha fijada: {_fmt_date(new)}"
    if new is None:
        return f"Fecha quitada (era {_fmt_date(old)})"
    days = (_as_date(new) - _as_date(old)).days
    if days > 0:
        return f"Aplazada del {_fmt_date(old)} al {_fmt_date(new)} (+{days} {'día' if days == 1 else 'días'})"
    return f"Adelantada del {_fmt_date(old)} al {_fmt_date(new)}"


def _event_text(ev: Dict[str, Any], projects: Dict[int, str], folders: Dict[int, str]) -> str:
    kind, old, new = ev["event_type"], ev.get("old_value"), ev.get("new_value")
    if kind == "created":
        return f"Creada en {_location(new, projects, folders)}"
    if kind == "moved":
        return f"Movida de {_location(old, projects, folders)} a {_location(new, projects, folders)}"
    if kind == "due_changed":
        return _due_text(old, new)
    if kind == "completed":
        return "Completada"
    if kind == "reopened":
        return "Reabierta"
    if kind == "run":
        done = f"Hecha la de {_fmt_date(old)}" if old else "Hecha"
        if new is None:
            return f"{done}; era la última repetición"
        return f"{done}; la siguiente vence el {_fmt_date(new)}"
    return f"{kind}: {old} → {new}"


def _folded_by_run(ev: Dict[str, Any], runs: List[Dict[str, Any]]) -> bool:
    """El cambio de fecha (o el completado final) que acompaña a una ejecución."""
    for run in runs:
        if abs(ev["created_at"] - run["created_at"]) > _RUN_WINDOW:
            continue
        if ev["event_type"] == "due_changed" and ev.get("new_value") == run.get("new_value"):
            return True
        if ev["event_type"] == "completed" and run.get("new_value") is None:
            return True
    return False


def describe_events(events: Iterable[Dict[str, Any]], projects: Dict[int, str],
                    folders: Dict[int, str]) -> List[Dict[str, Any]]:
    """Eventos (más recientes primero) → filas ``{at, kind, text}`` (sin BD)."""
    events = list(events)
    runs = [e for e in events if e["event_type"] == "run"]
    return [
        {"at": ev["created_at"], "kind": ev["event_type"], "text": _event_text(ev, projects, folders)}
        for ev in events
        if not (runs and ev["event_type"] in ("due_changed", "completed") and _folded_by_run(ev, runs))
    ]


def _location_ids(events: Iterable[Dict[str, Any]], prefix: str) -> List[int]:
    ids = set()
    for ev in events:
        if ev["event_type"] not in ("created", "moved"):
            continue
        for value in (ev.get("old_value"), ev.get("new_value")):
            if value and value.startswith(prefix):
                try:
                    ids.add(int(value[len(prefix):]))
                except ValueError:
                    pass
    return sorted(ids)


def _names(table: str, ids: List[int]) -> Dict[int, str]:
    if not ids:
        return {}
    ph = ",".join(["%s"] * len(ids))
    return {int(r["id"]): r["name"] for r in q(f"SELECT id, name FROM {table} WHERE id IN ({ph})", tuple(ids)) or []}


def load_task_history(task_id: int, limit: int = HISTORY_LIMIT) -> List[Dict[str, Any]]:
    events = q(
        "SELECT id, event_type, old_value, new_value, created_at FROM task_events "
        "WHERE task_id=%s ORDER BY created_at DESC, id DESC LIMIT %s",
        (task_id, limit),
    ) or []
    if not events:
        return []
    projects = _names("projects", _location_ids(events, "p:"))
    folders = _names("folders", _location_ids(events, "f:"))
    return describe_events(events, projects, folders)
