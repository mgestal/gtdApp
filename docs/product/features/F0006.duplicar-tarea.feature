# language: es
# Alcance del producto: [Brief](../product.brief.md#alcance)
# Vía Spec-less: sin Spec principal. Tests: tests/test_task_duplicate.py, tests/test_drag_drop.js
@F0006
Característica: Duplicar tarea
  Como propietario de GTDApp
  Quiero copiar una tarea con todos sus datos
  Para no volver a escribir tareas parecidas

  @F0006-01
  Escenario: Duplicar desde Editar tarea
    Dado una tarea completada con etiquetas, fechas, subtareas y recurrencia
    Cuando pulso «⧉ Duplicar» en Editar tarea
    Entonces se crea una copia abierta en la misma carpeta o proyecto
    Y la copia tiene las mismas etiquetas, fechas, hora, inicio, prioridad y recurrencia
    Y sus subtareas están sin completar
    Y se abre la copia para editarla

  @F0006-02
  Escenario: Duplicar arrastrando con Ctrl o Alt
    Dado una tarea en la carpeta «Casa»
    Cuando la arrastro con Ctrl o Alt pulsado sobre el proyecto «Mudanza» de la barra lateral
    Entonces se crea una copia en «Mudanza»
    Y la tarea original sigue en «Casa»

  @F0006-03
  Escenario: Arrastrar sin tecla mueve
    Dado una tarea en la carpeta «Casa»
    Cuando la arrastro sin Ctrl ni Alt sobre el proyecto «Mudanza»
    Entonces la tarea se mueve a «Mudanza» y no se crea ninguna copia

  @F0006-04
  Escenario: Recordatorios ya pasados
    Dado una tarea con un recordatorio fijo de ayer y otro de mañana
    Cuando la duplico
    Entonces la copia solo tiene el recordatorio de mañana

  @F0006-05
  Escenario: Periódica con ejecuciones
    Dado una tarea periódica cuya próxima fecha es el 03-01-2027
    Cuando la duplico
    Entonces la copia vence el 03-01-2027 y no tiene ejecuciones
