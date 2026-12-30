# GTD App - Documentación de Contexto para LLM

Visión general de GTD App para que un LLM entienda su estructura, reglas de negocio y dónde está el código sin analizarlo entero. Las secciones largas tienen documento propio en esta carpeta (`docs/programming/contexto/`):

| Documento | Contenido |
|-----------|-----------|
| [notificaciones.md](notificaciones.md) | Recordatorios, Web Push, avisos por etiqueta, campana |
| [live_update.md](live_update.md) | Actualización del DOM sin recargar (`gtdLive`) |
| [procesar_inbox.md](procesar_inbox.md) | Procesar Inbox y convertir tarea en proyecto |
| [revision_semanal.md](revision_semanal.md) | Bloques, estado y avisos de la revisión semanal |
| [subtareas.md](subtareas.md) | Subtareas, alta en bloque y desplegables |

---

## 0. Reglas que no se pueden romper

1. **Roles GTD**: nunca escribir nombres como `"NextAction"`, `"EnEspera"` o `"Sometime"` en el código; usar los helpers de `gtd/roles.py` (§7).
2. **SQL**: siempre parámetros `%s` (pymysql), nunca f-strings con datos del usuario.
3. **Base de datos real**: contra la BD configurada, solo lecturas; nada de INSERT/UPDATE/DELETE ni `migrate.py up` sin confirmación.
4. **Esquema**: cambios solo con migraciones (`migrate.py new`), idempotentes (`IF NOT EXISTS`), porque el DDL de MySQL hace commit implícito.
5. **Tests**: parchear la BD con `tests.support.patch_all(...)`, no con `patch.object(gtd.db, ...)`. Los tests HTTP desactivan el login (`patch.object(auth, "get_auth_cfg", return_value={})`).
6. **Horas**: en plantillas `{{ t.due_time|hhmm }}`; nunca `(x|string)[:5]` (pymysql devuelve `timedelta` sin ceros).
7. **Estáticos**: al cambiar un `.js`/`.css` de `static/`, subir su `v=` en la plantilla que lo carga; el service worker cachea por URL completa.
8. **Completadas**: contarlas con `completion_events_sql()` / `aggregate_completions()`; **no** con `last_completed_at` (solo guarda la última ejecución de una periódica).
9. **Fechas de tareas**: usar la fecha efectiva (`recurring_effective_due_sql()`) al comparar con hoy, no `due_date` a secas. Hoy = `_today_madrid()`.
10. **Capas**: un módulo de `gtd/` solo importa de los anteriores (orden en `gtd/__init__.py`); las vistas no se importan entre sí.
11. **Subtareas**: no redefinir `toggleSubtasks` en plantillas (vive en `static/subtasks_toggle.js`).
12. **Filas de tareas**: junto al título, `{{ reminder_badge(t.id) }}{{ start_badge(t.id) }}{{ deadline_badge(t.id) }}{{ stopped_periodic_badge(t.id) }}{{ holiday_badge(t.id) }}` (lo comprueban `tests/test_start_date.py`, `tests/test_project_deadline.py` y `tests/test_stopped_periodic.py`).
13. **Tests con `test_client`**: parchear `ensure_schema_updates` y `maybe_run_calendar_autosync` (y `q`/`q1`); si no, el `before_request` intenta migrar la BD real.

---

## 0.1 Glosario (GTD → código)

| Término | Significado en el código |
|---------|--------------------------|
| **Inbox** | Tarea sin `project_id` ni `folder_id` (no borrada ni archivada) |
| **Puntual / periódica** | Periódica = `recurrence_rule` no vacía; puntual = el resto |
| **Fecha efectiva** | Para periódicas, `MAX(next_due_date)` de `recurring_task_runs` si es posterior a `due_date`; si no, `due_date` (`recurring_effective_due_sql()` en `gtd/recurrence.py`) |
| **Ejecución** | Fila de `recurring_task_runs`: completar una periódica crea una y avanza su fecha; no rellena `completed_at` salvo en el cierre final (`max_occurrences`) |
| **Evento de cierre** | Puntual completada o ejecución de periódica (`completion_events_sql()`) |
| **Rol** | Función GTD de una etiqueta o carpeta (`next_action`, `waiting`, `someday`…), configurable en Admin |
| **Canónico / alias** | Primer nombre de un rol (el que se crea/asigna) / nombres adicionales que también se reconocen |
| **Proyecto activo** | No archivado ni borrado y fuera de las carpetas de `NON_ACTIVE_PROJECT_FOLDER_ROLES` (Agenda, Rutinas, Seguimiento, ADTV…) |
| **Proyecto estancado** | Activo, con pendientes y sin actividad en N días (`stalled_projects()`) |
| **Vencida** | Pendiente con fecha efectiva < hoy |
| **Fecha de inicio** | `start_date`: antes de ella la tarea es «no empezada»; se muestra atenuada con «empieza el dd-mm» en todas las vistas (no se oculta) |
| **Fecha límite de proyecto** | `projects.deadline`: no bloquea; la tarea abierta con fecha efectiva posterior avisa al guardar (flash `warning`) y lleva «⚠ límite dd-mm-aaaa» (`gtd/deadlines.py`) |
| **Archivada / en papelera** | `archived=1` / `deleted_at` no nulo (borrar también pone `archived=1` y guarda el valor anterior en `deleted_prev_archived`) |
| **Subcard** | Agrupación del Kanban global por carpeta raíz o etiqueta |

---

## 1. Visión General

**GTD App** es una aplicación web de gestión de tareas basada en **Getting Things Done (GTD)**, con **Flask** (Python) y **MySQL/MariaDB**.

### Stack Tecnológico
- **Backend**: Flask (Python 3.10+)
- **Base de datos**: MySQL/MariaDB (InnoDB)
- **Frontend**: Jinja2 + JavaScript vanilla (ES6+)
- **Autenticación**: login propio con contraseña + TOTP (`auth.py`, usuario único), contraseña admin (`GTD_ADMIN_PASSWORD`), API Tokens (extensión). OAuth2 solo para Google Gmail/Calendar
- **Despliegue**: Docker + Apache (mod_wsgi, `wsgi.py`) · PWA (`/manifest.webmanifest`, `/sw.js`)
- **Integraciones**: Google Gmail, Google Calendar, Telegram Bot, Web Push, extensión Chrome

---

## 2. Estructura de Directorios

