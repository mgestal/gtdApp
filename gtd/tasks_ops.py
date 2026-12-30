"""Operaciones sobre tareas reutilizadas por varias rutas (completar, etc.)."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, Optional, Tuple
from zoneinfo import ZoneInfo

import reminders
from gtd.config import cfg_bool
from gtd.db import exec_sql, q, q1
from gtd.roles import role_tag, role_tag_id, task_has_role_tag
from gtd.kanban_board import _project_board_status_for_task
from gtd.recurrence import effective_recurrence_base_due, recurring_effective_due_sql
from gtd.common import next_project_task_sort_order

MADRID = ZoneInfo("Europe/Madrid")


def complete_nonrecurring_task(task_id: int, task: Dict[str, Any], now: datetime) -> bool:
    """Marca como hecha una tarea no recurrente.

    Si tenía la etiqueta del rol `next_action`, se le quita y (si la promoción está
    activa, global o por proyecto) se etiqueta la siguiente tarea activa del proyecto.
    Devuelve True si se promocionó otra tarea a NextAction. No hace commit.
    """
    next_tag_name = role_tag("next_action")
    has_nextaction = task_has_role_tag(task_id, "next_action")

    # Quitar la NextAction antes de completar (en cualquier variante de mayúsculas/minúsculas)
    if has_nextaction:
        exec_sql(
            "DELETE tt FROM task_tags tt "
            "JOIN tags tg ON tg.id=tt.tag_id "
            "WHERE tt.task_id=%s AND LOWER(tg.name)=LOWER(%s)",
            (task_id, next_tag_name),
        )

    exec_sql("UPDATE tasks SET completed_at=%s WHERE id=%s", (now, task_id))
    _project_board_status_for_task(task_id, task.get("project_id"), "done")

    if not (has_nextaction and task.get("project_id")):
        return False

    promote_nextaction = cfg_bool(["app", "behavior", "promote_nextaction_on_complete"], default=True)
    # Override a nivel de proyecto (si está definido) tiene prioridad sobre el global
    proj_promo = q1("SELECT auto_promote_nextaction FROM projects WHERE id=%s", (task["project_id"],))
    if proj_promo and proj_promo.get("auto_promote_nextaction") is not None:
        promote_nextaction = bool(proj_promo["auto_promote_nextaction"])
    if not promote_nextaction:
        return False

    next_task = q1(
        "SELECT id "
        "FROM tasks "
        "WHERE project_id=%s "
        "AND archived=0 "
        "AND completed_at IS NULL "
        "AND id<>%s "
        "ORDER BY (sort_order IS NULL) ASC, sort_order ASC, (due_date IS NULL) ASC, due_date ASC, id ASC "
        "LIMIT 1",
        (task["project_id"], task_id),
    )
    if next_task and not task_has_role_tag(int(next_task["id"]), "next_action"):
        exec_sql(
            "INSERT IGNORE INTO task_tags(task_id, tag_id) VALUES(%s,%s)",
            (next_task["id"], role_tag_id("next_action")),
        )
        return True
    return False


def duplicate_task(task_id: int, now_utc: datetime,
                   target: Optional[Tuple[str, int]] = None) -> Optional[int]:
    """Crea una copia abierta de la tarea y devuelve su id (None si no existe o está en la papelera).

    Copia título, notas, ubicación, fechas (la periódica, con su fecha efectiva), hora, inicio,
    prioridad, recurrencia, etiquetas, subtareas (sin completar) y los recordatorios que aún
    no han llegado (uno pasado se enviaría en el acto). ``target`` = ("folder"|"project", id);
    sin él, la copia queda en la misma carpeta o proyecto. No hace commit.
    """
    recurring_due_join, _ = recurring_effective_due_sql("t")
    task = q1(
        "SELECT t.id, t.title, t.notes, t.location, t.due_date, t.due_time, t.start_date, "
        "t.recurrence_rule, t.max_occurrences, t.priority, t.project_id, t.folder_id, "
        "rr.last_next_due_date "
        f"FROM tasks t {recurring_due_join}"
        "WHERE t.id=%s AND t.deleted_at IS NULL",
        (task_id,),
    )
    if not task:
        return None

    project_id, folder_id = task.get("project_id"), task.get("folder_id")
    if target:
        kind, target_id = target
        project_id, folder_id = (target_id, None) if kind == "project" else (None, target_id)
    due_date = effective_recurrence_base_due(task) if task.get("recurrence_rule") else task.get("due_date")

    new_id = exec_sql(
        "INSERT INTO tasks(title, notes, location, due_date, due_time, start_date, recurrence_rule, "
        "max_occurrences, priority, project_id, folder_id, sort_order) "
        "VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",
        (task["title"], task.get("notes"), task.get("location"), due_date, task.get("due_time"),
         task.get("start_date"), task.get("recurrence_rule"), task.get("max_occurrences"),
         task.get("priority"), project_id, folder_id,
         next_project_task_sort_order(project_id) if project_id else None),
    )

    for row in q("SELECT tag_id FROM task_tags WHERE task_id=%s ORDER BY tag_id", (task_id,)) or []:
        exec_sql("INSERT INTO task_tags(task_id, tag_id) VALUES(%s,%s)", (new_id, row["tag_id"]))

    for sub in q("SELECT title, description, due_date FROM subtasks WHERE task_id=%s ORDER BY id",
                 (task_id,)) or []:
        exec_sql("INSERT INTO subtasks(task_id, title, description, due_date) VALUES(%s,%s,%s,%s)",
                 (new_id, sub["title"], sub.get("description"), sub.get("due_date")))

    for rem in q("SELECT kind, fixed_at_utc, offset_minutes, date_only_time, send_telegram, send_browser "
                 "FROM task_reminders WHERE task_id=%s ORDER BY id", (task_id,)) or []:
        try:
            when = reminders.scheduled_at(dict(rem, due_date=due_date, due_time=task.get("due_time")), MADRID)
        except ValueError:
            continue
        if when is None or when <= now_utc:
            continue
        exec_sql(
            "INSERT INTO task_reminders(task_id, kind, fixed_at_utc, offset_minutes, date_only_time, "
            "created_at_utc, send_telegram, send_browser) VALUES(%s,%s,%s,%s,%s,%s,%s,%s)",
            (new_id, rem["kind"], rem.get("fixed_at_utc"), rem.get("offset_minutes"),
             rem.get("date_only_time"), now_utc, rem.get("send_telegram", 1), rem.get("send_browser", 0)),
        )
    return new_id
