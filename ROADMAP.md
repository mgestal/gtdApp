# Roadmap de GTDApp

> Consulta qué objetivos se quieren cumplir en GTDApp.

> [!NOTE]
> Los horizontes muestran confianza, no fechas. En cada horizonte, el objetivo 1 tiene la prioridad más alta.
> Este roadmap parte de la deuda técnica conocida. El propietario debe revisarlo y fijar las prioridades.

## Ahora

### 1. Documentación AIDD al día

![Status: in progress](https://img.shields.io/badge/status-in_progress-blue) ![Confidence: high](https://img.shields.io/badge/confidence-high-brightgreen)

- Capacidad: cada cambio actualiza el Brief, el Blueprint, las Features y el changelog según el [Playbook](docs/process/process.playbook.md).
- Medida de éxito: el test `tests/test_project_docs.py` pasa y no hay enlaces rotos.

### 2. Cobertura de tests de la lógica sin tests

![Status: in progress](https://img.shields.io/badge/status-in_progress-blue) ![Confidence: medium](https://img.shields.io/badge/confidence-medium-yellow)

- Capacidad: tests de `gtd/filter_expr.py`, `gtd/kanban_board.py` y `gtd/recurrence.py`.
- Medida de éxito: cada módulo tiene al menos un test por regla de negocio de su sección del contexto.

## Siguiente

### 1. Bot de Telegram con el parser común

![Status: discovery](https://img.shields.io/badge/status-discovery-lightgrey) ![Confidence: medium](https://img.shields.io/badge/confidence-medium-yellow)

Evaluar que el bot use `parse_quick_entry` y los roles GTD configurables (ver [I0001](ISSUELOG.md#i0001-bot-de-telegram-con-parser-y-rol-propios)).

### 2. JavaScript común fuera de `base.html`

![Status: discovery](https://img.shields.io/badge/status-discovery-lightgrey) ![Confidence: medium](https://img.shields.io/badge/confidence-medium-yellow)

Evaluar mover el arrastrar y soltar, los atajos y el JS común a `static/`, con tests.

## Más adelante

### 1. ¿Versiones numeradas?

![Status: idea](https://img.shields.io/badge/status-idea-lightgrey) ![Confidence: low](https://img.shields.io/badge/confidence-low-orange)

Investigar si conviene publicar versiones con etiquetas de git para el changelog y el despliegue con Docker.
