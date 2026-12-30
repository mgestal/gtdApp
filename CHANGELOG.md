# Registro de cambios de GTDApp

> Cada entrada describe un cambio que afecta a quien usa GTDApp.

El proyecto aún no publica versiones numeradas. Las entradas se agrupan por fecha de commit.

## Sin publicar

### Añadido

- Documentación del proyecto con el método AIDD (Brief, Blueprint, Playbook, roadmap y registro de problemas).
- Visor de la documentación en **Admin → 📚 Documentación del proyecto** (`/admin/docs`).
- Guía de filtros de la revisión semanal en `/review/filtros`.
- Festivos: `cada laboral` salta los festivos nacionales y autonómicos (Nager.Date) y los propios; panel **Admin → 🎉 Festivos** y marca «festivo» en las tareas que vencen en uno.
- `cada laboral` sin fecha empieza el primer día laborable desde hoy.
- Historial de tareas (`task_events`): altas, movimientos, cambios de fecha, completar/reabrir y ejecuciones de periódicas, registrados por la BD desde el 2026-12-24. Base de las próximas métricas de flujo.
- Dashboard: sección **Periódicas** con la puntualidad del periodo (ejecuciones a tiempo, retraso medio y variación en puntos) y las periódicas menos puntuales con su racha.
- Dashboard: **balance semanal** de tareas puntuales creadas frente a cerradas, junto a la tasa de cierre.
- Editar tarea: bloque **🕘 Historial** con altas, movimientos, cambios de fecha, completar/reabrir y ejecuciones de periódicas.
- Duplicar tarea: botón **⧉ Duplicar** en Editar tarea y arrastre con **Ctrl o Alt** sobre una carpeta o proyecto. La copia queda abierta, con etiquetas, fechas, subtareas, recurrencia y los recordatorios que aún no han llegado.
- Fecha límite de proyecto (migración 0009): se fija en Editar proyecto. Las tareas con fecha posterior se guardan, avisan y llevan la marca **⚠ límite**. Aparece en el proyecto, en el listado, en la revisión semanal (vencidas o en 7 días) y en el feed ICS.
- Periódicas detenidas: al dejar vacía la recurrencia, la tarea muestra el chip **⟲ historial** (y un enlace en Editar tarea) que abre sus ejecuciones anteriores en solo lectura.

### Cambiado

- El contexto técnico pasa de `contexto/` a `docs/programming/contexto/`.
- Los ejemplos de ayuda, los placeholders y el dictado por voz («siguiente») usan el nombre configurado de la etiqueta NextAction.
- El JavaScript común (barra lateral, arrastrar y soltar, atajos, diálogos, PWA) pasa de `base.html` a archivos de `static/`, con tests.
- `sql/esquema.sql` crea el esquema completo y marca todas las migraciones como aplicadas.

### Eliminado

- Columnas sin uso `tasks.board_col` y `tasks.board_order` (migración 0007).

### Corregido

- Una fecha sin año (`08-01`, `*08/01`) que ya pasó este año se asigna al año siguiente, no al actual. Afecta a la entrada rápida, Editar tarea, la fecha de inicio y las subtareas.

## 2026-12-15

### Añadido

- Fecha de inicio de las tareas (`>fecha`): la tarea se muestra atenuada hasta ese día.
- Recurrencias ampliadas: varios días de la semana, cada N semanas y «cada primer lunes de mes».
- Feed ICS de solo lectura para suscribirse desde un calendario externo.

### Eliminado

- Ruta de depuración `/debug/env`.

## 2026-12-09

### Añadido

- Iconos de notas y de ubicación en las tareas completadas.
- Botones de acciones visibles en la vista móvil de proyecto.

## 2026-11-30

### Añadido

- Convertir una tarea en proyecto desde la vista de tareas.
- Completar tareas desde las notificaciones.

## 2026-11-24 a 2026-11-27

### Añadido

- Login propio con contraseña y TOTP.
- Procesar Inbox y roles GTD configurables (etiquetas y carpetas especiales).
- Avisos automáticos por etiqueta y campana de notificaciones con borrado.
- Mejoras en la revisión semanal.

### Cambiado

- `app.py` se divide en el paquete `gtd/`. El esquema usa migraciones versionadas.
- El parser de entrada rápida aplica las mismas reglas en todas las altas y no interpreta las URLs.

## 2026-11-09 a 2026-11-12

### Añadido

- Notificaciones por Telegram y navegador, y avisos por ubicación.
- URL de la página en el título de la tarea desde la extensión de Chrome.
