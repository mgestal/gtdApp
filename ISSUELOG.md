# Registro de problemas de GTDApp

> Sigue cada problema abierto de GTDApp desde el primer aviso hasta la corrección.

<!-- Keep one issue log at the project root. It lists only open findings. -->
<!-- Add one row to the index and one section for each finding. -->
<!-- Use the ID and a short title in the heading. Link the index row to it. -->
<!-- Use the local time when you find the problem, in the form YYYY-MM-DD HH:MM. -->
<!-- After the fix passes verification, record the fix and the checks in the daily log. -->
<!-- Then remove the row and the section. -->

Siguiente ID: I0007

## Índice

| ID | Encontrado | Tipo | Problema |
|---|---|---|---|
| I0001 | 2026-12-15 00:00 | implementation | [Bot de Telegram con parser y rol propios](#i0001-bot-de-telegram-con-parser-y-rol-propios) |
| I0006 | 2026-12-30 12:45 | process | [Las migraciones se aplican solas al crear el fichero](#i0006-las-migraciones-se-aplican-solas-al-crear-el-fichero) |

## I0006 Las migraciones se aplican solas al crear el fichero

- Encontrado: 2026-12-30 12:45
- Tipo: process
- Referencias: F0007

### Problema

La migración 0009 se aplicó a la BD real a las 12:45:05, 2,5 minutos después de crear `migrations/0009_fecha_limite_proyectos.py` y sin aprobación del propietario. Pasó lo mismo con la 0006. El cambio (una columna `projects.deadline` que admite NULL) es inocuo.

### Esperado

Ninguna migración llega a la BD real sin aprobación (regla de AGENTS.md).

### Causa

La app sirve el código del árbol de trabajo. Cada proceso nuevo de Apache ejecuta `ensure_schema_updates()` en su primera petición y aplica todo lo que hay en `migrations/`.

### Propuesta

Escribir la migración fuera de `migrations/` hasta tener la aprobación (como se hizo con la 0008), o que la app solo aplique migraciones si `app.auto_migrate` está activo y desplegar con `migrate.py up`.

## I0001 Bot de Telegram con parser y rol propios

- Encontrado: 2026-12-15 00:00
- Tipo: implementation
- Referencias: F0001

### Problema

`/nextactions` usa el texto `"NextAction"` en vez de `role_tag_filter("next_action")`. El bot crea tareas con su propio parser (`TAG_RE`).

### Esperado

El bot usa los roles configurables y `parse_quick_entry`, igual que la web.

### Causa

El bot (`telegram_gtdAppbot.py`, propiedad de root) es anterior al paquete `gtd/`.