```
/var/www/gtdApp/
├── app.py                      # Punto de entrada: importa gtd.core.app y registra hooks/context/vistas
├── wsgi.py                     # Entrada mod_wsgi (`touch wsgi.py` recarga la app)
├── gtd/                        # Código de la app, por capas:
│   ├── config.py               #   config.json, DEFAULT_CONFIG, cfg_int/cfg_bool, BASE_DIR
│   ├── holidays.py             #   festivos: caché de Nager.Date + fechas manuales (sin BD)
│   ├── utils.py                #   utilidades puras (fechas, paginación, safe_next_url, normalize_*, format_hhmm, nth_weekday_of_month)
│   ├── ics.py                  #   feed iCalendar (build_ics), sin BD
│   ├── deadlines.py            #   fecha límite de proyecto: deadline_label, deadline_warning, tasks_past_deadline
│   ├── core.py                 #   objeto Flask `app` + filtro Jinja linkify_title
│   ├── db.py                   #   get_db_conn, db, q, q1, exec_sql, commit, rollback
│   ├── schema.py               #   runner de migraciones versionadas
│   ├── lookups.py              #   get_or_create_tag, find_project_by_name_active…
│   ├── roles.py                #   helpers de roles GTD (role_tag, role_folder_*)
│   ├── quick_entry.py          #   parser de entrada rápida (parse_quick_entry)
│   ├── filter_expr.py          #   filtros guardados → SQL
│   ├── kanban_board.py         #   lógica Kanban global y tableros de proyecto
│   ├── recurrence.py           #   RRULE, tareas periódicas, fecha efectiva
│   ├── gmail.py / calendar_sync.py  # integración Google
│   ├── role_alerts.py          #   avisos automáticos por etiqueta (EnSeguimiento, Agenda)
│   ├── common.py               #   árbol de carpetas, load_tags_map, subdb, admin_required
│   ├── backups.py, tasks_ops.py
│   ├── weekly_review.py        #   estado de la revisión semanal (bloques, fin, avisos)
│   ├── context.py              #   context processors de plantillas
│   ├── hooks.py                #   login, before_request, PWA, errores
│   └── views/                  #   rutas, un módulo por área (ver §5)
├── migrations/                 # Migraciones NNNN_descripcion.py (upgrade(ctx)), ver §3.3
├── migrate.py                  # CLI: status | up | new "descripción"
├── gtd_roles.py                # Roles GTD: etiquetas/carpetas especiales configurables
├── auth.py                     # Login contraseña + TOTP (before_request global)
├── manage_auth.py              # CLI: setup/password/totp/enable/disable/unlock del login
├── reminders.py                # Recordatorios de tareas (esquema + worker de envío)
├── send_reminders.py           # Cron cada 15 min: recordatorios + avisos por etiqueta + caché de festivos
├── browser_push.py             # Web Push (VAPID, suscripciones, envíos)
├── calendar_import.py          # Sincronización con Google Calendar
├── gmail_import.py             # Importación desde Gmail
├── telegram_gtdAppbot.py       # Bot de Telegram (propiedad de root)
├── subtasks.py                 # Rutas y helpers de subtareas
├── requirements.txt
├── tests/                      # unittest (+ JS con node); support.py → patch_all
├── sql/esquema.sql             # Esquema completo para instalaciones nuevas (incluye y marca todas las migraciones)
├── templates/                  # Plantillas Jinja2 (~45)
│   ├── base.html               # Layout; pasa datos al JS en window.GTD_CONFIG
│   ├── home.html               # Inbox
│   ├── inbox_process.html      # Procesar Inbox
│   ├── today.html, week.html, proximo.html, next.html, calendar.html
│   ├── project_detail.html     # Detalle de proyecto + tablero
│   ├── folder_detail.html, tag_detail.html, filter_detail.html
│   ├── kanban.html, review.html, dashboard*.html, search.html
│   ├── task_edit.html, project_edit.html, tag_edit.html, filter_edit.html
│   ├── archive.html, trash.html, periodic_history.html, task_periodic_history.html
│   ├── admin.html, admin_notifications.html, execute_sql.html, calendar_sync.html, calendar_conflicts.html
│   ├── auth_login.html, error.html, pwa_launch.html
│   ├── manual/                 # Manual de usuario integrado
│   └── partials/               # folder_node.html, postpone_btn.html
├── static/
│   ├── style.css               # Estilos principales
│   ├── base_dialogs.js         # Diálogos de nueva tarea y cierre de sesión
│   ├── sidebar.js              # Barra lateral: árbol, pestañas, orden, tipos de etiqueta, abrir/cerrar
│   ├── drag_drop.js            # Arrastrar y soltar (window.gtdDnd: payloadFromTransfer, targetAccepts)
│   ├── shortcuts.js            # Atajos globales de teclado
│   ├── pwa.js                  # Registro del service worker
│   ├── live_update.js          # Actualización sin recargar (window.gtdLive)
│   ├── periodic_toggle_confirm.js # Envío del toggle por fetch (+ confirmación en periódicas)
│   ├── subtasks_toggle.js      # Abrir/cerrar subtareas (sessionStorage)
│   ├── audio.js                # Dictado por voz
│   ├── postpone.js             # Posponer tareas
│   ├── tag_autocomplete.js     # Autocompletado etiquetas/proyectos/carpetas
│   ├── push_settings.js        # Alta/baja de Web Push
│   ├── location_alerts.js      # Campana + avisos por ubicación
│   ├── tag_location.js         # Ubicación (lat/lon/radio) de una etiqueta
│   ├── sw.js                   # Service worker (PWA + push)
│   ├── offline.html            # Página sin conexión de la PWA
│   ├── emojis.txt
│   └── icons/
├── instance/                   # Configuración runtime (no versionada)
│   ├── config.json             # Config principal (incluye "auth" y "gtd_roles")
│   ├── .vapid-private.pem      # Clave VAPID
│   ├── gmail_credentials.json, gmail_token.json
│   └── telegram_chat.json
├── chrome_extension/
├── backups/
└── webconfig/                  # Config Apache
```

---

## 3. Modelo de Datos

### 3.1 Tabla `tasks`

| Grupo | Columnas | Notas |
|-------|----------|-------|
| Identidad | `id`, `title`, `notes`, `location` | `title`+`notes` con índice FULLTEXT; `location` texto libre |
| Ubicación GTD | `project_id`, `folder_id` | Ambos NULL = Inbox |
| Fechas | `due_date`, `due_time`, `start_date`, `created_at` | `due_time` es TIME → `timedelta` en Python; `start_date` (migración 0006) solo atenúa la tarea hasta ese día |
| Cierre | `completed_at`, `last_completed_at` | `last_completed_at`: última ejecución de una periódica (no sirve para contar) |
| Recurrencia | `recurrence_rule`, `max_occurrences` | RRULE; al llegar a `max_occurrences` se rellena `completed_at` |
| Orden y prioridad | `priority`, `sort_order` | Prioridad 1=Alta, 2=Media, 3=Baja, NULL=sin prioridad |
| Kanban | `kanban_status` (global), `project_board_status`, `project_board_order` (tablero de proyecto) | |
| Archivo/papelera | `archived`, `archived_at`, `deleted_at`, `deleted_prev_archived` | Borrar = `deleted_at` + `archived=1`; restaurar recupera el `archived` previo |
| Google Calendar | `google_calendar_id`, `google_event_id`, `google_event_etag`, `calendar_sync_state` (`none`/`synced`/`conflict`/`pending`), `calendar_sync_error`, `calendar_last_synced_hash`, `calendar_last_synced_at`, `calendar_local_changed_at`, `calendar_remote_updated_at`, `calendar_conflict_payload`, `calendar_conflict_at` | Estado de la sincronización bidireccional |

### 3.2 Resto de tablas

