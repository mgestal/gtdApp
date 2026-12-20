# Alcance del producto: [Brief](../product.brief.md#alcance)
# Vía Spec-less: sin Spec principal. Tests: tests/test_recurrence_patterns.py
@F0003
Feature: Tareas periódicas
  As a propietario de GTDApp
  I want que las tareas que se repiten avancen solas a su próxima fecha
  So that no tengo que crearlas cada vez

  @F0003-01
  Scenario: Cada N semanas en un día de la semana
    Given hoy es 2026-12-15
    When escribo "Limpiar cada 2 semanas el lunes"
    Then la regla es "FREQ=WEEKLY;INTERVAL=2;BYDAY=MO"
    And la tarea vence el 2026-12-21

  @F0003-02
  Scenario: Primer lunes de mes ya pasado
    Given hoy es 2026-12-15
    When escribo "Informe cada primer lunes de mes"
    Then la regla es "FREQ=MONTHLY;INTERVAL=1;BYDAY=1MO"
    And la tarea vence el 2027-01-04

  @F0003-03
  Scenario: Completar una periódica crea una ejecución
    Given una tarea periódica pendiente
    When la completo
    Then se registra una ejecución en recurring_task_runs
    And su fecha efectiva avanza a la próxima ocurrencia
    And la tarea no tiene completed_at

  @F0003-04
  Scenario: Fin de la serie
    Given una tarea periódica con max_occurrences 3 y 2 ejecuciones
    When la completo
    Then la tarea tiene completed_at
