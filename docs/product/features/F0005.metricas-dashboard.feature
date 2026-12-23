# language: es
# Alcance del producto: [Brief](../product.brief.md#alcance)
# Vía Spec-less: sin Spec principal. Tests: tests/test_dashboard.py
@F0005
Característica: Puntualidad de periódicas y balance semanal
  Como propietario de GTDApp
  Quiero ver si hago las periódicas a tiempo y si cierro lo que entra cada semana
  Para corregir hábitos que se retrasan y listas que crecen

  @F0005-01
  Escenario: Ejecución a tiempo o con retraso
    Dado una periódica que vence el 24-11-2026
    Cuando la hago el 24-11-2026 o antes
    Entonces la ejecución cuenta como a tiempo
    Pero si la hago el 27-11-2026, cuenta con 3 días de retraso

  @F0005-02
  Escenario: Las ocurrencias saltadas no cuentan
    Dado una periódica que vence hoy
    Cuando la salto sin hacerla
    Entonces no suma ni a tiempo ni con retraso

  @F0005-03
  Escenario: Racha de una periódica
    Dado que hice una periódica tarde y después dos veces a tiempo
    Cuando abro el dashboard
    Entonces su racha es 2

  @F0005-04
  Escenario: Periódicas menos puntuales
    Dado que en el periodo hay periódicas siempre a tiempo y otras con retraso
    Cuando abro el dashboard
    Entonces la tabla muestra solo las que tienen algún retraso, de menos a más puntual

  @F0005-05
  Escenario: Balance semanal de puntuales
    Dado el periodo de 30 días
    Cuando abro el dashboard
    Entonces veo por semana (lunes a domingo) las puntuales creadas y cerradas
    Y la suma de las semanas coincide con la tasa de cierre del periodo