| Tabla | Descripción | Claves principales |
|-------|-------------|-------------------|
| `projects` | Proyectos (con tablero Kanban opcional) | `id`, `folder_id`, `name`, `archived`, `board_columns` (JSON), `auto_promote_nextaction` (NULL = config global), `deadline` (fecha límite, migración 0009) |
| `folders` | Carpetas jerárquicas | `id`, `parent_id`, `name` |
| `tags` / `TagsType` | Etiquetas y sus tipos | `id`, `name`, `type_id` |
| `task_tags` | N:M tareas-etiquetas | `task_id`, `tag_id` |
| `subtasks` | Subtareas | `id`, `task_id`, `title`, `completed_at` |
| `filters` | Filtros guardados | `id`, `name`, `expression` |
| `recurring_task_runs` | Ejecuciones de periódicas | `id`, `task_id`, `executed_at`, `next_due_date` |
| `imported_emails` | Emails importados | `id`, `gmail_message_id`, `task_id` |
| `imported_calendar_events` / `calendar_pending_events` | Eventos importados / pendientes | `google_event_id`, `task_id` / `state` |
| `api_tokens` | Tokens API/extensión | `id`, `token`, `user_id`, `active` |
| `task_reminders` / `reminder_deliveries` | Recordatorios y sus envíos | `kind` (fixed/relative), `fixed_at_utc`, `offset_minutes`, `date_only_time` / `scheduled_at_utc`, `status`, `attempts` |
| `push_subscriptions` / `push_deliveries` | Web Push | endpoint, claves, `expires_at_utc` |
| `tag_locations` | Ubicación de una etiqueta | `tag_id`, lat/lon, radio |
| `notification_reads` | Lecturas de la campana | `reminder_id`, `scheduled_at_utc`, `read_at_utc`, `dismissed_at_utc` |
| `role_alert_deliveries` | Avisos por etiqueta + entradas de la campana | `role`, `task_id`, `scheduled_at_utc`, `target`, `status`, `read_at_utc`, `dismissed_at_utc` |
| `weekly_reviews` | Revisiones semanales | `id`, `started_at`, `finished_at`, `checked_blocks` |
| `task_events` | Historial de tareas, escrito **solo por triggers** (§3.4) | `task_id` (CASCADE), `event_type`, `old_value`, `new_value`, `created_at` |
| `auth_login_attempts` | Intentos de login (bloqueo por IP/global) | |
| `schema_migrations` | Migraciones aplicadas | |

Relaciones: `tasks.project_id`, `tasks.folder_id`, `projects.folder_id` → SET NULL; `folders.parent_id` → árbol recursivo; `task_tags` → CASCADE. Restricciones únicas: `uq_folder_parent_name`, `uq_project_active_name`.

### 3.3 Migraciones (`migrations/`)

| Migración | Cambio |
|-----------|--------|
| `0001_baseline` | Antiguo `ensure_schema_updates()`: tablas de recordatorios, push, etc. Supone que existen las de `sql/esquema.sql` |
| `0002_push_subscription_expiry` | `push_subscriptions.expires_at_utc` |
| `0003_revisiones_semanales` | Tabla `weekly_reviews` |
| `0004_avisos_por_etiqueta` | Tabla `role_alert_deliveries` |
| `0005_borrar_notificaciones` | `dismissed_at_utc` en `notification_reads` y `role_alert_deliveries` |
| `0006_fecha_inicio` | `tasks.start_date` + índice `idx_tasks_start_date` |
| `0007_eliminar_columnas_tablero_heredadas` | Borra `tasks.board_col` y `tasks.board_order` (sin uso) |
| `0008_registro_eventos_tareas` | Tabla `task_events` + triggers `trg_task_events_tasks_ai`, `trg_task_events_tasks_au`, `trg_task_events_runs_ai` |
| `0009_fecha_limite_proyectos` | `projects.deadline` |

Se aplican las pendientes en la primera petición de cada proceso (con `GET_LOCK`) o con `migrate.py up`. Para instalaciones nuevas basta `sql/esquema.sql`: crea el esquema completo y marca todas las migraciones como aplicadas. **Al añadir una migración, regenera `sql/esquema.sql`** (instrucciones en su cabecera; lo comprueba `tests/test_schema_sql.py`).


### 3.4 Eventos de tareas (`task_events`)

Los escriben triggers de BD (`migrations/0008_registro_eventos_tareas.py`), así que capturan todas las vías: web, importadores, Calendar y bot de Telegram. **El código no escribe en `task_events`.**

| `event_type` | Cuándo | `old_value` → `new_value` |
|--------------|--------|---------------------------|
| `created` | INSERT en `tasks` | — → ubicación |
| `moved` | cambia la ubicación | `inbox` \| `p:<id>` \| `f:<id>` (el proyecto prevalece sobre la carpeta) |
| `due_changed` | cambia `due_date` (NULL-safe) | fecha → fecha; aplazamiento si la nueva es posterior |
| `completed` / `reopened` | `completed_at` pasa de NULL a valor / al revés | — → `completed_at` / `completed_at` → — |
| `run` | INSERT en `recurring_task_runs` | `previous_due_date` → `next_due_date` |

- Completar una periódica genera `run` y, como `complete_recurring_task_run()` mueve `due_date` a la siguiente, también `due_changed` (y `completed` en la última repetición). Deshacer la última ejecución no genera evento.
- **Bloque «Historial» de Editar tarea** (`gtd/task_history.py`): `load_task_history()` lee los 100 últimos eventos y resuelve los nombres de proyectos y carpetas; `describe_events()` (pura) los pasa a texto y pliega en el `run` el `due_changed` (misma fecha nueva) y el `completed` final que lo acompañan (±1 min).
- Las acciones de las claves foráneas (SET NULL al borrar un proyecto o carpeta) **no disparan triggers**: esas tareas pasan al Inbox sin `moved`.
- Los eventos se borran con su tarea (ON DELETE CASCADE). El historial empieza el 2026-12-24.
- Un trigger con una columna errónea no falla al crearse sino en cada escritura: `tests/test_task_events.py` comprueba que solo usan columnas de `sql/esquema.sql`. Para cambiarlos, migración nueva con `DROP TRIGGER IF EXISTS` + `CREATE TRIGGER` y copiarlos a `esquema.sql`.

---

## 4. Funcionalidades Principales

### 4.1 Tareas
**Ubicación**: `gtd/views/tasks.py`, `gtd/tasks_ops.py`

