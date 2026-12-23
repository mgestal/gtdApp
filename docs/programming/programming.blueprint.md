# Blueprint técnico de GTDApp

> Este Blueprint describe la tecnología y los componentes principales de GTDApp.

El [contexto técnico](contexto/app_context.md) tiene el detalle: rutas, tablas, roles, parser y reglas que no se pueden romper.

## Stack técnico

| Capa | Tecnología | Versión | Razón |
|---|---|---|---|
| Backend | Python + Flask | 3.13 / Flask 3.0 | Ligero y fácil de alojar en una Raspberry Pi |
| Base de datos | MySQL / MariaDB (InnoDB) + PyMySQL | MySQL 8.0 en Docker | FULLTEXT, transacciones y copias con `mysqldump` |
| Frontend | Jinja2 + JavaScript sin frameworks | ES6+ | Sin paso de compilación |
| Servidor | Apache + mod_wsgi, o Docker | — | Despliegue en un servidor propio |
| Notificaciones | python-telegram-bot, pywebpush | 20.7 / 2.1 | Avisos en móvil y navegador |
| Google | google-api-python-client + OAuth2 | 2.100 | Gmail y Calendar |
| Documentación | Markdown | 3.7 | Visor de documentos en Admin |
| Datos abiertos | Nager.Date (API pública, sin clave) | v3 | Festivos nacionales y autonómicos |

## Arquitectura

Consulta el [diagrama de arquitectura](architecture.diagram.md) y las [decisiones](ADR.md).
Consulta el [diagrama de dominio](../product/domain.diagram.md) para las reglas de negocio y la integridad de los datos.

### Aplicación web (`app.py`, `gtd/`)

- Responsabilidad: todas las páginas y la API JSON.
- Interfaz: rutas HTTP en `gtd/views/`, un módulo por área. Sin Blueprints de Flask.
- Regla: `gtd/` va por capas. Un módulo solo importa de los anteriores (orden en `gtd/__init__.py`).

### Datos (`gtd/db.py`, `migrations/`)

- Responsabilidad: acceso a la BD y evolución del esquema.
- Interfaz: `q`, `q1`, `exec_sql`, `commit`, `rollback`. Migraciones `NNNN_*.py` con `migrate.py`.
- Historial: triggers de BD escriben `task_events` (ver el ADR 0008 en [decisiones](ADR.md)).

### Procesos en segundo plano

- Responsabilidad: recordatorios, avisos, sincronización y bot.
- Interfaz: `send_reminders.py` (cron cada 15 min), `calendar_import.py` y `telegram_gtdAppbot.py` (systemd), `backup_app.sh` (cron diario).

### Clientes externos

- Responsabilidad: capturar y consultar tareas fuera de la web.
- Interfaz: extensión de Chrome y feed ICS con API Token (`/api/extension/…`), bot de Telegram, PWA con service worker.

### Festivos (`gtd/holidays.py`)

- Responsabilidad: saber qué días son festivos para `cada laboral` y la marca «festivo».
- Interfaz: `is_holiday()` y `holidays_between()` leen solo la caché `instance/holidays.json`. `refresh_holidays()` (Admin) y `ensure_cached()` (cron) la descargan de Nager.Date. Ver el ADR 0007 en [decisiones](ADR.md).

### Documentación del proyecto (`gtd/views/project_docs.py`)

- Responsabilidad: mostrar a admin los documentos AIDD.
- Interfaz: `/admin/docs` y `/admin/docs/<ruta>`. Solo sirve `ROOT_DOCS` y `docs/`.

## Desarrollo local

- Arranca el sistema con `.venv/bin/python app.py` (o `docker compose up -d`).
- Instala las dependencias con `.venv/bin/pip install -r requirements.txt`. No hay paso de compilación.
- Comprueba que la app carga con `.venv/bin/python -c "import app"`.

## Requisitos

Usa la [plantilla de Spec](specs/id.slug.spec.md) para definir cada función y sus restricciones de calidad. Las Features especifican el comportamiento.

<!-- List only quality constraints that apply to the whole system, in EARS. Keep existing IDs. -->

- `B1` El sistema DEBE usar parámetros `%s` en todas las consultas SQL con datos del usuario.
- `B2` El sistema DEBE pedir login (contraseña + TOTP) en todas las rutas, salvo `/api/extension/` con API Token, si `auth.enabled` está activo.
- `B3` El sistema DEBE pedir la contraseña de admin (`GTD_ADMIN_PASSWORD`) para `/admin`, la consola SQL y `/admin/docs`.
- `B4` El sistema DEBE calcular «hoy» en la zona `Europe/Madrid`.
- `B5` SI una migración falla a mitad, ENTONCES el sistema DEBE poder repetirla sin error (DDL idempotente con `IF NOT EXISTS`).
- `B7` El sistema NO DEBE llamar a servicios externos al calcular fechas ni al dibujar una página; solo lee cachés locales.
- `B6` El sistema DEBE servir los estáticos con un parámetro `v=` que cambia con cada versión del archivo.

## Verificación

Ejecuta `.venv/bin/python -m unittest discover -s tests -t .` y `for f in tests/test_*.js; do node "$f" || exit 1; done`. Comprueba que todos los tests pasan. Los tests simulan la BD con `tests.support.patch_all`.

## Despliegue

1. Si hay migraciones nuevas, ejecuta `.venv/bin/python migrate.py up` (con aprobación del propietario).
2. Ejecuta `touch wsgi.py` para que mod_wsgi recargue la app.
3. Con Docker: `docker compose up -d --build`.

El [README](../../README.md) y el manual integrado (`/gtdApp/manual/despliegue`) tienen la instalación completa.
