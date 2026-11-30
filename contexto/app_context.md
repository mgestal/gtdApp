# GTD App - Documentación de Contexto para LLM

Este documento proporciona una visión general completa de la aplicación GTD App para que un LLM pueda entender su estructura, funcionalidades y ubicación del código sin necesidad de analizar todo el código fuente.

---

## 1. Visión General

**GTD App** es una aplicación web de gestión de tareas basada en la metodología **Getting Things Done (GTD)**. Está construida con **Flask** (Python) y **MySQL/MariaDB** como base de datos.

### Stack Tecnológico
- **Backend**: Flask (Python 3.10+)
- **Base de datos**: MySQL/MariaDB (InnoDB)
- **Frontend**: Jinja2 templates + JavaScript vanilla (ES6+)
- **Autenticación**: Login propio con contraseña + TOTP (`auth.py`, usuario único), contraseña admin (`GTD_ADMIN_PASSWORD`), API Tokens (extensión). OAuth2 solo para acceder a Google Gmail/Calendar
- **Despliegue**: Docker + Apache (mod_wsgi, `wsgi.py`) · PWA (`/manifest.webmanifest`, `/sw.js`)
- **Integraciones**: Google Gmail, Google Calendar, Telegram Bot, Web Push (navegador), extensión Chrome

---

## 2. Estructura de Directorios

```
/var/www/gtdApp/
├── app.py                      # Punto de entrada: importa gtd.core.app y registra hooks/context/vistas
├── wsgi.py                     # Entrada mod_wsgi (`touch wsgi.py` recarga la app)
├── gtd/                        # Código de la app (antes todo en app.py), por capas:
│   ├── config.py               #   config.json, DEFAULT_CONFIG, cfg_int/cfg_bool, BASE_DIR
│   ├── utils.py                #   utilidades puras (fechas, paginación, safe_next_url, normalize_*)
│   ├── core.py                 #   objeto Flask `app` + filtro Jinja linkify_title
│   ├── db.py                   #   get_db_conn, db, q, q1, exec_sql, commit, rollback
│   ├── schema.py               #   runner de migraciones versionadas
│   ├── lookups.py              #   get_or_create_tag, find_project_by_name_active…
│   ├── roles.py                #   helpers de roles GTD (role_tag, role_folder_*)
│   ├── quick_entry.py          #   parser de entrada rápida (parse_quick_entry)
│   ├── filter_expr.py          #   filtros guardados → SQL
│   ├── kanban_board.py         #   lógica Kanban global y tableros de proyecto
│   ├── recurrence.py           #   RRULE y tareas periódicas
│   ├── gmail.py / calendar_sync.py  # integración Google
│   ├── common.py               #   árbol de carpetas, load_tags_map, subdb, admin_required
│   ├── backups.py, tasks_ops.py
│   ├── weekly_review.py        #   estado de la revisión semanal (bloques, fin, avisos)
│   ├── context.py              #   context processors de plantillas
│   ├── hooks.py                #   login, before_request, PWA, errores
│   └── views/                  #   rutas, un módulo por área: inbox, lists, kanban, projects, tags,
│                               #   notifications, periodic, dashboard, manual, tasks, folders, filters,
│                               #   search, review, trash_archive, calendar_admin, admin, extension, google_import
├── migrations/                 # Migraciones de esquema NNNN_descripcion.py (upgrade(ctx))
├── migrate.py                  # CLI: status | up | new "descripción"
├── gtd_roles.py                # Roles GTD: etiquetas/carpetas especiales configurables
├── auth.py                     # Login contraseña + TOTP (before_request global)
├── manage_auth.py              # CLI: setup/password/totp/enable/disable/unlock del login
├── reminders.py                # Recordatorios de tareas (esquema + worker de envío)
├── send_reminders.py           # Cron cada 15 min: envía recordatorios (Telegram/push)
├── browser_push.py             # Web Push (VAPID, suscripciones, envíos)
├── calendar_import.py          # Sincronización con Google Calendar
├── gmail_import.py             # Importación desde Gmail
├── telegram_gtdAppbot.py       # Bot de Telegram
├── subtasks.py                 # Gestión de subtareas
├── requirements.txt            # Dependencias Python
├── tests/                      # Tests unittest (+ algunos JS con node); support.py → patch_all
├── sql/
│   └── esquema.sql             # Esquema completo de la BD
├── templates/                  # Plantillas Jinja2 (30+ archivos)
│   ├── base.html               # Layout principal + JS drag&drop
│   ├── home.html               # Inbox / vista principal
│   ├── inbox_process.html      # Procesar Inbox tarea a tarea
│   ├── search.html             # Búsqueda multitipo
│   ├── project_detail.html     # Detalle de proyecto + Kanban
│   ├── kanban.html             # Vista Kanban global
│   ├── review.html             # Revisión semanal
│   ├── today.html              # Tareas de hoy
│   ├── proximo.html            # Próximas acciones (agenda)
│   ├── calendar.html           # Vista calendario
│   ├── dashboard.html          # Dashboard KPIs
│   ├── filters.html            # Filtros guardados
│   ├── tags.html               # Gestión de etiquetas
│   ├── folders.html            # Gestión de carpetas
│   ├── admin.html              # Panel de administración (paneles reordenables)
│   ├── admin_notifications.html # Notificaciones push / certificado CA
│   ├── auth_login.html         # Pantalla de login (contraseña + TOTP)
│   ├── manual/                 # Manual de usuario integrado
│   └── partials/               # Partials reutilizables
├── static/                     # Assets estáticos
│   ├── style.css               # Estilos principales
│   ├── audio.js                # Dictado por voz
│   ├── postpone.js             # Posponer tareas
│   ├── tag_autocomplete.js     # Autocompletado etiquetas
│   ├── push_settings.js        # Alta/baja de Web Push en el navegador
│   ├── location_alerts.js      # Centro de notificaciones + avisos por ubicación
│   ├── tag_location.js         # Asignar ubicación (lat/lon/radio) a una etiqueta
│   ├── sw.js                   # Service worker (PWA + push)
│   └── icons/                  # Iconos
├── instance/                   # Configuración runtime (no versionada)
│   ├── config.json             # Config principal (incluye "auth" y "gtd_roles")
│   ├── .vapid-private.pem      # Clave VAPID para Web Push
│   ├── gmail_credentials.json  # OAuth Gmail
│   ├── gmail_token.json        # Token Gmail
│   └── telegram_chat.json      # Chat ID Telegram
├── chrome_extension/           # Extensión Chrome
├── backups/                    # Backups automáticos
└── webconfig/                  # Config Apache
```

---

## 3. Modelo de Datos (Esquema Principal)

