"""Fecha límite de proyecto: textos y avisos para tareas con fecha posterior.

La fecha límite no bloquea nada: solo avisa al guardar y marca la tarea con ⚠.
Se compara siempre con la fecha efectiva de la tarea (en las periódicas, su próxima fecha).
"""
from __future__ import annotations

from datetime import date
from typing import Any, Dict, Optional

from gtd.db import q, q1
from gtd.recurrence import recurring_effective_due_sql


def deadline_label(deadline: Optional[date], today: date) -> str:
    """«quedan N días», «vence hoy» o «vencida hace N días» ("" sin fecha límite)."""
    if not deadline:
        return ""
    days = (deadline - today).days
    if days == 0:
        return "vence hoy"
    if days > 0:
        return "queda 1 día" if days == 1 else f"quedan {days} días"
    days = -days
    return f"vencida hace {days} día" + ("" if days == 1 else "s")


def deadline_warning(task_id: int) -> Optional[str]:
    """Aviso si la fecha efectiva de la tarea es posterior a la fecha límite de su proyecto."""
    recurring_due_join, effective_due_expr = recurring_effective_due_sql("t")
    row = q1(
        f"SELECT {effective_due_expr} AS due_date, p.deadline, p.name AS project_name "
        f"FROM tasks t {recurring_due_join}"
        "JOIN projects p ON p.id=t.project_id "
        "WHERE t.id=%s",
        (task_id,),
    )
    if not row or not row.get("due_date") or not row.get("deadline"):
        return None
    if row["due_date"] <= row["deadline"]:
        return None
    return (f"La fecha {row['due_date']:%d-%m-%Y} es posterior a la fecha límite del proyecto "
            f"«{row['project_name']}» ({row['deadline']:%d-%m-%Y}).")


def tasks_past_deadline() -> Dict[int, Any]:
    """{task_id: fecha límite} de las tareas abiertas con fecha efectiva posterior a la de su proyecto."""
    recurring_due_join, effective_due_expr = recurring_effective_due_sql("t")
    rows = q(
        f"SELECT t.id, p.deadline FROM tasks t {recurring_due_join}"
        "JOIN projects p ON p.id=t.project_id "
        "WHERE p.deadline IS NOT NULL AND t.completed_at IS NULL AND t.deleted_at IS NULL "
        f"AND ({effective_due_expr}) > p.deadline"
    ) or []
    return {row["id"]: row["deadline"] for row in rows}


def project_tasks_after(project_id: int, deadline: date) -> int:
    """Número de tareas abiertas del proyecto con fecha efectiva posterior a ``deadline``."""
    recurring_due_join, effective_due_expr = recurring_effective_due_sql("t")
    row = q1(
        f"SELECT COUNT(*) AS c FROM tasks t {recurring_due_join}"
        "WHERE t.project_id=%s AND t.completed_at IS NULL AND t.deleted_at IS NULL "
        f"AND ({effective_due_expr}) > %s",
        (project_id, deadline),
    )
    return int((row or {}).get("c") or 0)