- **Creación rápida** (`/tasks/create`, `/tasks/quick_add`) con el parser de entrada rápida (sintaxis en §6).
- **Edición completa** (`/tasks/<id>/edit`). El título admite los mismos tokens que la entrada rápida (recurrencia, `>inicio`, `*fecha`, hora, etiquetas…); los campos del formulario prevalecen.
- **Festivos** (`gtd/holidays.py`): nacionales y autonómicos de Nager.Date (país y comunidad en `app.holidays`, por defecto `ES`/`ES-GA`) más fechas manuales (`app.holidays.extra`). `is_holiday()`/`holiday_name()`/`holidays_between()` **solo leen la caché** `instance/holidays.json` (nunca la red); la descargan `refresh_holidays()` (Admin → Festivos) y `ensure_cached([año, año+1])` (`send_reminders.py`, cron). Escritura atómica (la escriben www-data y el cron). `holiday_badge(task_id)` (`inject_common`, perezoso) pinta `.task-holiday-badge` «festivo» si la fecha efectiva de una tarea abierta es un festivo del próximo año.
- **Duplicar** (`duplicate_task()` en `gtd/tasks_ops.py`, rutas `task_duplicate` y `api_task_duplicate`): copia abierta con título, notas, ubicación, fecha (en periódicas la efectiva, `effective_recurrence_base_due`), hora, inicio, prioridad, recurrencia, etiquetas, subtareas sin completar y solo los recordatorios futuros (`reminders.scheduled_at` > ahora; uno pasado lo enviaría el worker en el acto). No copia ejecuciones, vínculo de Calendar ni historial; el trigger registra el alta. Editar tarea: botón «⧉ Duplicar» (`formaction`, duplica lo guardado) que abre la copia.
- **Fecha de inicio** (`start_date`): token `>fecha` o campo en Editar tarea. `start_badge(task_id)` (`inject_common`, junto a `reminder_badge` en todas las filas) pinta `.task-start-badge` «empieza el dd-mm» si la tarea abierta empieza después de hoy; la consulta es perezosa (solo si la página pinta tareas). La fila más interna (`tr`, `li`, `.kanban-card`) que la contiene se atenúa por CSS (`:has`). No filtra ninguna vista ni afecta a contadores ni a periódicas.
- **Subtareas**: `subtasks.py`, ver [subtareas.md](subtareas.md).
- **Periódicas**: RRULE + historial (`gtd/recurrence.py`, `gtd/views/periodic.py`, `/periodic/history`, deshacer la última ejecución). **Periódica detenida**: sin `recurrence_rule` pero con filas en `recurring_task_runs` (quitar la recurrencia no las borra). `stopped_periodic_badge(task_id)` (perezoso) pinta el chip «⟲ historial» y `/tasks/<id>/periodic-history` la muestra en solo lectura (`stopped=True`, sin deshacer); sin ejecuciones redirige con «La tarea no es periódica».
- **Completar**: `complete_nonrecurring_task()` / `complete_recurring_task_run()`; con `app.behavior.promote_nextaction_on_complete` (o `projects.auto_promote_nextaction` si no es NULL) promociona otra tarea del proyecto a NextAction.

### 4.2 Proyectos y Carpetas
**Ubicación**: `gtd/views/projects.py`, `gtd/views/folders.py`

- **Proyectos**: nombre, descripción, fecha límite, carpeta, archivado, tablero Kanban propio, exportar/importar.
- **Fecha límite** (`projects.deadline`, `gtd/deadlines.py`): nunca bloquea. `deadline_warning(task_id)` compara la fecha efectiva con la del proyecto y las rutas lo muestran como flash `warning` tras guardar: crear, alta rápida, editar, posponer, Procesar Inbox (destino proyecto) y duplicar; `api_task_move`/`api_task_duplicate` lo devuelven en `warning` y `drag_drop.js` lo muestra con `alert`. Editar proyecto avisa de cuántas tareas quedan después (`project_tasks_after`). `deadline_badge(task_id)` (perezoso, `tasks_past_deadline()`) marca las filas; `deadline_label(fecha)` da «quedan N días»/«vence hoy»/«vencida hace N días» en el detalle y el listado. Revisión: `projects_deadline_alerts()` (vencidas o en `DEADLINE_ALERT_DAYS`=7). Importaciones de Gmail/Calendar y el bot no avisan (solo la marca).
- **Carpetas**: árbol ilimitado (`parent_id`).
- **Drag & Drop**: tareas entre proyectos/carpetas/columnas Kanban. Con Ctrl o Alt (`wantsCopy` en `static/drag_drop.js`), soltar una tarea sobre un `.js-drop-target` de carpeta/proyecto la duplica (`POST /api/tasks/<id>/duplicate`) en vez de moverla; si la copia cae en la vista actual, recarga.
- **Conversión carpeta ↔ proyecto** (menú Acciones del detalle):
  - `folder_convert_to_project`: crea el proyecto con el mismo nombre en la carpeta padre, pasa las tareas (`project_id=nuevo, folder_id=NULL`) y borra la carpeta. Se niega si tiene subcarpetas o proyectos (incluidos archivados/papelera).
  - `project_convert_to_folder`: solo proyectos activos. Crea la carpeta en la carpeta del proyecto, pasa las tareas (`folder_id=nueva, project_id=NULL`, limpia `project_board_status/order`) y borra el proyecto con `DELETE` (no papelera). Se pierden descripción y tablero.
  - Choques de nombre los rechaza la BD → flash de error y rollback.

### 4.3 Vistas GTD
| Vista | Ruta | Descripción |
|-------|------|-------------|
| **Inbox** | `/` | Tareas sin proyecto ni carpeta |
| **Procesar Inbox** | `/inbox/process` | Una tarea cada vez con acciones GTD (§4.8) |
| **Hoy** | `/today` | Fecha hoy + vencidas + completadas hoy |
| **Próximo/Agenda** | `/proximo` | Fecha futura (paginado) |
| **Semana** | `/week` | 7 días |
| **Próximas Acciones** | `/next` | `@NextAction` sin fecha o futura |
| **En Seguimiento / Esperando** | `/tags/<id>` | Etiquetas de rol `following` / `waiting` |
| **Kanban Global** | `/kanban` | Columnas + subcards (§8) |
| **Calendario** | `/calendar` | Mensual/semanal/día con eventos Google |
| **Dashboard** | `/dashboard` | Estado GTD, completadas, balance semanal, puntualidad de periódicas, tendencia y enfoque (§4.3.1) |

#### 4.3.1 Dashboard (`gtd/views/dashboard.py`)
- **Completadas = eventos de cierre** (`completion_events_sql()`): puntuales (`completed_at`) + una fila por ejecución en `recurring_task_runs` + `last_completed_at` de periódicas sin ninguna ejecución (histórico anterior a marzo 2026). El cierre final de una periódica con `max_occurrences` cuenta solo como ejecución.
- KPI, gráfica, proyectos, etiquetas y enfoque salen de `aggregate_completions()` (pura, sin BD), así que cuadran entre sí y con `/dashboard/completed`.
- **Balance semanal** (`weekly_balance()`, pura): puntuales creadas (`load_created_oneoff()` → `summarize_created()`, con desglose diario) frente a `daily_oneoff`; semanas lunes-domingo recortadas al periodo. Las sumas cuadran con la tasa de cierre.
- **Puntualidad de periódicas** (`punctuality()`, pura, sobre `load_recurring_runs()`: todo `recurring_task_runs` de tareas no borradas): a tiempo si `DATE(executed_at) <= previous_due_date`; retraso = días de diferencia (0 si a tiempo). Periodo actual/anterior, variación en puntos, y tabla de tareas con algún retraso en el periodo (de menos a más puntual, máx. 10) con su racha sobre todo el histórico. Las saltadas no cuentan (no generan fila).
- Tasa de cierre y tiempo medio hasta completar: solo puntuales. Edad media de pendientes: pendientes activas sin periódicas.
- Pendientes activas / edad / trabajo con proyecto excluyen las carpetas de `NON_ACTIVE_PROJECT_FOLDER_ROLES` (`_active_scope_sql()`).

### 4.4 Búsqueda y Filtros
**Ubicación**: `gtd/views/search.py`, `gtd/views/filters.py`, `gtd/filter_expr.py`

