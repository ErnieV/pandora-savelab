# Future local weapon workshop

Not implemented. Build only after the actual console save format is understood.

## User workflow

Open a verified backup, select a character, browse inventory or bank, inspect a selected item and its observed attributes, optionally construct a local proposed item from known compatible game IDs, review the exact planned changes, and export a separate working-copy file.

## Model (conceptual)

- Character: format revision, character identifier, level, inventory, bank, equipment.
- Item: type reference, grade/rarity, required level, part references, manufacturer, quantities and unknown fields.
- Validation: ranges and slot constraints derived from verified format evidence; no guessed IDs or unsupported asset references.
- Edit plan: add, duplicate, replace or remove local item records; explicit before/after diff with reversible operation list.
- Import/export: own save material and synthetic examples only. Do not bundle extracted artwork, proprietary item databases or game binaries.

Start with ordinary valid items and a non-destructive copy. An experimental item that cannot be validated must be clearly flagged and remain offline. No upload integration until the separate restoration gate is passed.
