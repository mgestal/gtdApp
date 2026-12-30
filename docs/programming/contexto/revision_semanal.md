# Revisión semanal (`/review`)

Detalle de la sección 4.5 de [app_context.md](app_context.md).

**Ubicación**: `gtd/views/review.py`, `gtd/weekly_review.py`, `templates/review.html`.

## Bloques
1. **Inbox** – procesar entradas
2. **NextActions** – revisar acciones siguientes
3. **Agenda futuros** – próximos 7 días + @EnSeguimiento 15 días
4. **Agenda pasados** – tareas `@agenda` vencidas
5. **EnEspera** – tareas etiquetadas + proyectos en la carpeta EnEspera
6. **Proyectos** – activos (excluye las carpetas de `NON_ACTIVE_PROJECT_FOLDER_ROLES`)
7. **Checklists** – proyectos en la carpeta Checklists
8. **Resumen** – contadores por bloque

Las etiquetas de rol se filtran con `role_tag_filter()` (canónico + alias, vía `EXISTS` para no duplicar tareas con varios alias); la existencia del bloque, con `role_tag_exists()`.

## Estado (tabla `weekly_reviews`, migración 0003)
- Cada card de bloque lleva una casilla antes del número (`BLOCK_KEYS`; las dos cards de los bloques 3 y 7 comparten clave). Marcar la primera crea una revisión en curso (`finished_at IS NULL`). Solo hay una abierta a la vez; las marcas se guardan en `checked_blocks` (claves separadas por comas).
- `POST /review/blocks/<clave>` (JSON `{"checked": bool}`) marca/desmarca; `POST /review/finish` cierra la revisión (las cerradas son el historial).
- A la derecha de las pestañas: última revisión terminada («hace X días»), progreso de la actual y botón «Terminar revisión».

## Avisos del bloque 6
- **Proyectos sin NextAction** (`projects_without_next_action()`): proyectos activos con tareas pendientes y ninguna con la etiqueta del rol `next_action` (o alias).
- **Proyectos estancados** (`stalled_projects()`): proyectos activos con tareas pendientes cuya última actividad (`GREATEST` de `p.created_at` y `MAX` de `created_at`/`completed_at`/`last_completed_at` de sus tareas no borradas, archivadas incluidas) es anterior a N días. N = `stalled_project_days()` → `app.review.stalled_project_days` (14 por defecto, 1–365), editable en Admin → panel `review` (`save_review_settings`).
- **Proyectos con fecha límite** (`projects_deadline_alerts()`): activos con `deadline` vencida o en los próximos `DEADLINE_ALERT_DAYS` (7) días, con `days_left` y tareas pendientes.
- Los proyectos con aviso (sin NextAction, estancados, sin acciones, fecha límite) no se repiten en «Proyectos activos» (`projects_without_issues`).

Tests: `test_weekly_review.py`, `test_role_aliases.py`.