### Tablas Core

| Tabla | Descripción | Claves Principales |
|-------|-------------|-------------------|
| `tasks` | Tareas principales | `id`, `project_id`, `folder_id`, `due_date`, `due_time`, `priority`, `recurrence_rule`, `kanban_status`, `archived`, `deleted_at` |
| `projects` | Proyectos (con tablero Kanban opcional) | `id`, `folder_id`, `name`, `archived`, `board_columns` (JSON) |
| `folders` | Carpetas jerárquicas (árbol) | `id`, `parent_id`, `name` |
| `tags` | Etiquetas con tipos | `id`, `name`, `type_id` |
| `TagsType` | Tipos de etiquetas | `id`, `name` |
| `task_tags` | N:M tareas-etiquetas | `task_id`, `tag_id` |
| `subtasks` | Subtareas de una tarea | `id`, `task_id`, `title`, `completed_at` |
| `filters` | Filtros guardados (expresiones) | `id`, `name`, `expression` |
| `recurring_task_runs` | Historial de tareas periódicas | `id`, `task_id`, `executed_at`, `next_due_date` |
| `imported_emails` | Emails importados de Gmail | `id`, `gmail_message_id`, `task_id` |
| `imported_calendar_events` | Eventos de Calendar importados | `id`, `google_event_id`, `task_id` |
| `calendar_pending_events` | Eventos pendientes de sincronizar | `id`, `google_event_id`, `state` |
| `api_tokens` | Tokens para API/extensión | `id`, `token`, `user_id`, `active` |
| `task_reminders` | Recordatorios por tarea (`reminders.py`) | `id`, `task_id`, `kind` (fixed/relative), `fixed_at_utc`, `offset_minutes`, `date_only_time` |
| `reminder_deliveries` | Envíos programados de recordatorios | `id`, `reminder_id`, `scheduled_at_utc`, `status`, `attempts` |
| `push_subscriptions` / `push_deliveries` | Suscripciones Web Push y envíos (`browser_push.py`) | `id`, endpoint, claves |
| `tag_locations` | Ubicación asociada a una etiqueta (avisos por proximidad) | `tag_id`, lat/lon, radio |
| `notification_reads` | Notificaciones leídas del centro de notificaciones | `reminder_id`, `scheduled_at_utc`, `read_at_utc`, `dismissed_at_utc` (borrada de la campana, migración 0005) |
| `auth_login_attempts` | Intentos de login (bloqueo por IP/global) | |
| `role_alert_deliveries` | Envíos de avisos automáticos por etiqueta (EnSeguimiento, Agenda) y entradas de la campana | `role`, `task_id`, `scheduled_at_utc`, `target`, `status`, `read_at_utc`, `dismissed_at_utc` |
| `weekly_reviews` | Revisiones semanales (en curso si `finished_at` es NULL) | `id`, `started_at`, `finished_at`, `checked_blocks` |

Las tablas nuevas se crean al arrancar (`ensure_schema_updates()` / `*_SCHEMA` en cada módulo); `sql/esquema.sql` puede no incluirlas.

### Relaciones Clave
- `tasks.project_id` → `projects.id` (SET NULL)
- `tasks.folder_id` → `folders.id` (SET NULL)
- `projects.folder_id` → `folders.id` (SET NULL)
- `folders.parent_id` → `folders.id` (árbol recursivo)
- `task_tags` → `tasks` + `tags` (CASCADE)

---

## 4. Funcionalidades Principales

### 4.1 Gestión de Tareas (CRUD Completo)
**Ubicación**: `gtd/views/tasks.py` rutas `/tasks/create`, `/tasks/<id>/edit`, `/tasks/<id>/delete`, `/tasks/<id>/toggle`

- **Creación rápida** (`/tasks/create`, `/tasks/quick_add`): Parser de lenguaje natural
  - Sintaxis: `Tarea @etiqueta #proyecto f:carpeta *fecha h:HH:MM ^prioridad cada frecuencia`
  - Fechas: `*hoy`, `*mañana`, `*lunes`..`*domingo`, `*+N`, `*dd-mm-aaaa`
  - Horas: `9:15` o `h:9:15`
  - Comillas: `"texto literal"` no se parsea (ej: `"marcos@udc.es"`)
- **Edición completa** (`/tasks/<id>/edit`): Formulario con todos los campos
- **Subtareas**: Gestión independiente (`subtasks.py`). Solo título, fecha y descripción. `subtask_add` acepta varias líneas en `title` (una subtarea por línea, vía `parse_subtask_lines()`): quita viñetas y admite fecha final (`15-12`, `dd/mm/aaaa`, `hoy`, `mañana` sin `*`; cualquier token de entrada rápida con `*`). La `due_date` del formulario es el valor por defecto; la descripción solo con una línea. Fecha inválida → no se crea ninguna. `completed_at` (datetime, Europe/Madrid naive) se rellena al marcarla y se muestra como `✓ dd-mm-aaaa hh:mm` (`.subtask-done-at`) en las subtareas desplegadas de home, next, proximo, project_detail y folder_detail, y como «Realizada: …» en task_edit. El abrir/cerrar del desplegable (`toggleSubtasks(id)` y botones `.js-subtasks-toggle[data-task-id]`) está solo en `static/subtasks_toggle.js` (cargado en `base.html`): guarda los ids abiertos en `sessionStorage['gtd.openSubtasks']` y los restaura al cargar. No redefinir `toggleSubtasks` en plantillas.
- **Tareas periódicas**: Recurrencia RRULE + historial de ejecuciones
- **Prioridades**: 1=Alta, 2=Media, 3=Baja, NULL=sin prioridad
- **Archivado/Borrado lógico**: `archived=1` / `deleted_at` timestamp

### 4.2 Proyectos y Carpetas
**Ubicación**: `gtd/views/projects.py`, `gtd/views/folders.py`

- **Proyectos**: Nombre, descripción, carpeta padre, archivado, tablero Kanban propio
- **Carpetas**: Árbol jerárquico ilimitado (`parent_id` recursivo)
- **Kanban por proyecto**: Columnas configurables + subcards (Agenda, Rutinas, EnEspera, Seguimiento, Sometime)
- **Arrastre (Drag & Drop)**: Tareas entre proyectos/carpetas/columnas Kanban
- **Conversión carpeta ↔ proyecto** (menú Acciones del detalle):
  - `folder_convert_to_project`: crea el proyecto con el mismo nombre en la carpeta padre, pasa las tareas (`project_id=nuevo, folder_id=NULL`) y borra la carpeta. Se niega si la carpeta tiene subcarpetas o proyectos (incluidos archivados/papelera).
  - `project_convert_to_folder`: solo proyectos activos. Crea la carpeta con el mismo nombre en la carpeta del proyecto, pasa las tareas (`folder_id=nueva, project_id=NULL`, limpia `project_board_status/order`) y borra el proyecto con `DELETE` (no papelera). Se pierden descripción y tablero.
  - Choques de nombre los rechaza la BD (`uq_folder_parent_name`, `uq_project_active_name`) → flash de error y rollback.