- **Búsqueda multitipo**: tareas, proyectos, carpetas, etiquetas, filtros, archivo, papelera. FULLTEXT para términos ≥3 caracteres; LIKE para cortos.
- **Filtros guardados** (`/filters`), sintaxis:
  - `@etiqueta`, `p:proyecto`, `f:carpeta`, `fr:carpeta_recursiva`, `fa:carpeta_cualquier_nivel`
  - `fecha<hoy`, `due>=+7`, `prioridad:alta`, `fecha=null`
  - Operadores: `!` (NOT), `&` (AND), `|` (OR), paréntesis

### 4.5 Revisión Semanal
`/review` con 8 bloques guiados, casillas por bloque, historial en `weekly_reviews` y avisos de proyectos sin NextAction o estancados. Detalle en [revision_semanal.md](revision_semanal.md).

### 4.6 Integraciones Externas

#### Google Gmail (`gmail_import.py`, `gtd/gmail.py`)
- Importación con query configurable (`label:ToGTD in:inbox`, `GTD_GMAIL_QUERY`); asunto → entrada rápida; deduplicación por `gmail_message_id`; OAuth2 con refresh automático.

#### Google Calendar (`calendar_import.py`, `gtd/calendar_sync.py`)
- Sincronización bidireccional tareas ↔ eventos; detección de conflictos (`/calendar/conflicts`); push (webhook) + sync manual; estados en `tasks.calendar_sync_state`.

#### Telegram Bot (`telegram_gtdAppbot.py`)
- Comandos: `/start`, `/help`, `/hoy`, `/today`, `/agenda`, `/nextactions`, `/done`, `/info`, `/whoami`.
- Texto libre → crea tarea con su propio parser (`TAG_RE` restringida; ver §16).
- Listas con botones inline para completar. Solo usuarios de `security.allowed_user_ids`.

#### Extensión Chrome (`chrome_extension/`, `gtd/views/extension.py`)
- Popup con tareas de hoy, semana y próximos 7 días; guardar la pestaña en el Inbox; autenticación por API Token.

#### Feed ICS (`gtd/ics.py`, ruta en `gtd/views/extension.py`)
- `GET /api/extension/calendar.ics?token=<token API>` (`require_api_token`; exento del login por el prefijo `/api/extension/`).
- Tareas pendientes (no completadas, archivadas ni en papelera) con fecha efectiva; periódicas solo con su próxima fecha.
- Además, un evento de día completo por fecha límite de proyecto activo (`UID:project-<id>-deadline@gtdapp`, «Fecha límite: <nombre>», `URL` al proyecto).
- `build_ics()` (pura): con hora → `DTSTART/DTEND` en UTC (30 min, `TIMED_EVENT_MINUTES`); sin hora → `VALUE=DATE` de día completo; `UID:task-<id>@gtdapp`; `URL` a Editar tarea; escapado y plegado a 75 octetos según RFC 5545.

#### Recordatorios y notificaciones
Recordatorios por tarea, Web Push con caducidad por dispositivo, avisos automáticos por etiqueta (`following`, `agenda`) y campana con avisos por ubicación. Detalle en [notificaciones.md](notificaciones.md).

### 4.7 Panel de Administración (`/admin`)
**Ubicación**: `gtd/views/admin.py` (también `trash_archive.py`, `calendar_admin.py`, `notifications.py`), `templates/admin.html`

- **Paneles reordenables** (`ADMIN_PANEL_KEYS`, orden en `admin.panel_order`).
- **Inicializar sistema GTD**: crea etiquetas/carpetas base de los roles (`ensure_review_defaults()`).
- **Etiquetas GTD** / **Carpetas GTD** (`save_gtd_roles` con `kind`=`tags`|`folders`).
- **Tokens API**, **Kanban** (columnas + subcards), **Paginación** por vista, **NextAction** (auto-promoción), **Revisión** (días de estancamiento), **Notificaciones**, **Backup/Restore** (SQL + JSON), **Ejecutar SQL** (`/executeSQL`), **Festivos** (panel `holidays` → `POST /admin/holidays`, `action`=save|refresh), **Documentación del proyecto** (panel `docs` → `/admin/docs`, `gtd/views/project_docs.py`: convierte el Markdown de los documentos AIDD con `markdown` y dibuja Mermaid desde jsDelivr).

### 4.8 Procesar Inbox
Una tarea cada vez con destino (carpeta/proyecto, creable al vuelo), fecha y acciones con atajos: `h` hecho · `n` NextAction · `d` delegar · `p` programar · `m` mover · `a` Sometime · `j` proyecto · `b` papelera · `s` saltar. Detalle en [procesar_inbox.md](procesar_inbox.md).

---

## 5. Rutas por módulo

Lista completa y actualizada: `grep -rn "@app.route" gtd/views/ subtasks.py`. Resumen:

| Módulo | Rutas |
|--------|-------|
| `inbox.py` | `GET /` · `GET /inbox/process` (`?restart=1`) · `POST /inbox/process/<id>` (`action`=done/next/delegate/schedule/move/someday/project/delete/skip) · `POST /api/inbox/destinations` · `POST /inbox/archive_completed_tasks` · `POST /inbox/empty` |
| `lists.py` | `/today` · `/proximo` · `/agenda` · `/week` · `/next` · `/calendar` |
| `tasks.py` | `POST /tasks/create` · `/tasks/quick_add` · `/tasks/<id>/edit` · `/delete` · `/toggle` · `/postpone` · `/unarchive` · `/convert_to_project` · `/duplicate` · `POST /api/tasks/<id>/move` · `POST /api/tasks/<id>/duplicate` · `GET /api/tasks/<id>/toggle_preview` |
| `subtasks.py` | `/tasks/<id>/subtasks` (+ `/add`) · `/subtasks/<id>/update` · `/toggle` · `/delete` |
| `periodic.py` | `/periodic/history` · `/tasks/<id>/periodic-history` (+ `POST /undo-last`) |
| `projects.py` | `/projects` · `/projects/<id>` · `/create` · `/edit` · `/move` · `/archive` · `/unarchive` · `/delete` · `/purge_tasks` · `/convert_to_folder` · `/export` · `/import` · `/board-toggle` · `/api/projects/<id>/board/...` · `/api/projects/<id>/reorder_tasks` · `/api/projects/<id>/move` |
| `folders.py` | `/folders` · `/folders/<id>` · `/create` · `/rename` · `/move` · `/delete` · `/convert_to_project` · `/purge_tasks` · `/purge_all` · `/archive_completed_tasks` · `/api/folders/<id>/move` |
| `tags.py` | `/tags` · `/tags/<id>` · `/tags/type` · `/tags/create` · `/tags/<id>/edit` · `/delete` · `/api/tasks/<id>/add_tag` · `/remove_tag` · `/api/sidebar/filters/order` · `/api/sidebar/tags/order` · `/api/sidebar/tags/task-visibility` · `/api/sidebar/tags/<id>/type` |
| `filters.py` | `/filters` (GET/POST) · `/filters/<id>` · `/edit` · `/delete` · `/filters/run` |
| `search.py` | `/search` · `/api/tags/search` · `/api/projects/search` · `/api/folders/search` |
| `kanban.py` | `/kanban` · `/api/tasks/<id>/kanban_status` · `/api/kanban/panels[/<key>[/activate]]` · `/api/kanban/columns[/reorder\|/<key>]` |
| `review.py` | `/review` · `/review/filtros` (guía con filtros recomendados, `templates/review_filters.html`) · `POST /review/blocks/<clave>` · `POST /review/finish` |
| `dashboard.py` | `/dashboard` (`?days=7\|30\|90`) · `/dashboard/completed` (`?period=today\|week\|month\|days&days=N`) · `/dashboard/pending-active` · `/dashboard/overdue` |
| `notifications.py` | `/api/notifications` (+ `/read`, `/clear`) · `/api/location-alerts` · `/tasks/<id>/reminders` (+ `/preview`, `/<rid>/edit`, `/<rid>/delete`) · `/admin/push/...` (key, subscribe, unsubscribe, status, test, test-all, `<id>/delete`) · `/admin/notifications` (+ `/ca-certificate`) |
| `admin.py` | `/admin` · `POST /admin/holidays` · `/admin/panel_order` · `/admin/api_tokens` · `/admin/google_oauth/callback` · `/executeSQL` |
| `trash_archive.py` | `/trash` (solo admin) · `/archive` |
| `calendar_admin.py` | `/calendar/sync` (GET manual / POST webhook) · `/calendar/conflicts` |
| `google_import.py` | `POST /gmail/import_to_inbox` · `POST /calendar/import_to_inbox` · `POST /calendar/sync_now` |
| `extension.py` | `/api/extension/tasks` · `POST /api/extension/tasks/<id>/toggle` · `POST /api/extension/tasks/add_page` · `GET /api/extension/calendar.ics` |
| `project_docs.py` | `/admin/docs` · `/admin/docs/<ruta>` (solo admin; lista blanca `ROOT_DOCS` + `docs/`) |
| `manual.py` | `/import` · `/manual` · `/gtdApp/manual[/filtros\|/kanban\|/gmail\|/google-calendar\|/telegram\|/despliegue]` |

