# Playbook de GTDApp

> Cambia, verifica y despliega GTDApp para que cada cambio tenga una razón, una prueba y un registro.

## Objetivos

- Cada cambio tiene una razón clara y una comprobación que lo demuestra.
- La siguiente sesión, de una persona o de un agente, puede continuar sin preguntas.
- Los documentos son cortos porque los agentes los cargan como contexto. Escribe cada documento fundamental en 10 a 100 frases sencillas. Los demás documentos tienen 100 líneas o menos. El changelog, los registros diarios y el [contexto técnico](../programming/contexto/app_context.md) pueden ser más largos.
- Los documentos fundamentales muestran primero lo esencial y enlazan al detalle. Cada detalle enlaza de vuelta.

## Vías de cambio

Usa la vía que elija el usuario. Si no hay elección, usa la vía más ligera que mantenga el cambio trazable.
Consulta el [flujo de trabajo](workflow.diagram.md).

- Spec-less: el cambio no altera ninguna Spec viva. Una tarea que no cambia comportamiento ni restricciones usa esta vía.
- Spec-first: una Spec temporal ayuda a acordar el cambio antes del código. Archívala después de verificar.
- Spec-anchored: el cambio altera los Escenarios o las restricciones de una Spec viva. Abre una Request y actualiza las Specs vivas.

En todas las vías, conserva las Features que siguen vigentes.
Usa las plantillas de [Requests](requests/id.slug.request.md), [Specs](../programming/specs/id.slug.spec.md) y [Features](../product/features/id.slug.feature). Sus comentarios dan el formato.
Los IDs son únicos en el proyecto. Busca también en los archivos archivados antes de asignar un ID nuevo.

En todas las vías se aplica TDD: primero un test que falla, después el código mínimo y después la refactorización.

<!-- When a change needs a glossary, a design system, a diagram, or an ADR, get its template from the matching docs folder: -->
<!-- https://github.com/AIDDlabs/AIDDbook/tree/main/examples/templates/docs -->

## Flujo de git

Parte de `main`. Para cambios grandes, crea una rama `tipo/descripcion-corta` (por ejemplo `feat/feed-ics`).
Escribe el mensaje de commit en español, en imperativo y con una línea de resumen. Pide aprobación al propietario antes de hacer commit, push o merge.

## Verificación y despliegue

Un cambio está hecho cuando pasan `.venv/bin/python -m unittest discover -s tests -t .` y los tests JS, y el [registro diario](logs/) guarda el resultado.
Registra los cambios visibles en el [changelog](../../CHANGELOG.md). Actualiza también `README.md` y `templates/manual/` si cambia lo que ve el usuario, y el contexto técnico si cambia la arquitectura o el esquema.
Si el cambio añade una migración, regenera `sql/esquema.sql` (instrucciones en su cabecera).
Para desplegar, aplica las migraciones nuevas (`migrate.py up`, con aprobación) y ejecuta `touch wsgi.py`. Después abre la vista cambiada en el servidor.
Archiva las Requests cerradas y las Specs temporales completadas.

## Registros de sesión

- [Notas de sesión](session.notes.txt): léelas primero. Escribe NEXT en cuanto lo sepas, porque una sesión puede parar en cualquier momento.
  Si nadie dio una acción siguiente, usa el trabajo sin terminar, un problema abierto o el objetivo actual del [roadmap](../../ROADMAP.md).
  Antes de parar, mueve el trabajo completado a LAST.
- Registro diario (`logs/AAAA-MM-DD.log`): anota lo que hiciste y la prueba.
- [Registro de problemas](../../ISSUELOG.md): anota los problemas abiertos. Quita cada uno cuando su corrección pase la verificación.