### 4.3 Vistas GTD Especializadas
| Vista | Ruta | Descripción |
|-------|------|-------------|
| **Inbox** | `/` | Tareas sin proyecto ni carpeta |
| **Procesar Inbox** | `/inbox/process` | Una tarea cada vez con acciones GTD y atajos de teclado (ver 4.8) |
| **Hoy** | `/today` | Tareas con fecha hoy + vencidas + completadas hoy |
| **Próximo/Agenda** | `/proximo` | Tareas con fecha futura (paginado) |
| **Semana** | `/week` | Vista semanal 7 días |
| **Próximas Acciones** | `/next` | Tareas `@NextAction` sin fecha o futura |
| **En Seguimiento** | `/tag/<id>` (tag EnSeguimiento) | Tareas con etiqueta EnSeguimiento |
| **Esperando** | `/tag/<id>` (tag EnEspera) | Tareas con etiqueta EnEspera |
| **Kanban Global** | `/kanban` | Tablero con columnas + subcards configurables |
| **Calendario** | `/calendar` | Vista mensual/semanal/día con eventos Google |
| **Dashboard** | `/dashboard` | Estado GTD (Inbox, vencidas, revisión, proyectos sin NextAction/estancados) + completadas, tendencia y enfoque (ver 4.x Dashboard) |

#### Dashboard (`gtd/views/dashboard.py`)
- **Completadas = eventos de cierre** (`completion_events_sql()`): tareas puntuales (`completed_at`) + una fila por ejecución en `recurring_task_runs` + `last_completed_at` de periódicas sin ninguna ejecución (histórico anterior a marzo 2026). El cierre final de una periódica con `max_occurrences` (rellena `completed_at` y una ejecución con la misma hora) cuenta solo como ejecución. **No usar `last_completed_at` para contar**: solo guarda la última ejecución.
- Todos los KPI, la gráfica, proyectos, etiquetas y enfoque salen de `aggregate_completions()` (pura, sin BD), así que cuadran entre sí y con `/dashboard/completed`.
- Tasa de cierre y tiempo medio hasta completar: solo puntuales. Edad media de pendientes: pendientes activas sin periódicas.
- Pendientes activas / edad / trabajo con proyecto excluyen las carpetas de `NON_ACTIVE_PROJECT_FOLDER_ROLES` (`_active_scope_sql()`); Inbox = sin proyecto ni carpeta (como `/inbox/process`); vencidas = todas las pendientes con fecha efectiva < hoy.

### 4.4 Búsqueda y Filtros
**Ubicación**: `gtd/views/search.py`, `gtd/filter_expr.py`, `templates/search.html`

- **Búsqueda multitipo**: Tareas, Proyectos, Carpetas, Etiquetas, Filtros, Archivo, Papelera
- **Fulltext** en tareas (título + notas) para términos ≥3 chars; LIKE para cortos
- **Filtros guardados** (`/filters`): Expresiones booleanas con sintaxis:
  - `@etiqueta`, `p:proyecto`, `f:carpeta`, `fr:carpeta_recursiva`, `fa:carpeta_cualquier_nivel`
  - `fecha<hoy`, `due>=+7`, `prioridad:alta`, `fecha=null`
  - Operadores: `!` (NOT), `&` (AND), `|` (OR), paréntesis

### 4.5 Revisión Semanal
**Ubicación**: `gtd/views/review.py`, `templates/review.html`

Bloques guiados:
1. **Inbox** - Procesar entradas
2. **NextActions** - Revisar acciones siguientes
3. **Agenda futuros** - Próximos 7 días + @EnSeguimiento 15 días
4. **Agenda pasados** - Tareas `@agenda` vencidas
5. **EnEspera** - Tareas etiquetadas + proyectos en carpeta EnEspera
6. **Proyectos** - Activos (excluye Rutinas, Agenda, Sometime, ADTV, Seguimiento)
7. **Checklists** - Proyectos en carpeta Checklists
8. **Resumen** - Contadores por bloque

Las etiquetas de rol se filtran con `role_tag_filter()` (canónico + alias, vía `EXISTS` para no duplicar tareas con varios alias) y la existencia del bloque con `role_tag_exists()`.

**Estado** (`gtd/weekly_review.py`, tabla `weekly_reviews`, migración `0003_revisiones_semanales`):
- Cada card de bloque lleva una casilla antes del número (`BLOCK_KEYS`; las dos cards de los bloques 3 y 7 comparten clave); marcar la primera crea una revisión en curso (`finished_at IS NULL`). Solo hay una abierta a la vez; las marcas se guardan en `checked_blocks` (claves separadas por comas).
- `POST /review/blocks/<clave>` (JSON `{"checked": bool}`) marca/desmarca; `POST /review/finish` cierra la revisión (las cerradas son el historial).
- A la derecha de las pestañas: última revisión terminada («hace X días»), progreso de la actual y botón «Terminar revisión». La checklist de la cabecera no cambia.
- Bloque 6: aviso **Proyectos sin NextAction** (`projects_without_next_action()`): proyectos activos con tareas pendientes y ninguna con la etiqueta del rol `next_action` (o alias), excluyendo las carpetas de `NON_ACTIVE_PROJECT_FOLDER_ROLES`.
- Bloque 6: aviso **Proyectos estancados** (`stalled_projects()`): proyectos activos con tareas pendientes cuya última actividad (`GREATEST` de `p.created_at` y `MAX` de `created_at`/`completed_at`/`last_completed_at` de sus tareas no borradas, archivadas incluidas) es anterior a N días. N = `stalled_project_days()` → `app.review.stalled_project_days` (14 por defecto, 1–365), editable en Admin → panel `review` (acción `save_review_settings`). Los proyectos con aviso (sin NextAction, estancados, sin acciones) no se repiten en «Proyectos activos» (`projects_without_issues`).

### 4.6 Integraciones Externas

#### Google Gmail (`gmail_import.py`)
- Importación masiva con query configurable (`label:ToGTD in:inbox`)
- Parser de asunto → tarea rápida (etiquetas, fechas, proyecto)
- Deduplicación por `gmail_message_id`
- OAuth2 con refresh token automático