---

## 6. Parser de Entrada Rápida (Quick Entry)

**Ubicación**: `gtd/quick_entry.py`. `parse_quick_entry(texto) -> QuickEntry` es la cadena completa (prioridad → recurrencia → inicio → fecha → hora → `parse_task_quick_entry`) que usan `/tasks/create` y `/tasks/quick_add`. `parse_task_quick_entry` (etiquetas/proyecto/carpeta/título) la reutilizan también editar tarea, Calendar y Gmail. El bot de Telegram tiene su propio parser. Tests: `tests/test_quick_entry*.py`.

### Sintaxis
```
Tarea @etiqueta1 @etiqueta2 #proyecto f:carpeta *fecha >inicio h:HH:MM ^prioridad cada frecuencia
```

| Token | Ejemplo | Descripción |
|-------|---------|-------------|
| `@etiqueta` | `@NextAction` | Etiqueta |
| `#proyecto` | `#MiProyecto`, `#"Proyecto con espacios"` | Proyecto (crea si no existe) |
| `f:carpeta` | `f:Trabajo`, `f:"Carpeta con espacios"` | Carpeta destino |
| `*hoy` / `*mañana` | | Hoy / mañana |
| `*lunes`..`*domingo` | `*miércoles` | Próximo día de semana (futuro estricto) |
| `*+N` | `*+3` | Dentro de N días |
| `*dd-mm` / `*dd-mm-aaaa` | `*25-12`, `*25-12-2025` | Fecha; sin año, la próxima vez que llega ese día (si ya pasó este año, el siguiente) |
| `>fecha` | `>+7`, `>lunes`, `>25-12` | Fecha de inicio (mismos formatos que `*`; `extract_start_date_from_quick`) |
| `HH:MM` / `h:HH:MM` | `9:15`, `h:9:15` | Hora |
| `^alta\|media\|baja` | `^alta` | Prioridad |
| `cada día\|semana\|mes\|año\|laboral` | `cada semana` | Recurrencia fija (`RECURRENCE_PATTERNS`); `laboral` = `FREQ=WORKDAY`, salta festivos |
| `cada N días\|semanas\|meses\|años` | `cada 2 semanas` | `FREQ=…;INTERVAL=N` |
| `cada <días>` | `cada lunes y jueves`, `cada 2 semanas el lunes` | `FREQ=WEEKLY;INTERVAL=N;BYDAY=MO,TH` |
| `cada <ordinal> <día> de mes` | `cada primer lunes de mes`, `cada último viernes del mes` | `FREQ=MONTHLY;INTERVAL=1;BYDAY=1MO` / `-1FR` |
| `"texto"` | `"usuario@dominio.es"` | Texto literal (no se parsea) |

### Reglas
1. **Orden**: prioridad → recurrencia → inicio (`>`) → fecha → hora → proyecto → carpeta → etiquetas. La recurrencia y el inicio van antes que la fecha para que «cada lunes» o «>lunes» no se lean como la fecha «lunes».
2. **Texto literal**: lo que va entre comillas y las URLs (`http(s)://…`, `www.…`) no se interpreta (`_mask_quoted_text`); las comillas se quitan del título.
3. **Etiquetas** (`QUICK_TAG_RE`, también en `parse_tags_csv`): cualquier carácter salvo espacio/@/#, incluidos emojis y puntos internos; la puntuación final no forma parte del nombre.
4. **Fechas sin `*`**: palabras como «mañana» o «3/4» también se interpretan como fecha.
5. **Días de semana**: siempre futuro (si hoy es lunes, `*lunes` = la semana siguiente).
6. **Primera ocurrencia**: si la recurrencia tiene `BYDAY` o es `WORKDAY` y no hay fecha, `first_occurrence_date(rule, today, is_holiday)` pone la primera (hoy incluido; en `WORKDAY`, primer día lunes-viernes no festivo); también en Editar tarea.
7. **Motor** (`gtd/recurrence.py` `next_due_date`): `WEEKLY` con `BYDAY` e `INTERVAL` salta N semanas tras el último día de la semana; `MONTHLY` con `BYDAY` ordinal (`1MO`, `-1FR`) usa `nth_weekday_of_month()` (si la fecha es anterior a la ocurrencia del mes, devuelve la de ese mes). `WORKDAY` salta los festivos si recibe `is_holiday` (lo pasan `next_due_date_after_today` y `recurrence_due_options`); sin él, solo lunes a viernes.

---

## 7. Roles GTD (etiquetas y carpetas especiales, configurables)

**Ubicación**: `gtd_roles.py` (definición y resolución) + helpers en `gtd/roles.py` + paneles Admin «Etiquetas GTD» y «Carpetas GTD».

Cada rol se resuelve a una lista de nombres: el primero es el **canónico** y el resto son **alias**. Valores por defecto:

| Tipo | Rol | Por defecto | Uso |
|------|-----|-------------|-----|
| Etiqueta | `next_action` | `NextAction` | `/next`, contador lateral, promoción automática, review, procesar Inbox |
| Etiqueta | `following` | `EnSeguimiento` | Review (15 días), avisos automáticos |
| Etiqueta | `agenda` | `agenda` | Review agenda; eventos importados de Calendar; avisos automáticos |
| Etiqueta | `waiting` | `EnEspera` | Review EnEspera; acción «Delegar» del Inbox |
| Etiqueta | `periodic` | `Periodica`, `Periódica`, `Periodicas`, `Periódicas` | Historial periódico; excluidas de archivados/borrados automáticos |
| Carpeta | `agenda` | `Agenda 🗃️`, `🗃️ Agenda`, `Agenda` | Subcard Kanban; no activa |
| Carpeta | `routines` | `♲ Rutinas`, `Rutinas` | Review rutinas; no activa |
| Carpeta | `waiting` | `EnEspera` | Review: proyectos en espera |
| Carpeta | `following` | `Seguimiento` | Review; no activa |
| Carpeta | `someday` | `Sometime` | Review SomeTime; acción «Algún día» del Inbox |
| Carpeta | `adtv` | `ADTV` | Review; no activa |
| Carpeta | `not_this_week` | `🔜 EstaSemanaNo` | Review |
| Carpeta | `checklists` | `✅ Checklists` | Review checklists |

