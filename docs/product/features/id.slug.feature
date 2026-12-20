# language: es
# Product scope: [Brief](../product.brief.md#alcance)
# Use the Feature ID from the file name. Tag the primary Spec. Remove Spec tags in Spec-less.
@{id} @{spec-id}
Característica: {feature-name}
  Como {role}
  Quiero {capability}
  Para {benefit}

  # Each Scenario is part of the behavior contract. Tag other Specs that it covers.
  @{scenario-id}
  Escenario: {scenario-name}
    Dado {initial-state}
    Cuando {action}
    Entonces {observable-result}