#### Google Calendar (`calendar_import.py`)
- Sincronización bidireccional (tareas ↔ eventos)
- Detección de conflictos (mismo horario)
- Push notifications (webhook) + sync manual
- Estados: `none`, `synced`, `conflict`, `pending`

#### Telegram Bot (`telegram_gtdAppbot.py`)
- Comandos: `/hoy`, `/today`, `/agenda`, `/next`, `/inbox`, `/proyectos`, `/etiquetas`, `/buscar`, `/crear`, `/done`
- Creación rápida desde chat: `Tarea @etiqueta *fecha #proyecto`
- Lista de tareas con botones inline para completar
- Solo usuarios autorizados (`security.allowed_user_ids` en config)

#### Extensión Chrome (`chrome_extension/`)
- Popup con tareas: Hoy, Semana, Próximos 7 días
- Guardar pestaña activa en Inbox
- Autenticación por API Token

#### Recordatorios y notificaciones
- **Recordatorios por tarea** (`/tasks/<id>/reminders…`, `reminders.py`): a hora fija o relativos a la fecha/hora de la tarea. `send_reminders.py` (cron cada 15 min) los envía por Telegram y Web Push.
- **Web Push** (`browser_push.py`, `static/push_settings.js`, `static/sw.js`): suscripción por navegador, pruebas y gestión en `/admin/notifications`.
  - Al activar un dispositivo se elige la duración (`PUSH_DURATIONS`: 1 día, 1 mes = 30 días, para siempre) → `push_subscriptions.expires_at_utc` (NULL = sin caducidad). Los dispositivos expirados no reciben recordatorios ni pruebas (`push_usable_sql()` / `push_expired()`); volver a activar renueva la caducidad reutilizando la suscripción del navegador.
- **Avisos automáticos por etiqueta** (`gtd/role_alerts.py`, `ALERT_ROLES` = `following`, `agenda`; llamado desde `send_reminders.py` tras `run_worker`): sin crear recordatorios, avisa el día de la fecha (efectiva) de las tareas abiertas con la etiqueta del rol (o alias), 10 min antes de su hora (`TIMED_TASK_LEAD`) redondeado hacia abajo al tramo de 15 min del cron (`WORKER_INTERVAL_MINUTES`) o, sin hora, a `app.notifications.<rol>.time` (09:00); candidatas con fecha de ayer a mañana. Por rol: `enabled` (por defecto `following` sí, `agenda` no) y canales `telegram`, `browser`, `app`. Registro por (rol, tarea, momento UTC, destino `app`/`telegram`/`push:<id>`) en `role_alert_deliveries` (migración 0004): no repite, reintenta fallos 24 h y, si cambia la fecha, avisa de nuevo. La fila `app` es la entrada de la campana (`bell_items()`, leída con `read_at_utc`; `/api/notifications/read` acepta `{"alert_id": id}`). Config en Admin → Notificaciones (`save_role_alerts`).
- **Centro de notificaciones** (`/api/notifications`, `static/location_alerts.js`): en la cabecera; incluye avisos por ubicación cuando el dispositivo está cerca de una etiqueta con ubicación (`/api/location-alerts`, `tag_locations`). Cada entrada enviada lleva título de la tarea, `task_date` (fecha efectiva + hora de la tarea, `task_date_label()`), hora del aviso y leída/no leída. También `task_id`, `completed` y `toggle_url` (`task_toggle`): la campana pinta un `form` con botón `.radio` que envían `periodic_toggle_confirm.js` + `live_update.js` (sin recargar); `submitToggle` emite en `document` el evento `gtd:task-toggled` `{taskId, completed}` y la campana actualiza el estado (`row-done`) y, al completar, marca como leídas sus entradas no leídas (`markRead`). `POST /api/notifications/clear` (CSRF de la campana) marca `dismissed_at_utc` en las leídas (`notification_reads` y filas `app` de `role_alert_deliveries`) y el historial las excluye; no borra registros de envío para que el worker no repita avisos.

### 4.7 Panel de Administración (`/admin`)
**Ubicación**: `gtd/views/admin.py` (también `trash_archive.py`, `calendar_admin.py`, `notifications.py`), `templates/admin.html`

- **Paneles reordenables** por arrastre (`ADMIN_PANEL_KEYS`, orden en `config.json` → `admin.panel_order`)
- **Inicializar sistema GTD**: Crea las etiquetas/carpetas base de los roles GTD (`ensure_review_defaults()`)
- **Etiquetas GTD** y **Carpetas GTD** (paneles `gtd-role-tags` y `gtd-role-folders`, acción `save_gtd_roles` con `kind`=`tags`|`folders`; cada uno guarda solo su parte de `gtd_roles`): qué etiqueta/carpeta cumple cada rol (ver sección 7)
- **Tokens API**: Generar/revocar tokens para extensión
- **Configuración Kanban**: Columnas + Subcards (carpeta raíz + tag_key)
- **Paginación**: Por vista (agenda, search, tags, folders, filters, projects, nextactions, archive)
- **Comportamiento NextAction**: Auto-promoción al completar
- **Backup/Restore**: SQL + JSON
- **Ejecutar SQL**: Consolas directas (solo admin)

### 4.8 Procesar Inbox (`/inbox/process`)
**Ubicación**: `gtd/views/inbox.py` funciones `inbox_process`, `inbox_process_action`, `api_inbox_create_destination`; `templates/inbox_process.html`

- Muestra la tarea más antigua del Inbox sin completar; se puede corregir el título antes de decidir.
- Campos: destino en dos desplegables (`#ipDestType` carpeta (por defecto)/proyecto y `#ipDestItem`, que el JS rellena con «Sin destino» más las opciones del tipo elegido y envía como `destination=folder:<id>|project:<id>`) y fecha.
- Botón «＋» junto al destino: ventana `#ipNewDestDialog` (tipo, nombre y carpeta padre / carpeta del proyecto, opcional) que llama a `POST /api/inbox/destinations` (`{type: folder|project, name, parent_id}` → `{ok, type, value: "folder:<id>"|"project:<id>", label}`; nombre vacío, tipo o carpeta inválidos, carpeta duplicada en el mismo padre o proyecto activo con ese nombre → 400) y deja lo creado seleccionado como destino sin recargar.
- Acciones (`POST /inbox/process/<id>`, campo `action`), con atajo de teclado:
  `h` hecho (<2 min) · `n` añadir @NextAction · `d` delegar (@EnEspera) · `p` programar (fecha) · `m` mover al destino · `a` carpeta Sometime · `j` convertir en proyecto · `b` papelera · `s` saltar.
