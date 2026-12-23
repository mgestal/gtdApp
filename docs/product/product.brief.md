# GTDApp — Brief

> Este Brief define quién usa GTDApp y qué debe hacer el producto.

GTDApp es una aplicación web personal para aplicar el método Getting Things Done (GTD). Se instala en un servidor propio, como una Raspberry Pi, un NAS o un VPS.

## Contexto

### Usuarios

- **Propietario**: una sola persona usa la app cada día. Captura tareas, las procesa, las hace y las revisa cada semana.
- **Administrador**: la misma persona, con la contraseña de admin. Configura los roles GTD, el Kanban, las notificaciones y las copias de seguridad.

### Problema

Las tareas llegan desde muchos sitios: correo, calendario, móvil y navegador. Sin un único sistema de confianza, las tareas se pierden y la revisión semanal no se hace. Los servicios comerciales guardan los datos fuera del control del usuario.

## Intención del producto

Todas las tareas están en un solo sistema, propio y siempre disponible. El usuario captura una tarea en segundos y la revisión semanal es guiada.

### Medida de éxito

- Capturar una tarea con fecha, etiqueta y proyecto en una sola línea de texto.
- El Inbox queda vacío al terminar cada sesión de Procesar Inbox.
- La revisión semanal se completa cada semana (historial en `weekly_reviews`).

## Alcance

Consulta el [roadmap](../../ROADMAP.md) para las prioridades del producto.

### Dentro del alcance

- Inbox, Procesar Inbox y las vistas GTD: Hoy, Semana, Próximo, NextActions y Calendario.
- Proyectos, carpetas jerárquicas, etiquetas, subtareas y tareas periódicas.
- Entrada rápida con sintaxis natural (fecha, hora, inicio, prioridad, recurrencia).
- Filtros guardados, búsqueda, Kanban global y por proyecto, y dashboard.
- Revisión semanal guiada con avisos de proyectos estancados.
- Integraciones: Gmail, Google Calendar (bidireccional), bot de Telegram, extensión de Chrome y feed ICS.
- Recordatorios por Telegram y Web Push, avisos por etiqueta y por ubicación.
- Festivos (Nager.Date y fechas propias) en las recurrencias laborables.
- Archivo, papelera, copias de seguridad y consola SQL de solo lectura.
- PWA instalable con login propio (contraseña + TOTP).

### Fuera del alcance

- Varios usuarios o equipos que comparten tareas.
- Apps nativas de móvil (la PWA cubre el móvil).
- Alojamiento en la nube gestionado por terceros.

## Dominio

Usa el [glosario](glossary.md) para los términos del negocio.
Consulta el [diagrama de dominio](domain.diagram.md) antes de cambiar una regla de negocio.

## Interfaz de usuario

Sigue el [sistema de diseño](DESIGN.md) cuando cambies las vistas de tareas o el panel de Admin.
El manual de usuario integrado (`/gtdApp/manual`, fuentes en `templates/manual/`) explica cada función a quien usa la app.

## Comportamiento

El comportamiento se especifica como Escenarios en las [Features](features/). Los Escenarios son el contrato de comportamiento:

- [F0001 Entrada rápida](features/F0001.entrada-rapida.feature)
- [F0002 Procesar Inbox](features/F0002.procesar-inbox.feature)
- [F0003 Tareas periódicas](features/F0003.tareas-periodicas.feature)
- [F0004 Festivos](features/F0004.festivos.feature)
- [F0005 Puntualidad y balance semanal](features/F0005.metricas-dashboard.feature)

Usa la [plantilla de Feature](features/id.slug.feature) para una Feature nueva.
