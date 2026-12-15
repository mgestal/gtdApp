# Recordatorios y notificaciones

Detalle de la sección «Recordatorios y notificaciones» de [app_context.md](app_context.md).

## Recordatorios por tarea
- Rutas `/tasks/<id>/reminders…` (`gtd/views/notifications.py`), lógica en `reminders.py`.
- A hora fija (`kind=fixed`, `fixed_at_utc`) o relativos a la fecha/hora de la tarea (`kind=relative`, `offset_minutes`; `date_only_time` para tareas sin hora).
- `send_reminders.py` (cron cada 15 min) genera `reminder_deliveries` y los envía por Telegram y Web Push.

## Web Push
- `browser_push.py`, `static/push_settings.js`, `static/sw.js`; gestión y pruebas en `/admin/notifications`.
- Al activar un dispositivo se elige la duración (`PUSH_DURATIONS`: 1 día, 1 mes = 30 días, para siempre) → `push_subscriptions.expires_at_utc` (NULL = sin caducidad, migración 0002).
- Los dispositivos expirados no reciben recordatorios ni pruebas (`push_usable_sql()` / `push_expired()`); volver a activar renueva la caducidad reutilizando la suscripción del navegador.

## Avisos automáticos por etiqueta
- `gtd/role_alerts.py`, `ALERT_ROLES` = `following`, `agenda`; llamado desde `send_reminders.py` tras `run_worker`.
- Sin crear recordatorios, avisa el día de la fecha efectiva de las tareas abiertas con la etiqueta del rol (o alias):
  - con hora: 10 min antes (`TIMED_TASK_LEAD`), redondeado hacia abajo al tramo de 15 min del cron (`WORKER_INTERVAL_MINUTES`);
  - sin hora: a `app.notifications.<rol>.time` (09:00 por defecto).
- Candidatas: fecha de ayer a mañana.
- Config por rol: `enabled` (por defecto `following` sí, `agenda` no) y canales `telegram`, `browser`, `app`. Se edita en Admin → Notificaciones (`save_role_alerts`).
- Registro por (rol, tarea, momento UTC, destino `app`/`telegram`/`push:<id>`) en `role_alert_deliveries` (migración 0004): no repite, reintenta fallos durante 24 h y, si cambia la fecha, vuelve a avisar.
- La fila `app` es la entrada de la campana (`bell_items()`, leída con `read_at_utc`; `/api/notifications/read` acepta `{"alert_id": id}`).

## Centro de notificaciones (campana)
- `/api/notifications` (`gtd/views/notifications.py`) + `static/location_alerts.js`, en la cabecera.
- Incluye avisos por ubicación cuando el dispositivo está cerca de una etiqueta con ubicación (`/api/location-alerts`, `tag_locations`, `static/tag_location.js`).
- Cada entrada lleva título de la tarea, `task_date` (fecha efectiva + hora, `task_date_label()`), hora del aviso, leída/no leída, `task_id`, `completed` y `toggle_url` (`task_toggle`).
- Completar desde la campana: pinta un `form` con botón `.radio` que envían `periodic_toggle_confirm.js` + `live_update.js` (sin recargar). `submitToggle` emite en `document` el evento `gtd:task-toggled` `{taskId, completed}`; la campana actualiza `row-done` y, al completar, marca como leídas sus entradas no leídas (`markRead`).
- `POST /api/notifications/clear` (CSRF de la campana) marca `dismissed_at_utc` en las leídas (`notification_reads` y filas `app` de `role_alert_deliveries`, migración 0005) y el historial las excluye. No borra registros de envío, para que el worker no repita avisos.

Tests: `test_reminders.py`, `test_role_alerts.py`, `test_notification_center.py`, `test_location_alerts.*`, `test_push_settings.js`, `test_tag_location.js`.