- Convertir en proyecto (`action=project`, `_convert_inbox_task_to_project()`): proyecto con el título (editado) de la tarea y sus notas como descripción, en la carpeta destino o sin carpeta (destino proyecto → error; nombre de proyecto activo existente → error). Textarea `steps` con `parse_subtask_lines()` (una línea por paso, fecha final opcional; fecha inválida → no se crea nada): cada paso es una tarea del proyecto, la primera con la etiqueta del rol `next_action`, y la original va a la papelera. Sin pasos, la tarea original se mueve al proyecto con `next_action`.
- También desde Editar tarea: `POST /tasks/<id>/convert_to_project` (`task_convert_to_project()` en `gtd/views/tasks.py`, reutiliza `_convert_inbox_task_to_project()`), campos `name`, `folder_id` (opcional) y `steps`; solo tareas abiertas (completada → error, en papelera → 404). Éxito → detalle del proyecto; error → vuelve a la edición con `next`.
- NextAction/Delegar/Programar mueven también al destino si se indica; si no, la tarea sigue en el Inbox y se marca como saltada para no repetirla.
- Las tareas saltadas se guardan en `session["inbox_process_skip"]`; `?restart=1` las reinicia.
- Acceso: botón «▶ Procesar Inbox» en `/` y tecla global `e`.
- Completar usa `complete_nonrecurring_task()` (el mismo helper que `/tasks/<id>/toggle` y la API de la extensión) o `complete_recurring_task_run()` si es periódica.

---

## 5. Rutas Principales (Endpoints)

### Vistas Web (HTML)
```
GET  /                      → Inbox (home)
GET  /inbox/process         → Procesar Inbox (?restart=1 reinicia saltadas)
GET  /today                 → Tareas de hoy
GET  /proximo               → Agenda/Próximas acciones
GET  /week                  → Vista semanal
GET  /next                  → NextActions
GET  /kanban                → Kanban global
GET  /calendar              → Calendario
GET  /dashboard             → Dashboard KPIs (?days=7|30|90)
GET  /dashboard/completed   → Completadas (?period=today|week|month|days&days=N)
GET  /dashboard/pending-active → Pendientes activas (sin carpetas de roles)
GET  /dashboard/overdue     → Pendientes vencidas (fecha efectiva < hoy)
GET  /projects              → Lista proyectos
GET  /projects/<id>         → Detalle proyecto + Kanban
GET  /folders               → Lista carpetas
GET  /folders/<id>          → Detalle carpeta
GET  /tags                  → Lista etiquetas
GET  /tags/<id>             → Detalle etiqueta
GET  /filters               → Lista filtros
GET  /filters/<id>          → Ejecutar filtro
GET  /search                → Búsqueda multitipo
GET  /review                → Revisión semanal
POST /review/blocks/<clave> → Marcar/desmarcar bloque de la revisión (JSON)
POST /review/finish         → Terminar la revisión en curso
GET  /archive               → Tareas/proyectos archivados
GET  /trash                 → Papelera (solo admin)
GET  /import                → Importar Gmail
GET  /admin                 → Panel admin
GET  /manual/...            → Documentación integrada
```

### API / Acciones (POST)
```
POST /tasks/create              → Crear tarea rápida
POST /tasks/quick_add           → Crear desde proyecto/carpeta
POST /tasks/<id>/edit           → Editar tarea
POST /tasks/<id>/delete         → Borrar (papelera)
POST /tasks/<id>/toggle         → Completar/Descompletar
POST /tasks/<id>/postpone       → Posponer (+1d, +1w, fecha)
POST /tasks/<id>/unarchive      → Desarchivar
POST /tasks/<id>/reminders      → Crear recordatorio (+ /edit, /delete, /preview)
POST /inbox/process/<id>        → Acción de procesado (done|next|delegate|schedule|move|someday|project|delete|skip)
POST /projects/create           → Crear proyecto
POST /projects/<id>/edit        → Editar proyecto
POST /projects/<id>/archive     → Archivar proyecto
POST /projects/<id>/move        → Mover proyecto a carpeta
POST /folders/create            → Crear carpeta
POST /folders/<id>/rename       → Renombrar carpeta
POST /folders/<id>/move         → Mover carpeta
POST /folders/<id>/delete       → Borrar carpeta
POST /tasks/<id>/convert_to_project   → Convertir tarea en proyecto (desde Editar tarea)
POST /folders/<id>/convert_to_project → Convertir carpeta en proyecto
POST /projects/<id>/convert_to_folder → Convertir proyecto en carpeta
POST /filters                   → Crear/editar filtro
POST /filters/<id>/delete       → Borrar filtro
POST /tags/create               → Crear etiqueta
POST /tags/<id>/edit            → Editar etiqueta
POST /inbox/archive_completed_tasks → Archivar completadas Inbox
POST /folders/<id>/archive_completed_tasks → Archivar completadas carpeta
```

### API REST (JSON)
```
GET  /api/extension/tasks              → Tareas para extensión (hoy/semana/7d)
POST /api/extension/tasks/<id>/toggle  → Toggle completado
POST /api/tasks/<id>/move              → Mover tarea (project/folder)
POST /api/inbox/destinations          → Crear carpeta o proyecto desde Procesar Inbox
POST /api/tasks/<id>/kanban_status     → Cambiar columna Kanban
POST /api/tasks/<id>/add_tag           → Añadir etiqueta
POST /api/tasks/<id>/remove_tag        → Quitar etiqueta
POST /api/kanban/panels                → CRUD paneles Kanban
POST /api/kanban/columns               → CRUD columnas Kanban
POST /api/projects/<id>/board/...      → Kanban por proyecto
POST /api/sidebar/filters/order        → Ordenar filtros sidebar
POST /api/sidebar/tags/order           → Ordenar etiquetas sidebar
POST /admin/api_tokens                 → CRUD tokens API
POST /admin/push/...                   → Web Push (key, subscribe, test, status…)
GET  /api/notifications                → Centro de notificaciones (+ POST /read, POST /clear)
GET  /api/location-alerts              → Etiquetas con ubicación para avisos
```

### Webhooks / Callbacks
```
GET  /admin/google_oauth/callback      → OAuth Google (Admin)
GET  /calendar/sync                    → Sync manual Calendar
POST /calendar/sync                    → Push notification Calendar
```

---

## 6. Parser de Entrada Rápida (Quick Entry)

**Ubicación**: `gtd/quick_entry.py`. `parse_quick_entry(texto) -> QuickEntry` es la cadena completa (prioridad → fecha → hora → recurrencia → `parse_task_quick_entry`) que usan `/tasks/create` y `/tasks/quick_add`. `parse_task_quick_entry` (etiquetas/proyecto/carpeta/título) la reutilizan también editar tarea, Calendar y Gmail, así que todas las rutas aplican las mismas reglas. Tests: `tests/test_quick_entry.py`.

