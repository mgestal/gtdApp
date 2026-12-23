# language: es
# Alcance del producto: [Brief](../product.brief.md#alcance)
# Vía Spec-less: sin Spec principal. Tests: tests/test_holidays.py
@F0004
Característica: Festivos
  Como propietario de GTDApp
  Quiero que las tareas laborables no caigan en festivos
  Para no planificar trabajo en días que no trabajo

  @F0004-01
  Escenario: Completar una tarea «cada laboral» antes de un festivo
    Dado que Navidad (25-12-2026, viernes) es festivo
    Y una tarea «cada laboral» vence el 24-12-2026
    Cuando la completo
    Entonces su próxima fecha es el lunes 28-12-2026

  @F0004-02
  Escenario: Primera fecha de una tarea «cada laboral» creada en festivo
    Dado que hoy es 25-12-2026 y es festivo
    Cuando escribo "Fichar cada laboral"
    Entonces la tarea vence el lunes 28-12-2026

  @F0004-03
  Escenario: Solo cuentan los festivos de mi comunidad
    Dado que la comunidad configurada es "ES-GA"
    Cuando un festivo de Nager.Date es solo de "ES-MD"
    Entonces ese día no es festivo para la app

  @F0004-04
  Escenario: Festivo local añadido a mano
    Dado que en Admin añado "16-08-2026 San Roque"
    Cuando una tarea vence el 16-08-2026
    Entonces la tarea muestra la marca «festivo»

  @F0004-05
  Escenario: Sin conexión
    Dado que no hay caché ni conexión con Nager.Date
    Cuando calculo la próxima fecha de una tarea «cada laboral»
    Entonces se usan lunes a viernes y los festivos propios
    Y la página no espera a la red
