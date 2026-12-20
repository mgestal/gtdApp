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
