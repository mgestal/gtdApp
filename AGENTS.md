# GTDApp — Instrucciones para agentes

> Sigue estas reglas cuando trabajes en GTDApp.

## Antes de empezar

- Lee las [notas de sesión](docs/process/session.notes.txt). Añade cada acción siguiente a NEXT en cuanto la conozcas. Consulta el [Playbook](docs/process/process.playbook.md) para las otras secciones.
- Comprueba el [alcance del producto](docs/product/product.brief.md#alcance) en el Brief.
- Revisa la [arquitectura](docs/programming/programming.blueprint.md#arquitectura) en el Blueprint.
- Lee el [contexto técnico](docs/programming/contexto/app_context.md) antes de planificar o editar código. Su sección 0 tiene las reglas que no se pueden romper.
- Sigue la [vía de cambio](docs/process/process.playbook.md#vías-de-cambio) que indique el usuario.

## Reglas del proyecto

- Escribe todos los documentos e instrucciones en español sencillo: frases cortas, una idea por frase, voz activa y los términos del [glosario](docs/product/glossary.md).
- Usa siempre el entorno `.venv/bin/`. No uses el Python global.
- Contra la base de datos real, haz solo consultas de lectura (SELECT).
- Pide aprobación al propietario antes de: escribir en la base de datos real, aplicar migraciones (`migrate.py up`), hacer commit o push, o editar código fuera de la tarea.
- Sigue TDD: primero un test que falla, después el código mínimo, después la refactorización.
- Al cambiar un `.js` o `.css` de `static/`, sube su parámetro `v=` en la plantilla que lo carga.
- `CLAUDE.md` (local, no versionado) repite estas reglas para Claude Code.

<!-- Add a document only when a change needs it. See the catalog at https://aiddlabs.github.io/AIDDbook/AIDD-Catalog.html. -->
<!-- Get its template from https://github.com/AIDDlabs/AIDDbook/tree/main/examples/templates. Link the new document from the applicable foundation document. -->

## Verificación

Ejecuta:

```bash
.venv/bin/python -m unittest discover -s tests -t .
for f in tests/test_*.js; do node "$f" || exit 1; done
```

Informa del número de tests ejecutados y del resultado (OK o fallos, con su salida).
