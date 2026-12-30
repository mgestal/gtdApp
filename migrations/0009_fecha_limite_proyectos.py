"""Fecha límite de los proyectos (deadline). Las tareas con fecha posterior solo generan
un aviso; no se bloquean. NULL = sin fecha límite."""


def upgrade(ctx):
    ctx.exec_sql("ALTER TABLE projects ADD COLUMN IF NOT EXISTS deadline DATE NULL DEFAULT NULL AFTER description")
