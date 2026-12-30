# language: es
# Alcance del producto: [Brief](../product.brief.md#alcance)
# Vía Spec-less: sin Spec principal. Tests: tests/test_recurrence_patterns.py
@F0003
Característica: Tareas periódicas
  Como propietario de GTDApp
  Quiero que las tareas que se repiten avancen solas a su próxima fecha
  Para no tener que crearlas cada vez

  @F0003-01
  Escenario: Cada N semanas en un día de la semana
    Dado que hoy es 2026-12-15
    Cuando escribo "Limpiar cada 2 semanas el lunes"
    Entonces la regla es "FREQ=WEEKLY;INTERVAL=2;BYDAY=MO"
    Y la tarea vence el 2026-12-21

  @F0003-02
  Escenario: Primer lunes de mes ya pasado
    Dado que hoy es 2026-12-15
    Cuando escribo "Informe cada primer lunes de mes"
    Entonces la regla es "FREQ=MONTHLY;INTERVAL=1;BYDAY=1MO"
    Y la tarea vence el 2027-01-04

  @F0003-03
  Escenario: Completar una periódica crea una ejecución
    Dada una tarea periódica pendiente
    Cuando la completo
    Entonces se registra una ejecución en recurring_task_runs
    Y su fecha efectiva avanza a la próxima ocurrencia
    Y la tarea no tiene completed_at

  @F0003-04
  Escenario: Fin de la serie
    Dada una tarea periódica con max_occurrences 3 y 2 ejecuciones
    Cuando la completo
    Entonces la tarea tiene completed_at

  @F0003-05
  Escenario: Detener una periódica conserva su historial
    Dada una tarea periódica con 3 ejecuciones
    Cuando dejo vacía su recurrencia y guardo
    Entonces la tarea pasa a ser normal
    Y en las listas muestra el chip "⟲ historial" en lugar de "⟲ periódica"
    Y el chip abre sus 3 ejecuciones en modo solo lectura, sin "Deshacer última ejecución"
