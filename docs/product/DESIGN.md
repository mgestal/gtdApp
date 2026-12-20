---
version: alpha
name: "GTDApp"
description: "Interfaz tranquila y positiva, en tonos pastel rojizos, sin frameworks CSS."
aiddbot:
  id: design-system
  type: design-system
  title: "GTDApp Design System"
  status: draft
colors:
  # Quote each hex value. An unquoted # starts a comment.
  surface: "#fff7f7"
  on-surface: "#2a2a2a"
  primary: "#e7a7ad"
  accent: "#d88991"
---

# Sistema de diseño de GTDApp

> Usa estas reglas para diseñar la interfaz de GTDApp.

Consulta el [Brief](product.brief.md) para el contexto del producto. Los estilos están en `static/style.css`.

## Visión general

La interfaz debe ser tranquila y clara. Hay una barra superior, una barra lateral y el contenido centrado. No se usa Bootstrap ni otro framework.

## Colores

Usa siempre las variables CSS de `:root`. No escribas colores nuevos si una variable sirve.

- Acciones y navegación: `--accent` (`#e7a7ad`) y `--accent2` (`#f3c4c8`) en degradado para `.btn-primary`. `--accent3` (`#d88991`) para bordes y textos de énfasis.
- Fondos: `--bg` (`#fff7f7`) para la página, `--panel` (`#ffffff`) para tarjetas, `--panel2` (`#fff1f1`) para zonas secundarias.
- Texto: `--text` (`#2a2a2a`) para el texto principal y `--muted` (`#7a6f73`) para ayudas.
- Estado: `.flash-ok` en verde suave (`#f4fff7`), `.flash-error` en rojo suave (`#fff2f2`) y `.btn-danger` (`#d05a5a`) para acciones destructivas.

## Tipografía

Fuente del sistema (`ui-sans-serif, system-ui, …`). Títulos de tarjeta en negrita (`.card-title`). Subtítulos y ayudas a 13 px en `--muted` (`.card-sub`, `.hint`).

## Componentes

### Tarjeta (`.card`)

Fondo `--panel`, radio `--radius` (16 px) y sombra `--shadow`. Cabecera `.card-header` con `.card-title` y `.card-sub`. En Admin, cada panel es una `.card.admin-panel-card` con `data-admin-panel="<clave>"`. La clave debe estar en `ADMIN_PANEL_KEYS`.

### Botón (`.btn`)

Variantes `.btn-primary`, `.btn-soft` y `.btn-danger`. Al pasar el ratón sube 1 px. Pide confirmación (`confirm()`) antes de una acción destructiva.

### Fila de tarea

Junto al título van `reminder_badge(t.id)` y `start_badge(t.id)`. Una tarea no empezada se atenúa por CSS (`:has(.task-start-badge)`). Las filas arrastrables usan `.js-draggable-task` y `data-drag-type`.

### Teclado y foco

Los atajos globales están en `base.html` (`i` Inbox, `h` hoy, `w` semana, `n` next, `+` nueva tarea…). Procesar Inbox tiene sus propios atajos de una tecla. Un atajo nuevo no debe actuar cuando el foco está en un campo de texto.
