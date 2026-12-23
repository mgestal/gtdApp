"""Registro de eventos de tareas (task_events) con triggers de BD.

Capturan todas las vías de escritura (web, importadores, Calendar, bot de Telegram):

- ``created``: alta de la tarea (new_value = ubicación).
- ``moved``: cambio de ubicación ``inbox`` | ``p:<proyecto>`` | ``f:<carpeta>`` (old → new).
- ``due_changed``: cambio de ``due_date`` (old → new); aplazamiento si la nueva es posterior.
- ``completed`` / ``reopened``: ``completed_at`` pasa a tener valor / vuelve a NULL.
- ``run``: ejecución de una periódica (old = previous_due_date, new = next_due_date).

Las acciones de las claves foráneas (p. ej. SET NULL al borrar un proyecto) no disparan triggers.
Los eventos se borran con su tarea (ON DELETE CASCADE).
"""

TABLE_SQL = """
CREATE TABLE IF NOT EXISTS task_events (
  id BIGINT NOT NULL AUTO_INCREMENT PRIMARY KEY,
  task_id INT NOT NULL,
  event_type VARCHAR(20) NOT NULL,
  old_value VARCHAR(64) NULL DEFAULT NULL,
  new_value VARCHAR(64) NULL DEFAULT NULL,
  created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  KEY idx_task_events_task (task_id, created_at),
  KEY idx_task_events_type (event_type, created_at),
  CONSTRAINT fk_task_events_task FOREIGN KEY (task_id) REFERENCES tasks(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
"""


def _location(row):
    return (f"CASE WHEN {row}.project_id IS NOT NULL THEN CONCAT('p:', {row}.project_id) "
            f"WHEN {row}.folder_id IS NOT NULL THEN CONCAT('f:', {row}.folder_id) ELSE 'inbox' END")


TRIGGERS = {
    "trg_task_events_tasks_ai": f"""
CREATE TRIGGER trg_task_events_tasks_ai AFTER INSERT ON tasks FOR EACH ROW
BEGIN
  INSERT INTO task_events (task_id, event_type, new_value) VALUES (NEW.id, 'created', {_location('NEW')});
END""",
    "trg_task_events_tasks_au": f"""
CREATE TRIGGER trg_task_events_tasks_au AFTER UPDATE ON tasks FOR EACH ROW
BEGIN
  DECLARE old_loc VARCHAR(32);
  DECLARE new_loc VARCHAR(32);
  SET old_loc = {_location('OLD')};
  SET new_loc = {_location('NEW')};
  IF NOT (old_loc <=> new_loc) THEN
    INSERT INTO task_events (task_id, event_type, old_value, new_value) VALUES (NEW.id, 'moved', old_loc, new_loc);
  END IF;
  IF NOT (OLD.due_date <=> NEW.due_date) THEN
    INSERT INTO task_events (task_id, event_type, old_value, new_value)
    VALUES (NEW.id, 'due_changed', OLD.due_date, NEW.due_date);
  END IF;
  IF OLD.completed_at IS NULL AND NEW.completed_at IS NOT NULL THEN
    INSERT INTO task_events (task_id, event_type, new_value) VALUES (NEW.id, 'completed', NEW.completed_at);
  ELSEIF OLD.completed_at IS NOT NULL AND NEW.completed_at IS NULL THEN
    INSERT INTO task_events (task_id, event_type, old_value) VALUES (NEW.id, 'reopened', OLD.completed_at);
  END IF;
END""",
    "trg_task_events_runs_ai": """
CREATE TRIGGER trg_task_events_runs_ai AFTER INSERT ON recurring_task_runs FOR EACH ROW
BEGIN
  INSERT INTO task_events (task_id, event_type, old_value, new_value)
  VALUES (NEW.task_id, 'run', NEW.previous_due_date, NEW.next_due_date);
END""",
}


def upgrade(ctx):
    ctx.exec_sql(TABLE_SQL)
    for name, sql in TRIGGERS.items():
        ctx.exec_sql(f"DROP TRIGGER IF EXISTS {name}")
        ctx.exec_sql(sql)
