# Subtareas (`subtasks.py`)

Detalle de la sección 4.1 de [app_context.md](app_context.md). Rutas registradas desde `gtd/common.py`.

- Solo título, fecha y descripción (tabla `subtasks`).
- `subtask_add` acepta varias líneas en `title` (una subtarea por línea, vía `parse_subtask_lines()`): quita viñetas y admite fecha final (`15-12`, `dd/mm/aaaa`, `hoy`, `mañana` sin `*`; cualquier token de entrada rápida con `*`). La `due_date` del formulario es el valor por defecto; la descripción solo se aplica con una línea. Fecha inválida → no se crea ninguna.
- `completed_at` (datetime Europe/Madrid naive) se rellena al marcarla y se muestra como `✓ dd-mm-aaaa hh:mm` (`.subtask-done-at`) en las subtareas desplegadas de home, next, proximo, project_detail y folder_detail, y como «Realizada: …» en task_edit.
- El abrir/cerrar del desplegable (`toggleSubtasks(id)` y botones `.js-subtasks-toggle[data-task-id]`) está solo en `static/subtasks_toggle.js` (cargado en `base.html`): guarda los ids abiertos en `sessionStorage['gtd.openSubtasks']` y los restaura al cargar. **No redefinir `toggleSubtasks` en plantillas.**

Tests: `test_subtasks_bulk.py`, `test_subtasks_toggle.js`.
