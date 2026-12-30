# language: es
# Alcance del producto: [Brief](../product.brief.md#alcance)
# Vía Spec-less: sin Spec principal. Tests: tests/test_project_deadline.py, tests/test_ics_feed.py
@F0007
Característica: Fecha límite de proyecto
  Como propietario de GTDApp
  Quiero fijar una fecha límite a un proyecto
  Para ver qué tareas se salen de plazo

  @F0007-01
  Escenario: Tarea con fecha posterior a la fecha límite
    Dado el proyecto «Web» con fecha límite 10-01-2027
    Cuando creo, edito, pospongo o muevo a «Web» una tarea con fecha 15-01-2027
    Entonces la tarea se guarda
    Y veo un aviso con las dos fechas
    Y la tarea muestra la marca «⚠ límite 10-01-2027» en todas las vistas

  @F0007-02
  Escenario: Fijar una fecha límite anterior a tareas existentes
    Dado el proyecto «Web» con 2 tareas abiertas del 15-01-2027
    Cuando fijo su fecha límite en 10-01-2027
    Entonces veo un aviso de que 2 tareas tienen fecha posterior

  @F0007-03
  Escenario: Fecha límite en el proyecto y en el listado
    Dado el proyecto «Web» con fecha límite dentro de 5 días
    Cuando abro el proyecto o el listado de proyectos
    Entonces veo «⏰ 10-01-2027 · quedan 5 días»

  @F0007-04
  Escenario: Revisión semanal
    Dado un proyecto activo con fecha límite vencida y otro que vence en 5 días
    Cuando abro el bloque Proyectos de la revisión semanal
    Entonces los dos aparecen en «Proyectos con fecha límite»

  @F0007-05
  Escenario: Feed ICS
    Dado el proyecto activo «Web» con fecha límite 10-01-2027
    Cuando el calendario lee el feed ICS
    Entonces hay un evento de día completo «Fecha límite: Web» el 10-01-2027
