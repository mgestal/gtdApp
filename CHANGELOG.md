# Registro de cambios de GTDApp

> Cada entrada describe un cambio que afecta a quien usa GTDApp.

El proyecto aún no publica versiones numeradas. Las entradas se agrupan por fecha de commit.

## Sin publicar

### Añadido

- Documentación del proyecto con el método AIDD (Brief, Blueprint, Playbook, roadmap y registro de problemas).
- Visor de la documentación en **Admin → 📚 Documentación del proyecto** (`/admin/docs`).

### Cambiado

- El contexto técnico pasa de `contexto/` a `docs/programming/contexto/`.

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
