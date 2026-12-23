# Decisiones de arquitectura de GTDApp

> Cada registro explica una decisión técnica de GTDApp.

Consulta el [Blueprint](programming.blueprint.md) para el contexto técnico.

## ADR 0001 · Flask y MySQL en un servidor propio

**Contexto** Una sola persona usa la app. Los datos deben estar bajo su control. El servidor es pequeño (Raspberry Pi).

**Decisión** Flask + Jinja2 + JavaScript sin frameworks, con MySQL/MariaDB, servido por Apache + mod_wsgi o Docker.

**Razón** Pocas dependencias, sin paso de compilación y fácil de copiar con `mysqldump`.

**Consecuencia** Despliegue sencillo. No hay componentes reactivos, así que `live_update.js` hace la actualización parcial del DOM.

## ADR 0002 · Paquete `gtd/` por capas, sin Blueprints

**Contexto** `app.py` creció hasta ser difícil de mantener.

**Decisión** Dividir el código en `gtd/`, un módulo por área. Cada módulo solo importa de los anteriores. Los endpoints conservan sus nombres sin prefijo.

**Razón** Evitar importaciones circulares y no romper ningún `url_for`.

**Consecuencia** Los tests deben parchear los nombres en todos los módulos (`tests.support.patch_all`).

## ADR 0003 · Migraciones versionadas e idempotentes

**Contexto** `ensure_schema_updates()` cambiaba el esquema sin registro. El DDL de MySQL hace commit implícito.

**Decisión** Migraciones `migrations/NNNN_*.py` registradas en `schema_migrations`, con `IF NOT EXISTS`. Se aplican en la primera petición (con `GET_LOCK`) o con `migrate.py up`.

**Razón** Una migración que falla a mitad se puede repetir sin error.

**Consecuencia** `sql/esquema.sql` debe regenerarse con cada migración nueva para incluirla y marcarla como aplicada (`tests/test_schema_sql.py` lo comprueba).

## ADR 0004 · Roles GTD configurables

**Contexto** Los nombres de etiquetas y carpetas especiales (NextAction, Sometime…) estaban fijos en el código.

**Decisión** Cada rol tiene un nombre canónico y alias en `instance/config.json`. El código usa los helpers de `gtd/roles.py`.

**Razón** El usuario puede renombrar sus etiquetas sin tocar el código.

**Consecuencia** Está prohibido escribir nombres de rol en el código. El bot de Telegram aún no cumple esta regla ([I0001](../../ISSUELOG.md#i0001-bot-de-telegram-con-parser-y-rol-propios)).

## ADR 0005 · Login propio con contraseña y TOTP

**Contexto** La app está expuesta a Internet y la usa una sola persona.

**Decisión** Login propio (`auth.py`) con contraseña + TOTP y bloqueo por intentos. Una contraseña de admin aparte protege `/admin`.

**Razón** Sin proveedor externo de identidad y con segundo factor.

**Consecuencia** La extensión y el feed ICS usan API Tokens con el prefijo `/api/extension/`.

## ADR 0006 · Documentación AIDD visible en Admin

**Contexto** La documentación técnica estaba en `contexto/` y solo se leía en el repositorio.

**Decisión** Documentos AIDD en la raíz y en `docs/`. El contexto pasa a `docs/programming/contexto/`. Un visor en `/admin/docs` los convierte con Markdown y dibuja Mermaid con la CDN de jsDelivr.

**Razón** El propietario consulta la documentación desde la app. Una lista blanca de rutas evita servir código o configuración.

**Consecuencia** Nueva dependencia `Markdown`. Los diagramas necesitan acceso a la CDN. Un test comprueba que los enlaces relativos de los documentos llevan a algún sitio.

## ADR 0007 · Festivos con caché de solo lectura

**Contexto** `cada laboral` caía en festivos. Los festivos nacionales y autonómicos están en Nager.Date (API abierta); los locales no.

**Decisión** `gtd/holidays.py` guarda Nager.Date en `instance/holidays.json` y añade las fechas manuales de `app.holidays.extra`. Las consultas solo leen la caché. Descargan Admin («Guardar» y «Refrescar») y el cron de `send_reminders.py` (año actual y siguiente, solo si faltan).

**Razón** Una petición web o un test nunca esperan a la red. Sin conexión, la app sigue con lunes a viernes y las fechas manuales.

**Consecuencia** Un año sin descargar no tiene festivos de Nager.Date hasta el siguiente pase del cron. La caché no entra en las copias de la BD, pero se puede volver a descargar.

## ADR 0008 · Historial de tareas con triggers de BD

**Contexto** Las métricas de flujo (tiempo en el Inbox, aplazamientos, fiabilidad del plan) necesitan saber cuándo cambió cada tarea. Las tareas se escriben desde 16 archivos, incluido el bot de Telegram (propiedad de root) y los importadores.

**Decisión** Tabla `task_events` escrita solo por triggers AFTER INSERT/UPDATE en `tasks` y AFTER INSERT en `recurring_task_runs`. Eventos: `created`, `moved`, `due_changed`, `completed`, `reopened`, `run`.

**Razón** Un trigger captura todas las vías de escritura sin tocar su código ni depender de que cada vía llame a un helper.

**Consecuencia** Los tests simulan la BD y solo comprueban el SQL de los triggers; la migración se probó en la BD real dentro de una transacción revertida. Las acciones de claves foráneas no generan eventos. `sql/esquema.sql` debe incluir los triggers.
