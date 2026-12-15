# Procesar Inbox (`/inbox/process`)

Detalle de la sección 4.8 de [app_context.md](app_context.md).

**Ubicación**: `gtd/views/inbox.py` (`inbox_process`, `inbox_process_action`, `api_inbox_create_destination`, `_convert_inbox_task_to_project`); `templates/inbox_process.html`.

- Muestra la tarea más antigua del Inbox sin completar; se puede corregir el título antes de decidir.
- Destino en dos desplegables: `#ipDestType` (carpeta, por defecto / proyecto) y `#ipDestItem`, que el JS rellena con «Sin destino» más las opciones del tipo elegido y envía como `destination=folder:<id>|project:<id>`. También fecha.
- Botón «＋» junto al destino: ventana `#ipNewDestDialog` (tipo, nombre y carpeta padre / carpeta del proyecto, opcional) que llama a `POST /api/inbox/destinations` (`{type: folder|project, name, parent_id}` → `{ok, type, value: "folder:<id>"|"project:<id>", label}`). Nombre vacío, tipo o carpeta inválidos, carpeta duplicada en el mismo padre o proyecto activo con ese nombre → 400. Lo creado queda seleccionado sin recargar.
- Acciones (`POST /inbox/process/<id>`, campo `action`) y atajos:
  `h` hecho (<2 min) · `n` añadir @NextAction · `d` delegar (@EnEspera) · `p` programar (fecha) · `m` mover al destino · `a` carpeta Sometime · `j` convertir en proyecto · `b` papelera · `s` saltar.
- NextAction/Delegar/Programar mueven también al destino si se indica; si no, la tarea sigue en el Inbox y se marca como saltada.
- Saltadas en `session["inbox_process_skip"]`; `?restart=1` las reinicia.
- Completar usa `complete_nonrecurring_task()` (el mismo helper que `/tasks/<id>/toggle` y la API de la extensión) o `complete_recurring_task_run()` si es periódica.
- Acceso: botón «▶ Procesar Inbox» en `/` y tecla global `e`. La página captura sus atajos antes que los globales con un listener en `window` en fase de captura.

## Convertir en proyecto
- `action=project` → `_convert_inbox_task_to_project()`: proyecto con el título (editado) de la tarea y sus notas como descripción, en la carpeta destino o sin carpeta. Destino de tipo proyecto → error; proyecto activo con ese nombre → error.
- Textarea `steps` con `parse_subtask_lines()` (una línea por paso, fecha final opcional; fecha inválida → no se crea nada): cada paso es una tarea del proyecto, la primera con la etiqueta del rol `next_action`, y la original va a la papelera. Sin pasos, la tarea original se mueve al proyecto con `next_action`.
- También desde Editar tarea: `POST /tasks/<id>/convert_to_project` (`task_convert_to_project()` en `gtd/views/tasks.py`, reutiliza el helper), campos `name`, `folder_id` (opcional) y `steps`. Solo tareas abiertas (completada → error, en papelera → 404). Éxito → detalle del proyecto; error → vuelve a la edición con `next`.

Tests: `test_inbox_process_destination.py`, `test_inbox_destination_create.py`, `test_inbox_process_project.py`, `test_task_convert_to_project.py`.
