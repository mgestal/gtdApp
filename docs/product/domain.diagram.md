# Dominio de GTDApp

> Este diagrama muestra cómo se relacionan las partes de GTDApp y qué reglas mantienen los datos válidos.

Consulta el [Brief](product.brief.md) para el contexto del producto. El [modelo de datos](../programming/contexto/app_context.md#3-modelo-de-datos) tiene todas las columnas.

## Organización de tareas

Una tarea está en un proyecto, en una carpeta o en el Inbox. Las carpetas forman un árbol. Las etiquetas clasifican tareas y algunas tienen un rol GTD.

```mermaid
erDiagram
  FOLDER ||--o{ FOLDER : "contiene"
  FOLDER ||--o{ PROJECT : "agrupa"
  FOLDER ||--o{ TASK : "guarda"
  PROJECT ||--o{ TASK : "contiene"
  TASK ||--o{ SUBTASK : "divide en"
  TASK }o--o{ TAG : "task_tags"
  TAG }o--|| TAGS_TYPE : "es de tipo"
  TAG ||--o| TAG_LOCATION : "tiene ubicación"
```

## Ciclo de vida de una tarea

```mermaid
erDiagram
  TASK ||--o{ RECURRING_TASK_RUN : "registra ejecuciones"
  TASK ||--o{ TASK_REMINDER : "programa"
  TASK_REMINDER ||--o{ REMINDER_DELIVERY : "envía"
  TASK ||--o{ ROLE_ALERT_DELIVERY : "avisa por rol"
  TASK ||--o{ TASK_EVENT : "historial (triggers)"
  TASK ||--o| IMPORTED_EMAIL : "viene de"
  TASK ||--o| IMPORTED_CALENDAR_EVENT : "viene de"
```

## Reglas de negocio

### Inbox

Una tarea sin `project_id` ni `folder_id`, no archivada y no borrada, está en el Inbox.

### Completar una tarea

Una puntual rellena `completed_at`. Una periódica crea una ejecución y avanza su fecha. Solo rellena `completed_at` al llegar a `max_occurrences`.

### Promoción de NextAction

Al completar una NextAction de un proyecto, otra tarea del proyecto pasa a NextAction. Lo controla `projects.auto_promote_nextaction`; si es NULL, decide la configuración global.

### Roles GTD

El código nunca escribe nombres de rol fijos. Usa los helpers de `gtd/roles.py`. Las carpetas con rol incluyen sus subcarpetas.

### Contar completadas

Se cuentan eventos de cierre (`completion_events_sql()`), no `last_completed_at`.

## Integridad de datos

### Borrado de proyectos y carpetas

`tasks.project_id`, `tasks.folder_id` y `projects.folder_id` pasan a NULL (SET NULL). `task_tags` se borra en cascada.

### Nombres únicos

`uq_folder_parent_name`: no hay dos carpetas con el mismo nombre en el mismo padre. `uq_project_active_name`: no hay dos proyectos activos con el mismo nombre. La BD rechaza el choque y la vista muestra un error y hace rollback.

### Papelera

Borrar pone `deleted_at` y `archived=1`, y guarda el valor anterior en `deleted_prev_archived`. Restaurar recupera ese valor.
