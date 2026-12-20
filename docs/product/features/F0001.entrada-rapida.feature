# language: es
# Alcance del producto: [Brief](../product.brief.md#alcance)
# Vía Spec-less: sin Spec principal. Tests: tests/test_quick_entry*.py, tests/test_start_date.py
@F0001
Característica: Entrada rápida
  Como propietario de GTDApp
  Quiero crear una tarea completa con una sola línea de texto
  Para capturar cualquier tarea en segundos

  @F0001-01
  Escenario: Todos los tokens a la vez
    Dado que hoy es 2026-11-23
    Cuando escribo "Llamar a Juan @NextAction @casa #Reforma f:Trabajo *mañana 9:15 ^alta"
    Entonces la tarea tiene el título "Llamar a Juan"
    Y tiene las etiquetas "NextAction" y "casa"
    Y está en el proyecto "Reforma" y la carpeta "Trabajo"
    Y vence el 2026-11-24 a las 09:15 con prioridad alta

  @F0001-02
  Escenario: El texto entre comillas es literal
    Cuando escribo 'Escribir a "marcos@udc.es" a las "20:00"'
    Entonces la tarea tiene el título "Escribir a marcos@udc.es a las 20:00"
    Y no tiene etiquetas ni hora

  @F0001-03
  Escenario: Un día de la semana siempre está en el futuro
    Dado que hoy es lunes 2026-11-23
    Cuando escribo "Tarea *lunes"
    Entonces la tarea vence el 2026-11-30

  @F0001-04
  Escenario: Fecha de inicio
    Cuando escribo "Renovar DNI >+30 *15-03"
    Entonces la tarea tiene fecha de inicio dentro de 30 días
    Y hasta ese día se muestra atenuada con «empieza el dd-mm»

  @F0001-05
  Escenario: Sin proyecto ni carpeta la tarea va al Inbox
    Cuando escribo "Comprar pan"
    Entonces la tarea está en el Inbox