**Texto literal**: lo que va entre comillas y las URLs (`http(s)://…`, `www.…`) no se interpreta (`_mask_quoted_text`). **Etiquetas** (`QUICK_TAG_RE`, también en `parse_tags_csv`): cualquier carácter salvo espacio/@/#, incluidos emojis y puntos internos; la puntuación final no forma parte del nombre. Palabras como «mañana» o «3/4» sin `*` se interpretan como fecha. El bot de Telegram tiene su propio parser (`telegram_gtdAppbot.py`, `TAG_RE` restringida).

### Sintaxis Completa
```
Tarea @etiqueta1 @etiqueta2 #proyecto f:carpeta *fecha h:HH:MM ^prioridad cada frecuencia
```

### Tokens Soportados

| Token | Ejemplo | Descripción |
|-------|---------|-------------|
| `@etiqueta` | `@NextAction` | Etiqueta (sin espacios) |
| `#proyecto` | `#MiProyecto` o `#"Proyecto con espacios"` | Proyecto (crea si no existe) |
| `f:carpeta` | `f:Trabajo` o `f:"Carpeta con espacios"` | Carpeta destino |
| `*hoy` | `*hoy` | Fecha = hoy |
| `*mañana` | `*mañana` | Fecha = mañana |
| `*lunes`..`*domingo` | `*miércoles` | Próximo día de semana (futuro estricto) |
| `*+N` | `*+3` | Dentro de N días |
| `*dd-mm` | `*25-12` | Fecha día/mes (año actual) |
| `*dd-mm-aaaa` | `*25-12-2025` | Fecha completa |
| `HH:MM` | `9:15` o `20:00` | Hora (sin prefijo) |
| `h:HH:MM` | `h:9:15` | Hora (con prefijo) |
| `^alta\|media\|baja` | `^alta` | Prioridad |
| `cada día\|semana\|mes\|año\|laboral` | `cada semana` | Recurrencia RRULE |
| `"texto"` | `"marcos@udc.es"` | Texto literal (no se parsea) |

### Reglas de Parseo
1. **Orden**: Prioridad → Fecha → Hora → Recurrencia → Proyecto → Carpeta → Etiquetas
2. **Comillas**: Protegen contenido de parseo; se eliminan del título final
3. **Días de semana**: Siempre futuro (si hoy es lunes, `*lunes` = la semana siguiente)
4. **Hora**: Acepta `9:15` y `h:9:15` indistintamente

---

## 7. Roles GTD (etiquetas y carpetas especiales, configurables)

**Ubicación**: `gtd_roles.py` (definición y resolución) + helpers en `gtd/roles.py` + paneles Admin «Etiquetas GTD» y «Carpetas GTD».

Cada rol se resuelve a una lista de nombres: el primero es el **canónico** (el que se crea/asigna) y el resto son **alias** reconocidos. Valores por defecto:

| Tipo | Rol | Por defecto | Uso |
|------|-----|-------------|-----|
| Etiqueta | `next_action` | `NextAction` | Vista `/next`, contador sidebar, promoción automática en proyectos, review, procesar Inbox |
| Etiqueta | `following` | `EnSeguimiento` | Review: seguimiento 15 días |
| Etiqueta | `agenda` | `agenda` | Review agenda; se añade a eventos importados de Calendar |
| Etiqueta | `waiting` | `EnEspera` | Review EnEspera; acción «Delegar» del Inbox |
| Etiqueta | `periodic` | `Periodica`, `Periódica`, `Periodicas`, `Periódicas` | Historial periódico; excluidas de archivados/borrados automáticos |
| Carpeta | `agenda` | `Agenda 🗃️`, `🗃️ Agenda`, `Agenda` | Subcard Kanban; excluida de proyectos activos |
| Carpeta | `routines` | `♲ Rutinas`, `Rutinas` | Review rutinas; excluida de proyectos activos |
| Carpeta | `waiting` | `EnEspera` | Review: proyectos en espera |
| Carpeta | `following` | `Seguimiento` | Review; excluida de proyectos activos |
| Carpeta | `someday` | `Sometime` | Review SomeTime; acción «Algún día» del Inbox |
| Carpeta | `adtv` | `ADTV` | Review; excluida de proyectos activos |
| Carpeta | `not_this_week` | `🔜 EstaSemanaNo` | Review |
| Carpeta | `checklists` | `✅ Checklists` | Review checklists |

Las carpetas incluyen siempre sus subcarpetas. Las comparaciones de nombres no distinguen mayúsculas.

**Helpers en `gtd/roles.py`** (cacheados por petición en `g._gtd_roles`):
`role_tag(role)`, `role_tag_names(role)`, `role_tag_sql_names(role)` (variantes en minúsculas con/sin tildes), `role_tag_filter(role, task_alias='t')` (cláusula `AND EXISTS (...)` + params con todos los alias), `role_tag_exists(role)` (alguna etiqueta del rol existe), `role_tag_id(role)` (crea si falta), `task_has_role_tag(task_id, role)`, `role_folder(role)`, `role_folder_names(role)`, `role_folder_row(role)`, `role_folder_rows(role)`, `role_folder_exists(role)`, `role_folder_tree_ids(role)`, `non_active_project_folder_ids()` (roles en `NON_ACTIVE_PROJECT_FOLDER_ROLES`).

**Plantillas**: `R_TAG.<rol>` y `R_FOLDER.<rol>` (nombre canónico) vía `inject_common`.

**Reglas al tocar código**: no escribir nombres como `"NextAction"` o `"Sometime"` en el código; usar los helpers. Para un rol nuevo, añadirlo a `TAG_ROLES`/`FOLDER_ROLES` en `gtd_roles.py` (aparece solo en Admin). Cambiar un rol en Admin **no** renombra la etiqueta/carpeta existente.

**Pendiente**: `telegram_gtdAppbot.py` (`/nextactions`) aún usa `"NextAction"` literal (fichero propiedad de root). Los valores por defecto de columnas/subcards del Kanban (`DEFAULT_KANBAN_SUBCARDS`, `DEFAULT_CONFIG["kanban"]`) son configuración propia del Kanban, no roles. Algunos textos de ayuda (placeholders, manual) siguen mostrando `@NextAction` como ejemplo.

---

## 8. Kanban (Global y por Proyecto)

