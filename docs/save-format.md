# Borderlands save format research protocol

## Hypotheses, not confirmed facts

Classic Borderlands saves may start with WSG; an older Xbox package may have a CON / LIVE / PIRS header. Other versions may use a wrapper or compressed payload. No console GOTY sample has been inspected by this project.

## Controlled captures

Use disposable characters and ordinary in-game actions. Capture A after a baseline save, B after one change (e.g. moving one inventory item or collecting currency), and C after another single change. Preserve verified exports from each capture. Record game edition, region if relevant, platform, save revision, changed game state and hash privately.

Run inspect and diff against candidate payloads. Treat hex headers as sensitive and share only minimal redacted evidence. A same-offset comparison can become noisy after an insertion or compression; use a structured parser only when evidence supports a format.

## Parser specification (future)

- Detect version and wrapper; reject unknown or truncated inputs.
- Validate length fields and bounds before allocation.
- Parse fields with explicit endianness and record offset, raw representation and semantic meaning.
- Preserve unknown fields and section ordering.
- Validate internal integrity; handle compression using bounded decompression and reject malformed input.
- Enforce identical serialization for an unchanged fixture, or document the exact necessary format-level differences.
- Reparse a modified copy and confirm expected diffs without altering quest progress or unrelated inventory.
- Separate save parsing from cloud operations. An editor creates new files only.

## Inventory evidence

Identify characters, level, currency, equipped slots, backpack, bank and item references from observed changes and lawful upstream documentation. Do not invent numeric IDs. Test on local copies before interpreting an item as stock, edited, valid or invalid.
