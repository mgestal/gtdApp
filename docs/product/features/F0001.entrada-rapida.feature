# Alcance del producto: [Brief](../product.brief.md#alcance)
# Vía Spec-less: sin Spec principal. Tests: tests/test_quick_entry*.py, tests/test_start_date.py
@F0001
Feature: Entrada rápida
  As a propietario de GTDApp
  I want crear una tarea completa con una sola línea de texto
  So that capturo cualquier tarea en segundos

  @F0001-01
  Scenario: Todos los tokens a la vez
    Given hoy es 2026-11-23
    When escribo "Llamar a Juan @NextAction @casa #Reforma f:Trabajo *mañana 9:15 ^alta"
    Then la tarea tiene el título "Llamar a Juan"
    And tiene las etiquetas "NextAction" y "casa"
    And está en el proyecto "Reforma" y la carpeta "Trabajo"
    And vence el 2026-11-24 a las 09:15 con prioridad alta

  @F0001-02
  Scenario: El texto entre comillas es literal
    When escribo 'Escribir a "marcos@udc.es" a las "20:00"'
    Then la tarea tiene el título "Escribir a marcos@udc.es a las 20:00"
    And no tiene etiquetas ni hora

  @F0001-03
  Scenario: Un día de la semana siempre está en el futuro
    Given hoy es lunes 2026-11-23
    When escribo "Tarea *lunes"
    Then la tarea vence el 2026-11-30

  @F0001-04
  Scenario: Fecha de inicio
    When escribo "Renovar DNI >+30 *15-03"
    Then la tarea tiene fecha de inicio dentro de 30 días
    And hasta ese día se muestra atenuada con «empieza el dd-mm»

  @F0001-05
  Scenario: Sin proyecto ni carpeta la tarea va al Inbox
    When escribo "Comprar pan"
    Then la tarea está en el Inbox
