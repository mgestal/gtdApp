# language: es
# Alcance del producto: [Brief](../product.brief.md#alcance)
# Vía Spec-less: sin Spec principal. Tests: tests/test_inbox_*.py, tests/test_task_convert_to_project.py
@F0002
Característica: Procesar Inbox
  Como propietario de GTDApp
  Quiero decidir el destino de cada tarea del Inbox, una cada vez
  Para que el Inbox quede vacío y cada tarea tenga un siguiente paso

  @F0002-01
  Escenario: Se muestra la tarea más antigua
    Dado que el Inbox tiene tareas sin completar
    Cuando abro "Procesar Inbox"
    Entonces veo la tarea más antigua del Inbox

  @F0002-02
  Escenario: Marcar como NextAction y mover a un destino
    Dado que proceso una tarea del Inbox
    Y elijo como destino el proyecto "Reforma"
    Cuando pulso la tecla "n"
    Entonces la tarea tiene la etiqueta del rol next_action
    Y la tarea está en el proyecto "Reforma"

  @F0002-03
  Escenario: Convertir en proyecto con pasos
    Dado que proceso la tarea "Organizar viaje"
    Cuando elijo "convertir en proyecto" con los pasos "Reservar vuelo" y "Reservar hotel"
    Entonces existe el proyecto activo "Organizar viaje"
    Y "Reservar vuelo" tiene la etiqueta del rol next_action
    Y la tarea original está en la papelera

  @F0002-04
  Escenario: Saltar una tarea
    Dado que proceso una tarea del Inbox
    Cuando pulso la tecla "s"
    Entonces veo la siguiente tarea
    Y la tarea saltada sigue en el Inbox
