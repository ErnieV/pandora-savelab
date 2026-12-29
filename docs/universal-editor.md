# Universal editor: source audit and design

Research date: 2026-12-29. Update: the optional BL3 worker and Gibbed bridge are now implemented as integration candidates; see [native engine setup](native-engines.md) for current status. The findings below describe the initial design. The goal is one consistent local UI and a native
format adapter for each game, not a universal save-file format. BL1 remains
the first Series S target; new engines must not delay that feasibility gate.

## Source-level findings

For the complementary feature comparison and separate zlib Gibbed TPS source (BorderlandsOz), see [cross-game feature gap audit](editor-feature-audit.md). A separate read-only TPS integration candidate is now wired; native library execution remains unverified.

The following files were actually read using GitHub's file API. Blob SHAs
identify the inspected content (not a pinned repository revision). No code
or asset tables from these new upstream projects have been copied into Pandora.
Before adopting code, pin a repository commit, review the complete dependency
tree and licenses, and record notices and modified files.

### Borderlands 2 and The Pre-Sequel

- [Gibbed SaveFile.cs](https://github.com/gibbed/Gibbed.Borderlands2/blob/master/projects/Gibbed.Borderlands2.FileFormats/SaveFile.cs)
  (blob 6d89fca3af9f24589a0f83e4a40d4f0dd1709e71):
  native Serialize/Deserialize, platform-dependent endian/compression,
  integrity checks and structured character data. The supported platform
  enum includes PC, X360, PS3, PSVita, Shield and Switch, **not an explicit
  Xbox One/Series platform**. An X360 payload can differ from a modern
  console container; do not select X360 on the basis of account platform.
- [Gibbed FileFormats project](https://github.com/gibbed/Gibbed.Borderlands2/blob/master/projects/Gibbed.Borderlands2.FileFormats/Gibbed.Borderlands2.FileFormats.csproj)
  (521a31e63dffe723c0fabbd6eb0c53bde78fd5a2): net40, Gearbox.Common,
  GameInfo, ProtoBufFormats, Gibbed.IO, protobuf-net 2.4, SharpZipLib 0.86,
  and a bundled MiniLZO DLL. Porting is not merely retargeting the project.
  Prefer portable audited compression and test each platform variant.
  Gibbed's repository uses zlib; verify submodules and dependencies separately.
- [Apocalyptech BL2 savefile.py](https://github.com/apocalyptech/borderlands2/blob/master/borderlands/savefile.py)
  (59afc300cba511b7d43d8b5a4546965abdd02231):
  BaseApp handles player payload decompression/wrapping, Huffman/LZO,
  protobuf fields and item packing/unpacking. The BL2 launcher delegates
  to a game-specific entry point. Shared code is viable for TPS, but
  separate game schemas, part dictionaries and item-code namespaces are
  needed. The upstream README cautions that console changes were not
  extensively tested. A reusable license for this fork was not established
  in this review; don't vendor it yet. The [loot-midget fork](https://github.com/loot-midget/borderlands2)
  is another candidate for comparison.
- [KillianM00 save_io.py](https://github.com/KillianM00/bl2-save-editor/blob/main/save_io.py)
  (dd9330ffff474d62fe2d1b623157b18f3ad83e4a):
  illustrates field-number-based inventory extraction, raw record indices,
  packed item codes, move/duplicate/import and validation. Its write workflow
  rotates backups, writes a temporary file and checks hashes and item counts
  afterwards. Pandora should instead compare the complete meaningful native
  state and preserve originals. Never reuse its hardcoded PC wrapping to
  infer console compatibility. [License](https://github.com/KillianM00/bl2-save-editor/blob/main/LICENSE)
  (471aa5563ccad84d8c13d887092668364cd6ff1a) limits use to personal/educational
  and grants no broader rights. Reference only, not a reusable open-source
  dependency for the public project. Avoid its extracted asset workflow.

BL2 decision: assess the permissively licensed Gibbed libraries first;
evaluate the headless Python alternative if licensing can be established.
Do not integrate WPF, UI storage code, game asset dumps, or bundled binaries.

### Borderlands 3

- [bl3save.py](https://github.com/apocalyptech/bl3-cli-saveedit/blob/master/bl3save/bl3save.py)
  (96ea6de6df891b062e0577dd2a9a462ed6b2fa0e):
  GVAS header, custom version metadata, payload decode, OakSave character
  protobuf; BL3Save, BL3Item, BL3EquipSlot separate document data from
  inventory item serials. Native methods expose character properties, item
  addition, inventory and equipped-slot indices. Parser asserts no unknown
  top-level protobuf fields; do not disable assertions or claim unknown
  fields are preserved. PC only per README.
- [datalib.py](https://github.com/apocalyptech/bl3-cli-saveedit/blob/master/bl3save/datalib.py)
  (3ab4ae4960bec9e6688ec45bde5d073573a8ce8e):
  BL3Serial has version-aware, CRC-checked serials, balance/manufacturer,
  level, parts and generic parts (Mayhem and anointments), plus separate
  data lookup wrappers. New serial database versions or unknown parts can
  be unparseable; do not reconstruct an incomplete record. Initial wrapper
  should support level changes and importing validated same-game codes only
  once roundtrip gates pass, not arbitrary part recombination.
- [bl3profile.py](https://github.com/apocalyptech/bl3-cli-saveedit/blob/master/bl3save/bl3profile.py)
  (c7a02c9499300268406c04ee1b7b62da3d654415):
  distinct BL3Profile and BL3ProfItem, shared bank and lost loot, profile
  keys, SDUs, customization and account-level data. A character file is
  not the profile. A move across the two is a separate transaction.
- [requirements.txt](https://github.com/apocalyptech/bl3-cli-saveedit/blob/master/requirements.txt)
  (05031cc3459373fefd20c8fa8a6d21f4437c6158) pins protobuf major 5;
  [COPYING.txt](https://github.com/apocalyptech/bl3-cli-saveedit/blob/master/COPYING.txt)
  (3a8558f0a6c96843a32a20779629bbb9eeca3e3f) grants zlib terms for code.
  Asset-derived serial/resource databases need independent provenance review.
- [ZakisM Rust workspace Cargo.toml](https://github.com/ZakisM/bl3_save_edit/blob/master/Cargo.toml)
  (b182f3134f0053ad1d07cc2aa17e2ce1db0cbed6) splits core and UI already.
  Candidate alternative if the Python approach fails or lacks item editing.
  Not a completed audit of that core.
- [FromDarkHell BL3SaveEditor](https://github.com/FromDarkHell/BL3SaveEditor)
  separates BL3Tools and a WPF UI; GPL-3.0. Reference for deeper parts
  support; any reuse must stay under its license in a separate reviewed tool.
  Only repository structure and README/license metadata reviewed here.

BL3 decision: prioritize the zlib headless Python engine running as a
pinned optional subprocess, with distinct character/profile support; compare
Rust and C# later for full part editing. No claim of Xbox format support.

## Presentation architecture

```mermaid
flowchart TD
  UI[Shared editor screens] --> VM[Versioned display model and field descriptors]
  VM --> C[Editor coordinator and draft review]
  C --> A1[BL1 WillowTree adapter]
  C --> A2[BL2 Gibbed adapter]
  C --> AT[TPS adapter]
  C --> A3[BL3 character and profile adapter]
  A1 --> N1[Native WSG]
  A2 --> N2[Native BL2]
  AT --> NT[Native TPS]
  A3 --> N3[Native Oak documents]
  C --> B[Immutable backup workspace]
```

Shared pages: Xbox account, title/save library, character statistics,
inventory, equipment, bank, item inspector, recipe library, import/export
codes, preview/validation/diff and export history. Profile is a distinct
page/document; only show supported actions. The game identifier controls
capabilities, not cosmetic theme. No asset-derived imagery needed.

| Concept | BL1 | BL2/TPS | BL3 |
|---|---|---|---|
| Character | WSG record, raw revision | Native protobuf | OakSave Character |
| Gear | Ordered string refs, raw level/quality | Packed native item values and serial, balance/grade | Versioned serial with typed part lists |
| Currencies | Cash | Cash, Eridium / Moonstone; DLC currencies | Cash, Eridium |
| Progression | Level, skills, quests | Level, OP (BL2), skills, playthroughs | Level, skills, Mayhem, playthroughs |
| Bank | Native bank section | Character bank; profile/shared stash only if verified | OakProfile shared bank/lost loot |
| Item extras | Raw quality | Item level/OP requirement, prefix, manufacturer, rarity | Item level, Mayhem, generic part/anointment |
| Code exchange | Future WillowTree format | BL2/TPS native code namespaces | BL3 native serial code |

These are presentation concepts, not a 1:1 conversion between formats.
No generic rarity based on BL1 raw quality, no conversion of OP into Mayhem,
and no claim that an anointment applies to every item. Unknown is blank,
not zero. Character progression and a gear requirement are distinct fields.

## Implemented v1 view boundary

`editor_model.py` projects the existing WillowTree v1 JSON to a common
versioned display model. Each item carries a native document/container/index
reference, display name, labeled part references and attributes, with field
descriptors and capability flags. Do not serialize the model back to a
file: it deliberately omits opaque native data. The existing raw parser
response remains available for diagnostics and the current BL1 draft path.
`editor_engine.py` defines a read-only inspection/projection protocol,
with just WillowTree wired. GVAS is only a signature hint, not a game ID;
BL2/TPS must not be detected simply because they share compression.

The local editor's sample mode uses the same item table, property inspector
and container navigation for four games. BL2/TPS/BL3 examples are synthetic.
All write capabilities are false. Only BL1 retains its preexisting raw
level/quality JSON draft. No game-specific UI preview can draft a real edit.

## Future adapter contract

Version and envelope validation required for every operation. Use explicit
game, edition, platform hypothesis, engine revision, native file kind and
source hash. Keep the native handle inside its adapter. Future operations:

1. probe (non-destructive, candidate result; explicit game/edition review)
2. inspect -> normalized view plus evidence and parse warnings
3. no-op roundtrip -> byte identity or reviewed full native equivalence,
   with exact unknown fields and per-item serial retention
4. validate proposed typed change -> structured errors, warnings, before/after
5. apply to **new** local output -> reread, hash and compare complete native
   state including unrelated quests, equipment indices and opaque fields.
6. optional restoration remains separate and gated; never call from the
   adapter or editor view.

Drafts must bind to source hash + native handle + game + engine revision.
Record identifiers are not durable across reordered inventories: use a
snapshot-scoped native index plus native fingerprint when writes arrive.
No cross-game clipboard conversion. Validate code prefixes, version, type,
part dependencies, mutually exclusive slots, DLC and level caps inside the
adapter. New output file must be created exclusively; never overwrite input.
BL3 cross-document operations require two verified originals, staged output
files and all-or-nothing publication of a new workspace result.

## Implementation stages

1. Shared projection, capabilities, sample UI, and regression tests (this change).
2. Pin/audit upstream code and resource rights; build BL2 and BL3 engines in
   isolation, using synthetic or permissioned fixtures. Record parsing coverage
   and reject unsupported versions without guessing. Mac smoke tests.
3. Per-game character, inventory and profile inspection. Add actual platform
   evidence only from authorized exports; repeat roundtrips against originals.
4. Typed local edits and exact before/after diffs with unrelated-field checks.
5. Native code import and approved part catalog mapping, then recipes.
6. Optional Xbox restoration only after separate documented gates.

No live Xbox access, native BL2/TPS library execution, or native save write has
been performed for this change.
