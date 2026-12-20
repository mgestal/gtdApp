# Alcance del producto: [Brief](../product.brief.md#alcance)
# Vía Spec-less: sin Spec principal. Tests: tests/test_inbox_*.py, tests/test_task_convert_to_project.py
@F0002
Feature: Procesar Inbox
  As a propietario de GTDApp
  I want decidir el destino de cada tarea del Inbox, una cada vez
  So that el Inbox queda vacío y cada tarea tiene un siguiente paso

  @F0002-01
  Scenario: Se muestra la tarea más antigua
    Given el Inbox tiene tareas sin completar
    When abro "Procesar Inbox"
    Then veo la tarea más antigua del Inbox

  @F0002-02
  Scenario: Marcar como NextAction y mover a un destino
    Given proceso una tarea del Inbox
    And elijo como destino el proyecto "Reforma"
    When pulso la tecla "n"
    Then la tarea tiene la etiqueta del rol next_action
    And la tarea está en el proyecto "Reforma"

  @F0002-03
  Scenario: Convertir en proyecto con pasos
    Given proceso la tarea "Organizar viaje"
    When elijo "convertir en proyecto" con los pasos "Reservar vuelo" y "Reservar hotel"
    Then existe el proyecto activo "Organizar viaje"
    And "Reservar vuelo" tiene la etiqueta del rol next_action
    And la tarea original está en la papelera

  @F0002-04
  Scenario: Saltar una tarea
    Given proceso una tarea del Inbox
    When pulso la tecla "s"
    Then veo la siguiente tarea
    And la tarea saltada sigue en el Inbox
