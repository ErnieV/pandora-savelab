# WillowTree Headless (GPL-3.0-or-later)

A standalone experimental .NET 10 console program derived from the GPL-3.0-or-later WSG parser in WillowTreeBLDEnhanced. It has no project reference, NuGet dependency, WinForms, System.Drawing, WindowsBase, legacy Xbox library, game assets, native libraries or cloud code.

The **Python Pandora package remains a separate MIT application**. It optionally invokes this executable via a process/file interface. Everything in this directory (except upstream material with its original notices) is licensed GPL-3.0-or-later. See LICENSE and the original copyrights in WillowSaveGame.cs. If distributing builds, provide the full corresponding source and license. No third-party game assets are bundled.

## Source and changes

Original: [Nicolas-Constanty/WillowTreeBLDEnhanced, WillowTree#/WillowSaveGame.cs at 8382be2368de2fc7119707d7ae5e856965912eee](https://github.com/Nicolas-Constanty/WillowTreeBLDEnhanced/blob/8382be2368de2fc7119707d7ae5e856965912eee/WillowTree%23/WillowSaveGame.cs). Original copyright header retained. GPL text copied from its COPYING.TXT.

- Extracted the raw WSG parser and serializer into a modern console project.
- Removed Xbox 360 package recognition/extraction/building, file-write and resource loading methods (no X360.dll, signing keys or proprietary container resources).
- Replaced WindowsBase FileFormatException with InvalidDataException; removed legacy imports.
- Registered the .NET code page provider in the entrypoint for Windows-1252 support; no third-party package.
- Suppressed legacy diagnostic prints, including removal of debug side effects in the old bank recovery branch.
- Added magic check, length/count bounds, strict raw block edge checks and preserved opaque enhanced padding order.
- Disabled heuristic bank recovery and rejected ambiguous enhanced item footer rather than silently rewinding.
- Removed automatic current-quest substitution; guarded string-prefix check in serializer.
- Added CLI, independent synthetic fixture builder and tests. The original format implementation still needs real saves and deeper review; this is not a hardened untrusted-file parser.

## macOS (Intel and Apple Silicon)

Install the native [.NET 10 SDK](https://dotnet.microsoft.com/download/dotnet/10.0), confirm `dotnet --info`, then, from repo root:

```bash
dotnet build engines/willowtree-headless/WillowTree.Headless.csproj -c Release
dotnet run --project engines/willowtree-headless/WillowTree.Headless.csproj -c Release --no-build -- self-test
```

This targets net10.0 (portable IL; no Windows target framework). A macOS-specific build/runtime has **not yet been verified locally**. Historical CI succeeded on macOS, Linux and Windows; the later combined workflow had a cancelled macOS job (Linux/Windows succeeded). See [PS-01 evidence](../../docs/ps01-status.md).

Then, with a private raw WSG candidate previously copied by Pandora:

```bash
dotnet engines/willowtree-headless/bin/Release/net10.0/WillowTree.Headless.dll inspect /path/to/working.sav
dotnet engines/willowtree-headless/bin/Release/net10.0/WillowTree.Headless.dll roundtrip /path/to/working.sav
```

Alternatively use the Python command:

```bash
pandora headless-inspect /path/to/working.sav --engine engines/willowtree-headless/bin/Release/net10.0/WillowTree.Headless.dll
pandora headless-roundtrip /path/to/working.sav --engine engines/willowtree-headless/bin/Release/net10.0/WillowTree.Headless.dll
```

Inspect emits JSON schemaVersion 1 with format version, revision, endianness, character properties, weapons/items/bank (symbolic part strings, raw values, level etc.), and parser flags. It is local and read-only; outputs contain private inventory information and should not be posted publicly without redaction.

Roundtrip parses and serializes **in memory only**, then reports byte-identical result and hashes. Exit 0 = identical; exit 1 = drift; exit 2 = usage or supported validation/parse error. No save is written. A successful roundtrip does not establish console compatibility or authorization to restore a save.

## Evidence and limitations

Local Linux x64 build with .NET SDK 10.0.405 succeeded with zero warnings and errors. Six independent synthetic tests passed: classic and enhanced-like raw WSG in little/big endian, each including one item and weapon and byte-exact no-op serialization; two malformed inputs rejected. An additional independent Python-created 728-byte enhanced-like synthetic fixture was inspected through the Python-to-.NET subprocess adapter, reporting one weapon, one item, level 12, and a byte-identical no-op roundtrip. Tests do not exercise actual console saves, real item parts, DLC-bank variants, unknown revisions or complex quest data.

The upstream parser uses mutable static layout counts. Invoke one input/operation per process; never expose it as a parallel shared service without refactoring. The enhanced bank and object parsing contains assumptions inherited from the fork. Unknown formats must be rejected; do not assume WSG magic alone implies validity.

Next: validate against the user's legitimately extracted raw save, compare parser results against the separately installed upstream editor, document all non-identical roundtrips, add synthetic DLC and malformed-count tests, implement a structured offline edit plan only after real no-op fidelity is established. No cloud writes or modified-file generation are exposed at this stage.

## Clipboard text exchange

See [PS-04](../../docs/ps04-status.md) for the strict BL1 text codec and stdin-only CLI; no native save changes.
