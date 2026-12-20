# Flujo de trabajo de GTDApp

> Compara los documentos de cada vía de cambio en GTDApp.

Consulta el [Playbook](process.playbook.md) para las vías de cambio.

## Documentos del cambio

```mermaid
flowchart TD
  A[Cambio nuevo] --> B[Spec-less]
  A --> C[Spec-first]
  A --> D[Spec-anchored]
  B --> E[Sin Request ni Spec]
  C --> F[Escribir una Spec temporal]
  D --> G[Abrir una Request]
  G --> H[Ninguna Spec afectada]
  G --> I[Crear o actualizar una o más Specs vivas]
```

## Implementar y verificar

```mermaid
flowchart TD
  A["Escribir el test que falla (rojo)"] --> B["Implementación mínima (verde)"]
  B --> C["Ejecutar unittest + tests JS"]
  C --> D{¿Pasan todas las comprobaciones?}
  D -->|No| B
  D -->|Sí| E["Refactorizar y repetir los tests"]
  E --> F["Revisión del propietario"]
  F -->|Aprobado| G["Commit, migrate.py up y touch wsgi.py"]
  F -->|Cambios pedidos| A
```

## Cerrar el cambio

- El changelog tiene la entrada del cambio visible.
- `README.md`, `templates/manual/` y el contexto técnico están al día si el cambio los afecta.
- El registro diario guarda los tests ejecutados y su resultado.
- Las notas de sesión tienen LAST y NEXT al día.
- El registro de problemas ya no tiene los problemas corregidos.
