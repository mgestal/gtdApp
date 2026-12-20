# Product scope: [Brief](../product.brief.md#scope)
# Use the Feature ID from the file name. Tag the primary Spec. Remove Spec tags in Spec-less.
@{id} @{spec-id}
Feature: {feature-name}
  As a {role}
  I want {capability}
  So that {benefit}

  # Each Scenario is part of the behavior contract. Tag other Specs that it covers.
  @{scenario-id}
  Scenario: {scenario-name}
    Given {initial-state}
    When {action}
    Then {observable-result}