«No activa» = forma parte de `NON_ACTIVE_PROJECT_FOLDER_ROLES`. Las carpetas incluyen siempre sus subcarpetas. Las comparaciones de nombres no distinguen mayúsculas.

**Helpers en `gtd/roles.py`** (cacheados por petición en `g._gtd_roles`):
`role_tag(role)`, `role_tag_names(role)`, `role_tag_sql_names(role)` (variantes en minúsculas con/sin tildes), `role_tag_filter(role, task_alias='t')` (cláusula `AND EXISTS (...)` + params con todos los alias), `role_tag_exists(role)`, `role_tag_id(role)` (crea si falta), `task_has_role_tag(task_id, role)`, `role_folder(role)`, `role_folder_names(role)`, `role_folder_row(role)`, `role_folder_rows(role)`, `role_folder_exists(role)`, `role_folder_tree_ids(role)`, `non_active_project_folder_ids()`.

**Plantillas**: `R_TAG.<rol>` y `R_FOLDER.<rol>` (nombre canónico) vía `inject_common`.

**Al tocar código**: para un rol nuevo, añadirlo a `TAG_ROLES`/`FOLDER_ROLES` en `gtd_roles.py` (aparece solo en Admin). Cambiar un rol en Admin **no** renombra la etiqueta/carpeta existente. Los valores por defecto del Kanban (`DEFAULT_KANBAN_SUBCARDS`, `DEFAULT_CONFIG["kanban"]`) son configuración del Kanban, no roles.

---

## 8. Kanban (Global y por Proyecto)

### Kanban Global (`/kanban`, `gtd/kanban_board.py`, `gtd/views/kanban.py`)
- **Columnas configurables** (Admin): por defecto Próximo/En proceso/Esperando; estado en `tasks.kanban_status`.
- **Subcards** (Admin): agrupación por carpeta raíz o etiqueta (por defecto Agenda, Rutinas, EnEspera, Seguimiento, Sometime).
- **Drag & Drop**: tareas entre columnas + reorden de columnas.

### Kanban por Proyecto (`/projects/<id>`)
- Columnas en `projects.board_columns` (JSON); estado en `project_board_status`, `project_board_order`.

---

## 9. Configuración (`instance/config.json`)

En `gtd_roles` solo se guardan los roles que difieren del valor por defecto (cadena, lista o "a, b").

```json
{
  "db": { "host", "port", "user", "password", "database", "charset" },
  "app": {
    "timezone": "Europe/Madrid",
    "title": "GTD App",
    "calendar_sync": { "calendar_id": "email@gmail.com" },
    "pagination": { "agenda_per_page": 25, "search_per_page": 25, ... },
    "behavior": { "promote_nextaction_on_complete": true },
    "review": { "stalled_project_days": 14 },
    "holidays": { "country": "ES", "subdivision": "ES-GA", "extra": [{ "date": "2026-08-16", "name": "San Roque" }] },
    "notifications": { "following": { "enabled", "time", "telegram", "browser", "app" }, "agenda": { ... } }
  },
  "kanban": {
    "columns": [{ "key", "label", "tag_name" }],
    "subcards": [{ "key", "label", "folder_name", "tag_key" }]
  },
  "security": { "allowed_user_ids": [123456789] },
  "auth": { "enabled", "password_hash", "totp_secret", "secret_key", "session_days", "cookie_secure", "notify_telegram" },
  "gtd_roles": {
    "tags":    { "next_action": "NextAction", "periodic": ["Periodica", "Periodicas"] },
    "folders": { "someday": "Sometime", "agenda": ["Agenda 🗃️", "🗃️ Agenda"] }
  },
  "admin": { "panel_order": ["notifications", "database", "..."] }
}
```

---

## 10. Archivos Clave para Modificaciones Comunes

| Qué quieres cambiar | Archivo(s) a tocar |
|---------------------|-------------------|
| Añadir vista nueva | módulo de `gtd/views/` (o uno nuevo, añadido a `gtd/views/__init__.py`) + `templates/nueva.html`; filas de tareas según [live_update.md](live_update.md) |
| Cambiar parser tareas | `gtd/quick_entry.py` + `tests/test_quick_entry.py` |
| Nuevo token fecha/hora | `gtd/quick_entry.py` `DATE_TOKEN_RE`, `TIME_TOKEN_RE`, `parse_due_token`, `parse_due_time_token` |
| Festivos | `gtd/holidays.py` + panel `holidays` en `templates/admin.html` + `admin_holidays` en `gtd/views/admin.py`; tests en `tests/test_holidays.py` |
| Nueva recurrencia | `gtd/quick_entry.py` `_recurrence_patterns()` / `RECURRENCE_PATTERNS` + `gtd/recurrence.py` `next_due_date` |
| Feed ICS | `gtd/ics.py` + `api_extension_calendar_ics` en `gtd/views/extension.py` |
| Nueva etiqueta/carpeta especial | `gtd_roles.py` (`TAG_ROLES`/`FOLDER_ROLES`) + helpers de `gtd/roles.py` |
| Procesar Inbox | `gtd/views/inbox.py` + `templates/inbox_process.html` |
| Completar tarea (promoción) | `gtd/tasks_ops.py` `complete_nonrecurring_task()` |
| Esquema de BD | `.venv/bin/python migrate.py new "descripción"` → editar `migrations/NNNN_*.py`; actualizar §3 |
| Login / TOTP | `auth.py` + `manage_auth.py` |
| Recordatorios / push / avisos | `reminders.py`, `send_reminders.py`, `browser_push.py`, `gtd/role_alerts.py` |
| Kanban por defecto | `gtd/config.py` `DEFAULT_KANBAN_SUBCARDS`, `DEFAULT_CONFIG["kanban"]` |
| Nueva integración | nuevo `*_import.py` + rutas en `gtd/views/` |
| Estilos / JS | `static/style.css`, `static/*.js` (subir `v=`); drag&drop en `static/drag_drop.js`, atajos en `static/shortcuts.js`, barra lateral en `static/sidebar.js`; URLs y datos para el JS en `gtd_config` de `templates/base.html` |
| Documentación usuario | `templates/manual/*.html` + `README.md` |
| Documentación AIDD | `AGENTS.md`, `CHANGELOG.md`, `ROADMAP.md`, `ISSUELOG.md`, `docs/` (ver `docs/process/process.playbook.md`); `tests/test_project_docs.py` comprueba los enlaces |

---

## 11. Convenciones y Patrones del Código

### Organización
- `gtd/` está por capas: cada módulo solo importa de los anteriores (lista en `gtd/__init__.py`). La lógica compartida entre vistas va en un módulo no-vista.
- Imports explícitos (`from gtd.db import q, q1`), sin `import *`. No hay Blueprints: `url_for('home')` funciona sin prefijo.

