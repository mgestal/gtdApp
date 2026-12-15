"""Fecha de inicio de las tareas (start_date): antes de ella la tarea se muestra atenuada
con «empieza el dd-mm». NULL = sin fecha de inicio."""


def upgrade(ctx):
    ctx.exec_sql("ALTER TABLE tasks ADD COLUMN IF NOT EXISTS start_date DATE NULL DEFAULT NULL AFTER due_time")
    ctx.exec_sql("CREATE INDEX IF NOT EXISTS idx_tasks_start_date ON tasks (start_date)")
