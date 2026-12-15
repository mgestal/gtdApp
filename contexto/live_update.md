# Actualización sin recargar (`static/live_update.js`)

Detalle de la sección «Frontend» de [app_context.md](app_context.md).

- API global `window.gtdLive`.
- Acciones cubiertas: completar tarea, soltar etiqueta sobre tarea, soltar en la barra lateral (tarea/proyecto/carpeta), arrastre en Kanban y en el tablero de proyecto.
- Completar: `static/periodic_toggle_confirm.js` envía el toggle por `fetch` con `X-Requested-With: fetch`; `task_toggle` responde JSON.
- Actualiza el DOM: clase `row-done`, etiquetas en los contenedores `[data-task-tags="<id>"]` (`data-tag-style="pill"` en el tablero), contadores `[data-sidebar-count]` y nodos del árbol lateral.
- `window.GTD_VIEW_SCOPE` (desde `view_scope` en `home`, `folder_detail`, `project_detail`): ubicaciones que muestra la vista; si una tarea/proyecto se mueve fuera, su fila se quita. `null` = la vista no filtra por ubicación.
- Las respuestas JSON incluyen `counts` (`inject_sidebar_counts`).
- Se recarga (`gtdLive.reload()`, conserva el scroll de la página y de la barra lateral) solo si:
  - `task_toggle` devuelve `reload: true` (periódica o promoción de NextAction);
  - la página tiene una tabla aparte de completadas marcada con `data-completed-section` (`project_detail`, `folder_detail`, `today`: la tarea cambia de tabla). Toda card aparte de completadas debe llevar la marca (`CompletedSectionMarkerTests`);
  - el Kanban no puede reproducir el resultado (varias cards, subgrupo inexistente).
- **Al añadir una vista con filas de tareas**: marcar el contenedor de etiquetas con `data-task-tags="{{ t.id }}"` y usar el formulario estándar a `task_toggle`.

Tests: `tests/test_live_update.js`, `tests/test_live_update.py`.