### Base de Datos
- **Helpers** (`gtd/db.py`): `q(sql, params)` → List[Dict], `q1(sql, params)` → Dict|None, `exec_sql(sql, params)` → lastrowid.
- **Transacciones**: `commit()` / `rollback()` explícitos.
- **Conexión**: `db()` → `g.db_conn` (por request; `teardown_request` la cierra).
- **Zona horaria**: siempre `Europe/Madrid` (`_today_madrid()` en `gtd/utils.py`).
- **Horas**: filtro `|hhmm` (`format_hhmm`, "" si no hay hora).

### Seguridad
- **Login global**: `auth.py` (`init_auth`) con contraseña + TOTP si `auth.enabled`; bloqueo por intentos (IP y global); la `secret_key` de `config.json` prevalece sobre `GTD_SECRET_KEY`.
- **Admin**: `GTD_ADMIN_PASSWORD` (requerida para `/admin`, además del login).
- **API Tokens**: Bearer + validación en BD (`require_api_token`).
- **Telegram**: `security.allowed_user_ids`.

### Frontend
- **Drag & Drop**: HTML5 nativo + `data-drag-type`, `data-drop-type`, `data-target-id`; clases `.js-draggable-task`, `.js-drop-target`, `.dnd-dragging`, `.dnd-drop-active`. En la barra lateral, mantener ~600 ms sobre una carpeta colapsada la expande (`maybeExpandFolder`, `EXPAND_DELAY_MS`).
- **Atajos globales** (`static/shortcuts.js`): `i` Inbox, `e` procesar Inbox, `h` hoy, `w` semana, `n` next, `x` próximo, `k` kanban, `p` proyectos, `c` carpetas, `t` etiquetas, `f` filtros, `q` buscar, `+` nueva tarea. Una página puede capturarlos antes con un listener en `window` en fase de captura.
- **JS común** en `static/` (sin lógica en `base.html`): `base.html` solo define `window.GTD_CONFIG` (URLs, `nextActionTag`, página de filtro/etiqueta) a partir de `gtd_config`; `drag_drop.js` expone `window.gtdDnd`. Tests: `tests/test_drag_drop.js`, `test_sidebar.js`, `test_shortcuts.js`, `test_audio.js`; `tests/test_base_scripts.py` impide volver a meter lógica inline en `base.html`.
- **Nombres de rol en textos**: ayudas, placeholders y JS usan `R_TAG.<rol>` / `GTD_CONFIG.nextActionTag`, nunca `@NextAction` fijo (`tests/test_role_help_texts.py`).
- **Actualización sin recargar**: `static/live_update.js`, ver [live_update.md](live_update.md).
- **Service worker**: estáticos *cache-first*; `api/` siempre a red y sin caché.

### Testing / Calidad
- `unittest` (no hay pytest). Todos: `.venv/bin/python -m unittest discover -s tests -t .` · uno: `.venv/bin/python -m unittest tests/test_x.py`.
- JS (scripts con `assert`, uno por proceso): `for f in tests/test_*.js; do node "$f" || exit 1; done` · uno: `node tests/test_x.js`.
- Tests existentes: ver `tests/` (nombre = área).
- **Sin cobertura**: `gtd/filter_expr.py`, `gtd/kanban_board.py`, `gtd/recurrence.py` (salvo `next_due_date` con `BYDAY`/`INTERVAL`, en `test_recurrence_patterns.py`), búsqueda (`gtd/views/search.py`), bot de Telegram, sincronización con Calendar e importación de Gmail.
- Validación rápida: `.venv/bin/python -c "import app"`.
- Logs: `print()` en scripts CLI, `flash()` en web (categorías `ok`, `error` y `warning`; esta última, ámbar, para avisos que no bloquean).

---

## 12. Scripts Auxiliares

| Script | Propósito |
|--------|-----------|
| `backup_app.sh` | Backup BD + archivos (cron diario) |
| `calendar_import.py` | Sync Calendar (CLI / servicio) |
| `gmail_import.py` | Import Gmail (CLI) |
| `oauth_generate_token.py` | Token OAuth inicial |
| `send_today.py` | Resumen diario (Telegram/email) |
| `send_reminders.py` | Recordatorios + avisos por etiqueta + festivos del año actual y el siguiente en caché (cron cada 15 min) |
| `manage_auth.py` | Login (contraseña, TOTP, activar/desactivar, desbloquear) |
| `maintenance_null_priorities.py` | Limpieza de prioridades NULL |
| `migrate.py` | Migraciones: status / up / new |
| `telegram_gtdAppbot.py` | Bot Telegram (servicio systemd) |

---

## 13. Despliegue (Producción)

- **Docker**: `Dockerfile` + `docker-compose.yml` (app + MariaDB), `docker-entrypoint.sh`
- **Apache**: `webconfig/apps-SSL.conf` (mod_wsgi + SSL Let's Encrypt)
- **Systemd**: `telegram_gtdAppbot.py` y `calendar_import.py` (autosync)
- **Cron**: backup diario → `backups/gtd_backup_YYYYMMDD_HHMMSS.sql`; `send_reminders.py` cada 15 min
- **Desplegar cambios**: `.venv/bin/python migrate.py up` (si hay migraciones nuevas) y `touch wsgi.py`
- **Variables de entorno**: `GTD_SECRET_KEY`, `GTD_ADMIN_PASSWORD`, `GTD_GMAIL_QUERY`

---

## 14. Puntos de Extensión Comunes

1. **Nueva vista de tareas**: copiar `proximo.html` → nueva plantilla + ruta en `gtd/views/lists.py`.
2. **Nuevo tipo de recurrencia**: `_recurrence_patterns()` en `gtd/quick_entry.py` + `next_due_date()` en `gtd/recurrence.py`.
3. **Nueva integración OAuth**: patrón de `calendar_import.py` / `gmail_import.py`.
4. **Nueva columna / subcard Kanban**: Admin → Kanban.
5. **Nuevo filtro lateral**: `templates/base.html` (barra lateral) + `static/sidebar.js`.

---

## 15. Referencias Rápidas (Greps Útiles)

```bash
grep -rn "@app.route" gtd/views/ subtasks.py           # rutas y su módulo
grep -rn "^def nombre_funcion" gtd/                    # definición de una función
grep -n "def " gtd/quick_entry.py                      # parser fecha/hora
grep -rn "role_tag\|role_folder" gtd/                  # uso de roles GTD
grep -n "def " gtd/kanban_board.py gtd/views/kanban.py # Kanban
grep -n "data-drag-type\|data-drop-type\|js-draggable-task\|js-drop-target" templates/*.html
grep -rn "cfg_int\|load_config\|save_config" gtd/ | head
.venv/bin/python migrate.py status                     # estado de migraciones
```

---

## 16. Deuda técnica y pendientes

- **Bot de Telegram** (`telegram_gtdAppbot.py`, propiedad de root): `/nextactions` usa `"NextAction"` literal en vez de `role_tag_filter("next_action")`, y crea tareas con su propio parser (`TAG_RE` restringida) en lugar de `parse_quick_entry`.
- **Sin tests**: ver §11 «Sin cobertura».

---

*Documento de contexto para LLM - GTD App · actualizado 2026-12-15*
