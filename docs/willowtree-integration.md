# WillowTree integration

WillowTree is the primary candidate for the Borderlands 1 editing engine, not merely a historical reference. Pandora handles the authorized read-only cloud path, backup integrity and the user workflow; WillowTree handles game-format editing if it proves compatible with the extracted data.

## Source and revision selection

| Source | Revision / release | Purpose |
|---|---|---|
| [WillowTree# upstream](https://sourceforge.net/projects/willowtree/files/) | 2.4.0.312 binary listed as latest upstream | Baseline editor; verify exact source/release and license locally before use |
| [WillowTreeBLDEnhanced](https://github.com/Nicolas-Constanty/WillowTreeBLDEnhanced/tree/8382be2368de2fc7119707d7ae5e856965912eee) | 8382be2368de2fc7119707d7ae5e856965912eee | First candidate for GOTY Enhanced compatibility |
| [LiquidDeath911/WillowTree](https://github.com/LiquidDeath911/WillowTree/tree/370aefa969bcb802130121f7a1517487a5dcd9a6) | 370aefa969bcb802130121f7a1517487a5dcd9a6 | Alternative with challenge log and fixes |
| [Original archive](https://github.com/xanderfrangos/willowtree) | Historical only | Save format provenance |

Both pinned forks' WillowSaveGame.cs headers explicitly specify GPL-3.0-or-later. The LiquidDeath fork's Plugins/ucGears.cs carries the same notice. The separate [WillowTree 3 development branch discussion](https://sourceforge.net/p/willowtree/discussion/1117810/thread/5ca746e7/) describes LGPL libraries and GPL tools, but those terms cannot be assumed for version 2 code or third-party components.

## Integration architecture

```mermaid
flowchart TD
    Cloud[Authorized read-only cloud export] --> Integrity[Verify upstream export manifest]
    Integrity --> Select[Select WSG candidate atom]
    Select --> Stage[WillowTree stage: two local verified copies]
    Stage --> Original[original.sav - preserve]
    Stage --> Work[working.sav]
    Work --> WT[Separately installed WillowTree]
    WT --> Review[WillowTree review: compare changed working copy]
    Original --> Review
    Review --> Evidence[Format and compatibility evidence]
    Evidence -. Future only .-> Parser[Separate compatible parser/backend]
```

The Python MIT code does not link or translate GPL WillowTree code. The repository now includes a separately licensed, independently built [GPL headless engine](../engines/willowtree-headless/README.md); the root MIT license does not apply to it. WillowTree runs independently, with files as the interface. Any future extraction or port of GPL functionality should be maintained and distributed under appropriate GPL terms, with its source and notices, and its interaction with proprietary or separately licensed dependencies reviewed. If we decide to merge GPL-derived code into the application rather than keep it separate, revisit the project license and distribution model first.

## Actual handoff (implemented)

After an authorized console export, verify it:

```bash
pandora verify "/path/to/exported-title-folder"
pandora inspect "/path/to/exported-title-folder/raw_atoms/selected.bin"
```

Only if inspect identifies a raw WSG candidate, create a private working directory (parent must exist; destination may not exist):

```bash
pandora willowtree-stage "/path/to/exported-title-folder" \
  --atom raw_atoms/selected.bin \
  --out-dir "$HOME/pandora-private/willowtree-01"
```

The command verifies all referenced atom hashes, verifies the selected atom is in that manifest, rejects non-WSG candidates, and copies it into original.sav and working.sav with a small local integrity record. The original export is never edited. No automatic format conversion is attempted. A WSG signature alone does not establish version compatibility.

Install a separately reviewed WillowTree release on Windows or an appropriate isolated Windows VM. Both projects use legacy C# WinForms/.NET Framework; a native modern macOS version is not yet demonstrated. Copy **working.sav only** to the isolated Windows environment. Open it in WillowTree, first test opening/saving without edits, then make one controlled local inventory change if supported. Do not copy real saves into the public repo. Return the resulting working.sav to the private handoff directory.

```bash
pandora willowtree-review "$HOME/pandora-private/willowtree-01"
```

Review verifies the pristine copy is unchanged and compares the working copy's bytes. It checks a signature hint and reports differences but does not validate item data, internal integrity or restorability. Do not treat a successful review as authorization or evidence that cloud upload will work.

## Source-level component map

- WillowSaveGame.cs: parser/serializer, byte order, string encoding, version checks, character, inventory and gear structures. It refers to legacy X360 packages and platform dependencies; isolate raw payload parsing from package processing before modernizing.
- Plugins/ucGears.cs: gear workflow for weapon backpack, other items and bank; model/view separation reference.
- Inventory/ and PartListManager.cs: candidate component handling and item models; review the actual pinned code and license before reusing.
- Data/ and db.cs: candidate item definitions and other game metadata; do not redistribute proprietary assets or game databases without identifying their rights.
- WillowTreeSharp.csproj in the LiquidDeath fork: legacy WinForms x86/.NET Framework 3.5; useful evidence of portability work required.

## Roadmap

1. Test the Enhanced fork and upstream baseline against a real raw candidate, without modifying original exports.
2. Record open success, save-as success, unchanged round-trip, and differences from a single ordinary inventory edit.
3. If compatible, keep the separate WillowTree tool as the first editor backend. Add a private file-export adapter for reviewed gear exchanges where supported.
4. Evaluate a headless C# backend based on an appropriate licensed codebase. Define a small versioned JSON interface: inspect, list gear, plan change, serialize copy, validate; raw files stay local. Keep it a separate project/process and publish its own corresponding source/licenses if GPL-derived.
5. For a macOS-native interface, isolate any Windows Forms and X360 dependencies; test a modern .NET build in CI on synthetic data. Do not promise platform support before tests.
6. Only implement direct cloud restoration after separate permission and verification gates. Local WillowTree success does not prove a modified save can be restored to Xbox.

No WillowTree executable or copyrighted game asset is vendored. The raw WSG parser is now separately included under GPL in engines/willowtree-headless. The handoff has been tested with synthetic data only; the actual editor was not run and neither console save compatibility nor headless parsing is confirmed.

## Headless prototype update

The raw parser has been ported into an independent .NET 10 console target. Linux x64 compilation (zero warnings/errors) and six synthetic tests succeeded. It supports JSON inspection and in-memory no-op roundtrip checks; no edited file or cloud writes. Follow [the native SDK setup guide](../engines/willowtree-headless/README.md). Historical macOS CI succeeded on synthetic fixtures; the later combined workflow cancelled its macOS job. See [PS-01 evidence](ps01-status.md).
