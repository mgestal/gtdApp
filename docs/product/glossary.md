# Glosario de GTDApp

> Usa estas definiciones para los términos de GTDApp.

Consulta el [Brief](product.brief.md) para el contexto del producto. La tabla «GTD → código» del [contexto técnico](../programming/contexto/app_context.md) da el nombre de cada término en el código.

## Método GTD

### Inbox

Lugar de entrada de las tareas nuevas. Una tarea está en el Inbox si no tiene proyecto ni carpeta y no está archivada ni en la papelera.

Ejemplo: «Llamar a Juan» creada sin `#proyecto` ni `f:carpeta` va al Inbox.

### Procesar Inbox

Sesión que muestra una tarea del Inbox cada vez y le da un destino: hecha, NextAction, delegada, programada, movida, algún día, proyecto o papelera.

### NextAction

Siguiente acción física de una tarea o proyecto. Es un rol de etiqueta (`next_action`).

### Revisión semanal

Recorrido guiado de 8 bloques para revisar proyectos, esperas, agenda y rutinas.

### Proyecto estancado

Proyecto activo con tareas pendientes y sin actividad en N días (14 por defecto).

## Tareas

### Tarea puntual

Tarea sin regla de recurrencia. Se completa una vez.

### Tarea periódica

Tarea con regla de recurrencia (RRULE). Completarla crea una ejecución y avanza su fecha.

Ejemplo: «Regar plantas cada 3 días».

### Ejecución

Registro de una vez que se completó una tarea periódica (`recurring_task_runs`).

### Evento de tarea

Cambio registrado en el historial de una tarea (`task_events`): alta, movimiento, cambio de fecha, completar, reabrir o ejecución de periódica.

### Evento de cierre

Una tarea puntual completada o una ejecución de una periódica. El dashboard cuenta eventos de cierre.

### Fecha efectiva

Fecha que se compara con hoy. En una periódica es la próxima fecha de su última ejecución, si es posterior a la fecha original.

### Fecha de inicio

Día en que empieza una tarea. Antes de ese día, la tarea se ve atenuada con «empieza el dd-mm». No se oculta.

### Duplicar tarea

Crear una copia abierta de una tarea con sus etiquetas, fechas, subtareas (sin completar), recurrencia y recordatorios futuros. Se hace con «⧉ Duplicar» en Editar tarea o arrastrando la tarea con Ctrl o Alt sobre una carpeta o proyecto.

### Festivo

Día nacional o autonómico (de Nager.Date, según el país y la comunidad configurados) o día añadido a mano en Admin. `cada laboral` lo salta y la tarea que vence en él lleva la marca «festivo».

### Vencida

Tarea pendiente con fecha efectiva anterior a hoy.

### Archivada / en papelera

Una tarea archivada sale de las vistas activas. Una tarea en la papelera tiene fecha de borrado y se puede restaurar.

## Organización

### Rol GTD

Función especial de una etiqueta o carpeta (NextAction, EnEspera, Agenda, Sometime…). Se configura en Admin.

### Canónico / alias

El nombre canónico es el primer nombre de un rol: la app lo crea y lo asigna. Los alias son otros nombres que la app también reconoce.

### Fecha límite de proyecto

Día en que debe terminar un proyecto (`projects.deadline`). No bloquea nada: una tarea del proyecto con fecha efectiva posterior se guarda, avisa y lleva la marca «⚠ límite dd-mm-aaaa».

Ejemplo: proyecto «Web» con fecha límite 10-01-2027 y una tarea del 15-01-2027.

### Proyecto activo

Proyecto no archivado ni borrado, fuera de las carpetas no activas (Agenda, Rutinas, Seguimiento, ADTV…).

### Subcard

Grupo del Kanban global por carpeta raíz o por etiqueta.

### Entrada rápida

Línea de texto con tokens (`@etiqueta`, `#proyecto`, `*fecha`, `cada …`) que crea una tarea completa.
