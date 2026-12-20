---
# Match the file name, for example S0001.sign-in.spec.md.
id: "{id}"
slug: "{slug}"
status: draft # draft | active | done | failed

# Spec-first requires type and impact. Both are optional in Spec-anchored.
type: "{type}" # feat | fix | refactor | test | docs | chore
impact: "{impact}" # low | medium | high

# Omit related if unused. Keep Request IDs in cycle order.
related: [] # Example: [R0001, R0042, F0001]
---

# {title}

> This Spec defines how {system} must respond to {event}.

## Problem

{problem-and-effect}

### Business rules

- {business-rule}

### Out of scope

- {excluded-behavior}

## Solution

### Technical context

Follow the [Blueprint](../programming.blueprint.md#arquitectura) for implementation decisions.

{spec-specific-technical-constraints}

### {component}

{solution-description}

## Verification

Run the Scenarios tagged `@{id}` in all [Features](../../product/features/). They specify the behavior.

<!-- Use EARS only for quality constraints, such as security, performance, or accessibility.
     Keep existing requirement IDs. Delete the list if the Spec has no constraints. -->

- [ ] `R1` The system SHALL {quality-constraint}.
- [ ] `R2` IF {unwanted-condition} THEN the system SHALL {response}.
