# Roadmap de GTDApp

> Consulta qué objetivos se quieren cumplir en GTDApp.

> [!NOTE]
> Los horizontes muestran confianza, no fechas. En cada horizonte, el objetivo 1 tiene la prioridad más alta.
> El propietario fijó las prioridades de métricas y fuentes externas el 2026-12-23.

## Ahora

### 1. Festivos en las recurrencias laborables

![Status: done](https://img.shields.io/badge/status-done-brightgreen) ![Confidence: high](https://img.shields.io/badge/confidence-high-brightgreen)

- Capacidad: `cada laboral` salta los festivos nacionales y autonómicos, obtenidos de una fuente abierta (Nager.Date) y guardados en caché.
- Medida de éxito: ninguna tarea `cada laboral` cae en un festivo configurado. Sin conexión, la app sigue funcionando con lunes a viernes.

### 2. Registro de eventos de tareas (`task_events`)

![Status: discovery](https://img.shields.io/badge/status-discovery-lightgrey) ![Confidence: high](https://img.shields.io/badge/confidence-high-brightgreen)

- Capacidad: guardar crear, mover, posponer, etiquetar y completar con su fecha. Es la base de las métricas de flujo.
- Medida de éxito: cada acción de esas cinco deja un evento. El historial empieza a contar el día que se activa.

### 3. Métricas con los datos actuales

![Status: discovery](https://img.shields.io/badge/status-discovery-lightgrey) ![Confidence: high](https://img.shields.io/badge/confidence-high-brightgreen)

- Capacidad: en el dashboard, puntualidad y rachas de las periódicas (`executed_at` frente a `previous_due_date`) y balance semanal de tareas creadas frente a eventos de cierre.
- Medida de éxito: las dos métricas cuadran con `/dashboard/completed` y tienen tests sin BD.

### 4. Documentación AIDD al día

![Status: in progress](https://img.shields.io/badge/status-in_progress-blue) ![Confidence: high](https://img.shields.io/badge/confidence-high-brightgreen)

- Capacidad: cada cambio actualiza el Brief, el Blueprint, las Features y el changelog según el [Playbook](docs/process/process.playbook.md).
- Medida de éxito: el test `tests/test_project_docs.py` pasa y no hay enlaces rotos.

### 5. Cobertura de tests de la lógica sin tests

![Status: in progress](https://img.shields.io/badge/status-in_progress-blue) ![Confidence: medium](https://img.shields.io/badge/confidence-medium-yellow)

- Capacidad: tests de `gtd/filter_expr.py`, `gtd/kanban_board.py` y `gtd/recurrence.py`.
- Medida de éxito: cada módulo tiene al menos un test por regla de negocio de su sección del contexto.

## Siguiente

### 1. Métricas de flujo (necesitan `task_events`)

![Status: discovery](https://img.shields.io/badge/status-discovery-lightgrey) ![Confidence: medium](https://img.shields.io/badge/confidence-medium-yellow)

Tiempo en el Inbox, índice de aplazamiento (tareas pospuestas 3 veces o más, como aviso en la revisión semanal), antigüedad en EnEspera y fiabilidad del plan de Hoy.

### 2. Más métricas con los datos actuales

![Status: discovery](https://img.shields.io/badge/status-discovery-lightgrey) ![Confidence: medium](https://img.shields.io/badge/confidence-medium-yellow)

Mapa de calor de cierres por día y hora (filtrable por etiqueta o carpeta), deuda de vencidas (suma de días de retraso), salud por proyecto (velocidad y previsión de fin) y racha de revisiones semanales.

### 3. Tiempo para tareas de exterior

![Status: discovery](https://img.shields.io/badge/status-discovery-lightgrey) ![Confidence: medium](https://img.shields.io/badge/confidence-medium-yellow)

Con Open-Meteo (sin clave) o MeteoGalicia/AEMET OpenData, avisar de tareas con una etiqueta de exterior en días de lluvia. Usar las ubicaciones de las etiquetas, con coordenadas redondeadas y en caché.

### 4. Bot de Telegram con el parser común

![Status: discovery](https://img.shields.io/badge/status-discovery-lightgrey) ![Confidence: medium](https://img.shields.io/badge/confidence-medium-yellow)

Evaluar que el bot use `parse_quick_entry` y los roles GTD configurables (ver [I0001](ISSUELOG.md#i0001-bot-de-telegram-con-parser-y-rol-propios)).

## Más adelante

### 1. Fuentes RSS/Atom al Inbox

![Status: idea](https://img.shields.io/badge/status-idea-lightgrey) ![Confidence: medium](https://img.shields.io/badge/confidence-medium-yellow)

Importador como el de Gmail para feeds abiertos (convocatorias, boletines oficiales, congresos), con filtro por palabras clave.

### 2. Suscripción a calendarios ICS públicos

![Status: idea](https://img.shields.io/badge/status-idea-lightgrey) ![Confidence: low](https://img.shields.io/badge/confidence-low-orange)

Traer eventos de calendarios abiertos (académico, festivos locales) al calendario de la app.

### 3. Amanecer/ocaso y horarios de OpenStreetMap

![Status: idea](https://img.shields.io/badge/status-idea-lightgrey) ![Confidence: low](https://img.shields.io/badge/confidence-low-orange)

Avisos relativos a la luz del día (Open-Meteo) y aviso de lugar cerrado según `opening_hours` de OpenStreetMap (Overpass) para etiquetas con ubicación.

### 4. ¿Versiones numeradas?

![Status: idea](https://img.shields.io/badge/status-idea-lightgrey) ![Confidence: low](https://img.shields.io/badge/confidence-low-orange)

Investigar si conviene publicar versiones con etiquetas de git para el changelog y el despliegue con Docker.
