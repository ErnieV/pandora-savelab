# Future local weapon workshop

Native workshop not implemented. First use the [external WillowTree handoff](willowtree-integration.md) to test whether its existing editor can handle the actual console payload. Build the native workshop only after the format is understood.

The [weapon recipe research catalog](weapon-recipes.md) is available in the local UI now, but does not generate or apply parts.

## User workflow

Open a verified backup, select a character, browse inventory or bank, inspect a selected item and its observed attributes, optionally construct a local proposed item from known compatible game IDs, review the exact planned changes, and export a separate working-copy file.

## Model (conceptual)

- Character: format revision, character identifier, level, inventory, bank, equipment.
- Item: type reference, grade/rarity, required level, part references, manufacturer, quantities and unknown fields.
- Validation: ranges and slot constraints derived from verified format evidence; no guessed IDs or unsupported asset references.
- Edit plan: add, duplicate, replace or remove local item records; explicit before/after diff with reversible operation list.
- Import/export: own save material and synthetic examples only. Do not bundle extracted artwork, proprietary item databases or game binaries.

Start with ordinary valid items and a non-destructive copy. An experimental item that cannot be validated must be clearly flagged and remain offline. No upload integration until the separate restoration gate is passed.

The new [headless engine](../engines/willowtree-headless/README.md) emits a versioned JSON inventory view with part references and numeric properties; the future UI can consume that through the separate executable without linking GPL code into the MIT application. Do not edit actual inventory until real roundtrip tests pass.
