# PS-04 — WillowTree BL1 clipboard exchange (strict subset)

This is the BL1-first text exchange implementation, deliberately isolated in the
GPL headless executable. It has no native save mutation, catalog resolution,
game validation, profile restore, or cloud behavior.

## Source evidence

Pinned WillowTreeBLDEnhanced revision `8382be2368de2fc7119707d7ae5e856965912eee`:

- [ucGears.cs, ExportToTextGear](https://github.com/Nicolas-Constanty/WillowTreeBLDEnhanced/blob/8382be2368de2fc7119707d7ae5e856965912eee/WillowTree%23/Plugins/ucGears.cs#L271-L285)
  (blob 77db1716dbcf317ab8815f34d22fc7154cfcca46): parts then export values, CRLF with final separator.
- [InventoryEntry.cs, CalculateValues/ImportFromText](https://github.com/Nicolas-Constanty/WillowTreeBLDEnhanced/blob/8382be2368de2fc7119707d7ae5e856965912eee/WillowTree%23/Inventory/InventoryEntry.cs#L480-L595)
  (blob 3b41c55eec6a30f5e4150195809cfed7ebeb5daa): 9 item or 14 weapon fields,
  4 or 6 numeric fields, large-level special case, conversion/reset logic.
- [Adapted native parser](../engines/willowtree-headless/WillowSaveGame.cs):
  raw numeric order and signed 16-bit halves; export count selected by revision
  (less than 0x27 versus at least 0x27).

Our format IDs identify the four-/six-value **text layouts** and are not
proof of edition, game build, save platform, or native item validity.
The upstream importer can reset equipment and normalize flags, and legacy
conversion can lose information. This codec does neither. It rejects ambiguous
or malformed input and does not infer a format or gear kind.

## Local commands

Build the separately licensed engine, then explicitly choose format and kind.
Use private files containing authorized material only.

```sh
DLL=engines/willowtree-headless/bin/Release/net10.0/WillowTree.Headless.dll
dotnet "$DLL" gear-decode willowtree-bl1-text-v4 weapon < private-code.txt
dotnet "$DLL" gear-encode willowtree-bl1-text-v6 item < private-parts-values.json
dotnet "$DLL" gear-self-test
```

Encode input JSON contains only `parts` and `values` arrays. Decode takes
strict UTF-8 bytes from stdin, with no BOM. Inputs max 64 KiB, part lines
max 1024 UTF-8 bytes. LF or CRLF (consistent), optional single final separator,
canonical decimal signed integers only. Empty slots and literal None are
preserved. Ambiguous numeric part lines, mixed line endings, unknown counts,
unsupported flag values, out-of-range packed halves and malformed requests fail.
Canonical output is CRLF terminated. A roundtrip preserves the exact ordered
part strings and raw numeric values; noncanonical line endings are normalized.
Values 1 and 3 are raw signed halves, not a calculated level or quality for
large-level items. No assets, names, DLC, effective stats or game constraints
are resolved.

Output is private JSON (includes canonicalCode, parts, values, namespace,
kind, engine provenance, and explicit false native validity, compatibility and
executable flags). The codec has no path arguments and changes no saves.

## Verification and next gate

Synthetic unit-style cases execute inside the C# engine. The process-level smoke
script checks decode/encode equivalence, wrong game namespace, mixed kind,
wrong version, invalid UTF-8, excessive input, unsupported flags and invalid
JSON fields. GitHub Actions exercises .NET 10 on macOS, Linux and Windows.
No user save or proprietary game material is involved.

Actual BL1 native item compatibility and every target save remain unverified.
This is the first reviewed clipboard codec; BL2/TPS/BL3 code exchange,
complete candidate resolution, native record export, and save insertion are not
implemented by this work. The [PS-05 evidence checker](ps05-status.md) integrates BL1 decoding in My Armory without changing its opaque code. PS-01 is blocked on genuine authorized evidence.