### Kanban Global (`/kanban`)
- **Columnas configurables** (Admin): Por defecto Próximo/En proceso/Esperando
- **Subcards** (Admin): Agrupación por carpeta raíz o etiqueta
  - Agenda (carpeta `Agenda 🗃️` o tag `agenda`)
  - ♲ Rutinas (carpeta `♲ Rutinas`)
  - EnEspera (carpeta `EnEspera`)
  - Seguimiento (carpeta `Seguimiento`)
  - Sometime (carpeta `Sometime`)
- **Drag & Drop**: Tareas entre columnas + reorden columnas

### Kanban por Proyecto (`/projects/<id>`)
- Tablero independiente por proyecto
- Columnas definidas en `projects.board_columns` (JSON)
- Estados de tarea: `project_board_status`, `project_board_order`

---

## 9. Configuración (`instance/config.json`)

Solo se guardan en `gtd_roles` los roles que difieren del valor por defecto (cadena, lista o "a, b").

```json
{
  "db": { "host", "port", "user", "password", "database", "charset" },
  "app": {
    "timezone": "Europe/Madrid",
    "title": "GTD App",
    "calendar_sync": { "calendar_id": "email@gmail.com" },
    "pagination": { "agenda_per_page": 25, "search_per_page": 25, ... },
    "behavior": { "promote_nextaction_on_complete": true },
    "review": { "stalled_project_days": 14 }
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
| Añadir vista nueva | módulo de `gtd/views/` del área (o uno nuevo, añadido a `gtd/views/__init__.py`) con `@app.route` + `templates/nueva.html` |
| Cambiar parser tareas | `gtd/quick_entry.py` (`parse_quick_entry`, `extract_*_from_quick`) + `tests/test_quick_entry.py` |
| Nuevo token fecha/hora | `gtd/quick_entry.py` `DATE_TOKEN_RE`, `TIME_TOKEN_RE`, `parse_due_token`, `parse_due_time_token` |
| Nueva etiqueta/carpeta especial | `gtd_roles.py` (`TAG_ROLES`/`FOLDER_ROLES`) + usar `role_tag()`/`role_folder_*()` de `gtd/roles.py` |
| Procesar Inbox | `gtd/views/inbox.py` `inbox_process*` + `templates/inbox_process.html` |
| Completar tarea (NextAction/promoción) | `gtd/tasks_ops.py` `complete_nonrecurring_task()` |
| Cambiar el esquema de BD | `.venv/bin/python migrate.py new "descripción"` → editar `migrations/NNNN_*.py` |
| Login / TOTP | `auth.py` + `manage_auth.py` |
| Recordatorios / push | `reminders.py`, `send_reminders.py`, `browser_push.py` |
| Cambiar Kanban default | `gtd/config.py` `DEFAULT_KANBAN_SUBCARDS`, `DEFAULT_CONFIG["kanban"]` |
| Nueva integración | Nuevo archivo `*_import.py` + rutas en `gtd/views/` |
| Cambiar BD | migración en `migrations/` (ver arriba); `sql/esquema.sql` es la base para instalaciones nuevas |
| Estilos UI | `static/style.css` |
| JS drag&drop | `templates/base.html` (script al final) |
| Documentación usuario | `templates/manual/*.html` + `README.md` |

---

## 11. Convenciones y Patrones del Código

### Organización del código
- `gtd/` está por capas: cada módulo solo importa de los anteriores (lista en `gtd/__init__.py`). Las vistas no se importan entre sí salvo excepciones; la lógica compartida va en un módulo no-vista.
- Imports explícitos (`from gtd.db import q, q1`), sin `import *`. Los endpoints conservan sus nombres sin prefijo (no son Blueprints), así que `url_for('home')` sigue funcionando.

### Base de Datos
- **Helpers** (`gtd/db.py`): `q(sql, params)` → List[Dict], `q1(sql, params)` → Dict|None, `exec_sql(sql, params)` → lastrowid
- **Transacciones**: `commit()` / `rollback()` explícitos
- **Conexión**: `db()` → `g.db_conn` (por request, `teardown_request` cierra)
- **Timezone**: Siempre `Europe/Madrid` (`_today_madrid()`)
- **Horas (`due_time`)**: pymysql devuelve TIME como `timedelta` y `str()` no rellena con ceros ("9:15:00"). En plantillas usar el filtro `{{ t.due_time|hhmm }}` (`format_hhmm` en `gtd/utils.py`, "" si no hay hora); nunca `(x|string)[:5]`.
- **Migraciones** (`gtd/schema.py`, `migrations/`, `migrate.py`): ficheros `NNNN_descripcion.py` con `upgrade(ctx)` (`ctx.exec_sql/q/q1`), registrados en `schema_migrations`. Se aplican las pendientes en la primera petición de cada proceso (con `GET_LOCK`) o con `migrate.py up`. El DDL de MySQL hace commit implícito: escribirlas idempotentes (`IF NOT EXISTS`). `0001_baseline` es el antiguo `ensure_schema_updates`.

### Seguridad
- **Login global**: `auth.py` (`init_auth`) protege toda la app con contraseña + TOTP si `auth.enabled` es true; bloqueo por intentos fallidos (IP y global); la `secret_key` de `config.json` prevalece sobre `GTD_SECRET_KEY`
- **Admin**: Variable de entorno `GTD_ADMIN_PASSWORD` (requerida para `/admin`; además del login)
- **API Tokens**: Bearer token + validación BD (`require_api_token` decorator)
- **Telegram**: `security.allowed_user_ids` en config
- **SQL Injection**: Siempre parámetros `%s` (pymysql), nunca f-strings en SQL

### Frontend
- **Drag & Drop**: HTML5 nativo + `data-drag-type`, `data-drop-type`, `data-target-id`
  - En la barra lateral, mantener el arrastre ~600 ms sobre una carpeta colapsada con hijos la expande (`maybeExpandFolder`, `EXPAND_DELAY_MS` en `base.html`)
- **Atajos globales** (`base.html`, al final): `i` Inbox, `e` procesar Inbox, `h` hoy, `w` semana, `n` next, `x` próximo, `k` kanban, `p` proyectos, `c` carpetas, `t` etiquetas, `f` filtros, `q` buscar, `+` nueva tarea. Una página puede capturarlos antes con un listener en `window` en fase de captura (ver `inbox_process.html`)
- **JS común**: En `base.html` (funciones `postJson`, `payloadFromTransfer`, `targetAccepts`)
- **Actualización sin recargar** (`static/live_update.js`, `window.gtdLive`): completar (`periodic_toggle_confirm.js` envía el toggle por `fetch` con `X-Requested-With: fetch` y `task_toggle` responde JSON), soltar etiqueta sobre tarea, soltar en la barra lateral (tarea/proyecto/carpeta), arrastre en Kanban y tablero de proyecto. Actualiza el DOM: clase `row-done`, etiquetas en los contenedores `[data-task-tags="<id>"]` (`data-tag-style="pill"` en el tablero), contadores `[data-sidebar-count]`, nodos del árbol lateral.
  - `window.GTD_VIEW_SCOPE` (desde `view_scope` en `home`, `folder_detail`, `project_detail`): ubicaciones que muestra la vista; si una tarea/proyecto se mueve fuera, su fila se quita. `null` = la vista no filtra por ubicación.
  - Las respuestas JSON incluyen `counts` (`inject_sidebar_counts`). Se recarga (`gtdLive.reload()`, conserva scroll de página y barra lateral) solo si `task_toggle` devuelve `reload: true` (periódica o promoción de NextAction) o si el Kanban no puede reproducir el resultado (varias cards, subgrupo inexistente).
  - Al añadir una vista con filas de tareas: marcar el contenedor de etiquetas con `data-task-tags="{{ t.id }}"` y usar el formulario estándar a `task_toggle`.
- **Clases CSS**: `.js-draggable-task`, `.js-drop-target`, `.dnd-dragging`, `.dnd-drop-active`
- **Caché de estáticos**: `static/sw.js` sirve los estáticos *cache-first*; las peticiones a `api/` van siempre a red y nunca se cachean (p. ej. el autocompletado de etiquetas/proyectos/carpetas). Al cambiar un CSS/JS hay que subir su versión en la URL (`style.css` con `v=N` en `base.html`, scripts con `?v=N`); si no, los clientes con la PWA siguen usando la copia cacheada.

### Testing / Calidad
- Tests en `tests/` con `unittest` (pytest no está instalado). Todos: `.venv/bin/python -m unittest discover -s tests -t .` · uno: `.venv/bin/python -m unittest tests/test_x.py` · JS (scripts sueltos con `assert`, uno por proceso: `node tests/test_*.js` solo ejecutaría el primero): `for f in tests/test_*.js; do node "$f" || exit 1; done` · uno: `node tests/test_x.js`
- **Parchear en tests**: los módulos importan helpers por nombre, así que `patch.object(gtd.db, "q")` no basta. Usar `tests.support.patch_all("q", ...)`, que parchea el nombre en todos los módulos de `gtd` (context manager o `start()/stop()`).
- Cubren: login/TOTP, parser de entrada rápida (`test_quick_entry*.py`), migraciones, recordatorios, notificaciones, ubicación, roles GTD, alias de roles en la revisión (`test_role_aliases.py`), conversión carpeta↔proyecto (`test_folder_project_convert.py`), alta de subtareas en bloque (`test_subtasks_bulk.py`), convertir en proyecto al procesar el Inbox (`test_inbox_process_project.py`) y desde Editar tarea (`test_task_convert_to_project.py`), proyectos estancados y su ajuste en Admin (`test_weekly_review.py`), métricas del dashboard (`test_dashboard.py`), estado de los desplegables de subtareas (`test_subtasks_toggle.js`)
- Los tests que hacen peticiones HTTP deben desactivar el login (`patch.object(auth, "get_auth_cfg", return_value={})`): si `instance/config.json` tiene `auth.enabled`, `require_login()` responde 401 antes de llegar a la ruta.
- Validación rápida: `.venv/bin/python -c "import app"` (importa y registra todo)
- Logs: `print()` en scripts CLI, `flash()` en web

---

## 12. Scripts Auxiliares

| Script | Propósito |
|--------|-----------|
| `backup_app.sh` | Backup BD + archivos (cron diario) |
| `calendar_import.py` | Sync manual Calendar (CLI) |
| `gmail_import.py` | Import manual Gmail (CLI) |
| `oauth_generate_token.py` | Generar token OAuth inicial |
| `send_today.py` | Enviar resumen diario (Telegram/email) |
| `send_reminders.py` | Envía recordatorios pendientes (cron cada 15 min) |
| `manage_auth.py` | Configurar login (contraseña, TOTP, activar/desactivar, desbloquear) |
| `maintenance_null_priorities.py` | Limpieza prioridades NULL |
| `subtasks.py` | Rutas y helpers de subtareas (registrado desde `gtd/common.py`) |
| `telegram_gtdAppbot.py` | Bot Telegram (systemd service) |

---

## 13. Despliegue (Producción)

- **Docker**: `Dockerfile` + `docker-compose.yml` (app + MariaDB)
- **Apache**: `webconfig/apps-SSL.conf` (mod_wsgi + SSL Let's Encrypt)
- **Systemd**: Servicios para `telegram_gtdAppbot.py` y `calendar_import.py` (autosync)
- **Backups**: Cron diario → `backups/gtd_backup_YYYYMMDD_HHMMSS.sql`
- **Cron**: `send_reminders.py` cada 15 min
- **Despliegue de cambios**: `.venv/bin/python migrate.py up` (si hay migraciones nuevas) y `touch wsgi.py`
- **Variables entorno**: `GTD_SECRET_KEY`, `GTD_ADMIN_PASSWORD`, `GTD_GMAIL_QUERY`

---

## 14. Puntos de Extensión Comunes

1. **Nueva vista de tareas**: Copiar `proximo.html` → nueva template + ruta en `gtd/views/lists.py` con query similar
2. **Nuevo tipo de recurrencia**: Añadir a `RECURRENCE_PATTERNS` + manejar en `recurring_effective_due_sql()`
3. **Nueva integración OAuth**: Seguir patrón `calendar_import.py` / `gmail_import.py`
4. **Nueva columna Kanban**: Admin → Kanban → añadir columna (key, label, tag_name)
5. **Nueva subcard Kanban**: Admin → Subcards → añadir (label, folder_name, tag_key)
6. **Nuevo filtro sidebar**: `templates/partials/sidebar_filters.html` + JS en `base.html`

---

## 15. Referencias Rápidas (Greps Útiles)

```bash
# Todas las rutas (y en qué módulo están)
grep -rn "@app.route" gtd/views/

# Dónde está definida una función
grep -rn "^def nombre_funcion" gtd/

# Parser fecha/hora
grep -n "def " gtd/quick_entry.py

# Roles GTD (etiquetas/carpetas especiales)
grep -rn "role_tag\|role_folder" gtd/

# Kanban
grep -n "def " gtd/kanban_board.py gtd/views/kanban.py

# Drag & drop JS
grep -n "data-drag-type\|data-drop-type\|js-draggable-task\|js-drop-target" templates/*.html

# Configuración
grep -rn "cfg_int\|load_config\|save_config" gtd/ | head

# Estado de migraciones
.venv/bin/python migrate.py status
```

---

*Documento de contexto para LLM - GTD App · actualizado 2026-11-25*