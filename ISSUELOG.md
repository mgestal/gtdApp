# Registro de problemas de GTDApp

> Sigue cada problema abierto de GTDApp desde el primer aviso hasta la corrección.

<!-- Keep one issue log at the project root. It lists only open findings. -->
<!-- Add one row to the index and one section for each finding. -->
<!-- Use the ID and a short title in the heading. Link the index row to it. -->
<!-- Use the local time when you find the problem, in the form YYYY-MM-DD HH:MM. -->
<!-- After the fix passes verification, record the fix and the checks in the daily log. -->
<!-- Then remove the row and the section. -->

Siguiente ID: I0006

## Índice

| ID | Encontrado | Tipo | Problema |
|---|---|---|---|
| I0001 | 2026-12-15 00:00 | implementation | [Bot de Telegram con parser y rol propios](#i0001-bot-de-telegram-con-parser-y-rol-propios) |
| I0002 | 2026-12-15 00:00 | implementation | [esquema.sql por detrás de las migraciones](#i0002-esquemasql-por-detrás-de-las-migraciones) |
| I0003 | 2026-12-15 00:00 | implementation | [Columnas heredadas sin uso](#i0003-columnas-heredadas-sin-uso) |
| I0004 | 2026-12-15 00:00 | implementation | [JS y plantilla fuera de su sitio](#i0004-js-y-plantilla-fuera-de-su-sitio) |
| I0005 | 2026-12-15 00:00 | functional | [Ayuda con NextAction fijo](#i0005-ayuda-con-nextaction-fijo) |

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

## I0002 esquema.sql por detrás de las migraciones

- Encontrado: 2026-12-15 00:00
- Tipo: implementation
- Referencias: ADR 0003

### Problema

`sql/esquema.sql` no incluye los cambios de las migraciones.

### Esperado

Una instalación nueva funciona con `esquema.sql` + `migrate.py up`. Hoy necesita los dos pasos.

### Causa

Las migraciones no actualizan `esquema.sql`.

## I0003 Columnas heredadas sin uso

- Encontrado: 2026-12-15 00:00
- Tipo: implementation
- Referencias: -

### Problema

`tasks.board_col` y `tasks.board_order` no se usan en `gtd/`.

### Esperado

Una migración elimina las columnas, o un documento explica por qué siguen.

### Causa

El tablero de proyecto pasó a `project_board_status` y `project_board_order`.

## I0004 JS y plantilla fuera de su sitio

- Encontrado: 2026-12-15 00:00
- Tipo: implementation
- Referencias: -

### Problema

El arrastrar y soltar, los atajos y el JS común están en un `<script>` de `base.html`, sin tests. `static/review_filters.html` es una plantilla dentro de `static/`.

### Esperado

El JS vive en `static/` con tests en `tests/test_*.js`.

### Causa

Crecimiento incremental de `base.html`.

## I0005 Ayuda con NextAction fijo

- Encontrado: 2026-12-15 00:00
- Tipo: functional
- Referencias: F0001

### Problema

Los placeholders y el manual muestran `@NextAction` como ejemplo, no el nombre canónico configurado.

### Esperado

Los textos de ayuda usan `R_TAG.next_action`.

### Causa

Los textos se escribieron antes de los roles configurables.
