# Arquitectura de GTDApp

> Este diagrama muestra cómo los componentes de GTDApp intercambian datos.

Consulta el [Blueprint](programming.blueprint.md) para el contexto técnico.

## Componentes del sistema

```mermaid
flowchart LR
  B["Navegador / PWA"] -->|"HTTPS + sesión"| W["Apache + mod_wsgi"]
  X["Extensión Chrome / cliente ICS"] -->|"HTTPS + API Token"| W
  W --> F["Flask: app.py + gtd/views"]
  F -->|"SQL (PyMySQL)"| D[("MySQL / MariaDB")]
  F -->|"config.json"| I[("instance/")]
  T["Bot Telegram"] -->|"SQL"| D
  R["send_reminders.py (cron)"] -->|"SQL"| D
  R -->|"Bot API"| TG["Telegram"]
  R -->|"Web Push"| B
  C["calendar_import.py (systemd)"] <-->|"Calendar API"| G["Google"]
  C -->|"SQL"| D
  F -->|"Gmail API (OAuth2)"| G
  K["backup_app.sh (cron)"] -->|"mysqldump"| D
```

## Petición web

1. `auth.py` comprueba el login. `gtd/hooks.py` aplica las migraciones pendientes en la primera petición del proceso.
2. La vista de `gtd/views/` lee y escribe con `q`, `q1` y `exec_sql`, y confirma con `commit()`.
3. Jinja2 dibuja la plantilla. `inject_common` añade los roles GTD y los badges. `live_update.js` actualiza el DOM sin recargar.

## Recordatorio

1. `send_reminders.py` busca los recordatorios y avisos por etiqueta que tocan.
2. Envía cada uno por Telegram o Web Push y guarda el resultado en `reminder_deliveries` o `role_alert_deliveries`.
3. La campana de la web lee esas tablas.

## Sincronización con Google Calendar

1. Un cambio local marca la tarea como `pending` en `calendar_sync_state`.
2. `calendar_import.py` envía el cambio y recibe los eventos remotos (push o sync manual).
3. Si las dos partes cambiaron, la tarea pasa a `conflict` y se resuelve en `/calendar/conflicts`.
