# Implementation plan — the missing shared editor capabilities

Status: proposed, based on the 2026-12-29 [feature audit](editor-feature-audit.md). Nothing in this plan enables additional native operations today. This is a staged engineering backlog with acceptance criteria. The [roadmap](roadmap.md) remains authoritative for save-access and restoration gates.

## Goal and scope

Deliver a small macOS-first tool for personal offline play with three screens: **Savegames**, **Inventory**, **My Armory**. Open an owned save, pick a weapon or other supported gear item (reference, own saved build or native code), select level and destination, see a card and validation result, review the changes, and produce a separate local candidate save. Restore to Xbox only by a supported, authorized, separately verified procedure; no cloud writes while that gate is closed.

Start with BL1 GOTY Enhanced on the user's actual Series S. Reuse shared UX, catalog, planning and transaction mechanisms across BL2, TPS and BL3, not their binary formats. A working PC/legacy console adapter is useful but is not evidence that the Series S edition is writable. Do not wait for all four engines to be ready before releasing useful features for a verified one.

Excluded: 3D/art dumps, quest edits, full character skill/cosmetic editors, competitive advantage, achievement/account manipulation, guessing item definitions, public distribution of modified account data. Keep proprietary data local and user-authorized.

## Current baseline

- Python UI and CLI, loopback request token, immutable-by-convention imports, hash verification, read-only adapters, symbolic recipe plans and synthetic previews for four titles.
- BL1 isolated GPL headless C# parser/serializer synthetic-tested; actual Xbox export and format unverified. BL2 Gibbed bridge and BL3 Python worker are integration candidates, not proven on real native saves in this environment. TPS dedicated Gibbed.Oz source identified but no native bridge.
- 24 reference recipes, ten private catalog import formats, SQLite search, exact-part text display and source labels. Reference recipes are not actual gear payloads. Complete item definitions and compatibility rules are missing; red text coverage is incomplete.
- 51 offline tests at planning time. No real save insertion, clipboard-code codec, persistent armory, bulk write operation, or native transaction/undo.

## Gates (independent per game, edition, platform, engine revision and document kind)

| Gate | Required evidence | What it unlocks |
|---|---|---|
| G0 | Local synthetic tests, isolated reviewed dependencies; no real write | Shared model, reference-only armory, filter UX, synthetic tests |
| G1 | Repeated authorized export of actual target save, verified backups with private hashes; precise title/edition and payload identity | Controlled real-save format inspection |
| G2 | Strict native parse and byte-identical no-op roundtrip of representative authorized copies, all applicable integrity checks; complete comparison contract for opaque/unknown fields | Design/execute controlled *local* native editing on disposable copies |
| G3 | Valid known ordinary item inserted into a new local file; strict reparse and complete expected-vs-actual diff, no unrelated loss; test again independently | Enable that local operation for the exact proven capability tuple; validate additional operations separately |
| G4 | Platform-supported and permitted restoration process independently verified on disposable saves, fresh backup, explicit approval, readback and in-game persistence including restoration of untouched original | Only that separately approved restoration method; cloud writes are otherwise disabled |

If G1 is denied/not available, stop the remote experiment, do not bypass restrictions or guess identifiers. Continue with local reference/synthetic work only and with authorized offline formats independently proven. If G2/G3 fails, preserve original, keep local editing disabled, record sanitized failure. Do not broaden an engine flag for all games/platforms because one test passed. A parsed item code is not necessarily a compatible weapon or a game-persistent save.

## Milestones and work packages

Dependencies are shown by ID; tasks marked local-only can be developed on synthetic or authorized local inputs without altering an Xbox save. Work package size is relative (S, M, L/XL), not a calendar estimate; native access/format feasibility is an unknown, not a scheduled promise.

| ID | Work package | Depends on / gate | Size | Done when |
|---|---|---|---|---|
| PS-01 | Verify BL1 on actual Xbox, record private evidence + macOS engine run | G1/G2 | L, uncertain | Repeated verified export and independent no-op checks; or explicit blocked result |
| PS-02 | Shared typed capabilities and document/item identity | G0 | M | Engine/edition/document identity, unsupported capabilities default false, mock contract tests |
| PS-03 | Personal armory reference/opaque code store | PS-02, G0 | M | Private persisted entries, search, tags, safe import/export, no save mutation |
| PS-04 | Native code exchange, BL1 first | PS-02, reviewed format-specific codec evidence | L | Decode/encode, correct namespace, no guessing, roundtrip fixtures; native code is still unverified until item checks |
| PS-05 | Resolve and validate gear candidates | PS-04, G2 for target save | L | Exact complete native item from trusted data; reject incompatible parts/level/DLC/edition and unresolved refs |
| PS-06 | Working-copy transactions and first ordinary weapon insert | PS-01,02,04,05; G2 -> G3 | XL | Full reviewed diff, immutable original, successful strict readback, repeat independently |
| PS-07 | Unified Add gear flow and native armory reuse | PS-03,05,06 | M | Select preset/code/Armory, choose destination/level, validate, review; one safe commit to copy |
| PS-08 | Duplicate/remove/move + level sync and multiselect | PS-06,07; operation-specific evidence | L | Same-game, same-document operations gated by complete validation; bulk atomic; no unsupported copy/move |
| PS-09 | Finish BL2/BL3 native setup and add TPS bridge | PS-02; G2/G3 per format | XL, uncertain | Independent per-engine fixtures, macOS smoke, explicit document selector and same workflow when enabled |
| PS-10 | Friendly filters, useful stats and other gear categories | PS-05/07/09 as applicable | M/L | Observed rarity/type/element, character/equipped context, known stat units with provenance; no estimated values presented as real |
| PS-11 | Restore gate (optional, outside editor work) | PS-06, G4 | Unknown | Supported and permitted method independently proven, or documented unavailable |

Recommended order: PS-01 and G1 verification are the critical path. PS-02/03 can progress using synthetic/reference material while awaiting evidence (no new native write behavior). Then PS-04/05/06 on BL1, next PS-07/08, with PS-09 separate for verified BL2/TPS/BL3. PS-10 is a refinement and not a blocker for basic weapon insertion. No restoration implementation while G4 is closed.

## PS-01 — real-save feasibility

See [live PS-01 status and redacted evidence collector](ps01-status.md) for actual progress, verified historical CI evidence and the two-export procedure.

Follow [first run](first-run.md) and [WillowTree handoff](willowtree-integration.md) on the user's Mac. Use a disposable character, fully quit game, let normal sync complete, discover the actual title via existing authorized read-only flow, export in a new private folder, verify hashes; repeat following a controlled in-game change. No account credentials or exported save files on GitHub.

- Build the GPL .NET 10 headless engine on macOS, use existing strict inspect/roundtrip paths. Distinguish wrapper/unknown from raw WSG; stop on error.
- Record hash, candidate signatures, format variant (not assumed based on name), parse status and invariant checks. Capture private native baselines (all decoded character/inventory/quest/opaque fields and ordering).
- Existing commands and flags are in first-run/native-engine docs. Don't add unaudited platform selectors or turn off integrity checks.
- Acceptance: G1/G2 evidence or a clear blocked status and reason. No cloud writes, actual save originals unchanged.

## PS-02 — contract first, not a generic serializer

See [PS-02 implementation status and contract v1](ps02-status.md) for implemented identity/capability types, tests and deferred native mutation contracts.

Keep `editor_engine.py` as a versioned gateway to separate native engines and `editor_model.py` as a lossy display projection only. Proposed new modules: `gear_contract.py` (data classes and validation), `gear_plans.py` (plan lifecycle), `armory.py` (private collection) and `gear_transactions.py` (only after G2). The native executable owns all parsing and serialization; no generic UI-to-save converter. Maintain existing inspect/roundtrip routes, draft-only routes and compatibility.

Proposed types (not current API):

| Type | Essential fields |
|---|---|
| EngineIdentity | game, edition/build evidence, selected native format/platform, engine ID/revision, schema version, document kind, local evidence ID |
| CapabilitySet | inspect, no-op, code-decode, code-encode, resolve, validate, add, duplicate, delete, move, level-sync, equipped-state, supported containers/categories, local-write; separately gated restore (default false) |
| DocumentRef | workspace save identifier, source SHA-256, native identity and kind |
| NativeItemRef | document reference, exact container/native collection, original native index, native record fingerprint; never name-only identity |
| GearCandidate | engine/format namespace, native payload or verified opaque reference, optional catalog reference, desired level/options, provenance, decode status; no fabricated ID |
| ValidationResult | valid/invalid/unknown, explicit reasons, normalized known constraints, edition/DLC evidence, required parts, warnings, engine identity |
| ChangePlan | version, plan ID, immutable base document/hash, exact target, ordered operations, expected changes, preconditions, validation report, creation timestamp/staleness, status |
| EditResult | plan ID, original/local candidate hashes, actual vs expected native field diff summary, invariant checks, reparse outcome, candidate local ID; never claim cloud success |

Suggested engine methods: `inspect`, `roundtrip`, `decode_item`, `encode_item`, `resolve_candidate`, `validate_candidate`, `plan_operation`, `apply_to_copy`, `verify_diff`. Operations not supported by any adapter are rejected with explicit reasons. Test malformed responses, unsupported capabilities, mixed namespaces, stale source hashes, duplicate native refs, wrong document kind, unknown serial revisions and excessive input. No external raw path accepted from UI; resolve only known private workspace IDs; retain loopback origin/token checks and bounded subprocess timeouts.

## PS-03 — My Armory independent of saves

See [PS-03 implementation status](ps03-status.md) for implemented local collection, API, limits and tests.

Create a private SQLite `armory.sqlite3` separate from the rebuildable read-only data catalog; no downloaded game assets or public user code. Atomic transactions and migration with schema version; protect with private permissions; use no external services. Proposed tables:

- `entries`: UUID, game/edition, origin format/revision, state (reference, opaque-unverified, decoded, verified-local), native material or reference (nullable), item identity fingerprint when known, display title/known type/rarity, provenance/source, timestamps.
- `tags`: entry ID and tag; notes and favorite; optional grouped loadouts with ordered entry IDs (later).
- Views/search use game, name, category, known rarity, tags/favorite and provenance, unknown remains unknown. Preserve exact code as user-provided; limit lengths and avoid public logging. A native code must pass current validation before reuse; first milestone can store symbolic references or opaque user-supplied codes only, no executable insertion.
- Export/import a versioned private collection JSON with user-selected destination and preview, reject invalid/unknown schema; do not overwrite originals or trust imported "verified" state. Duplicate by stable fingerprint only when evidence available; otherwise offer explicit user decision, never delete by title.

Proposed UI/API: `GET /api/armory`, `POST /api/armory/entries`, update/remove by entry ID and explicit action, export/import collection through bounded local UI. No generic filesystem paths. Start from recipe reference list; copy-to-armory from actual inventory only after a supported exporter. Acceptance: restart persistence, tag/edit/delete, isolate games, corrupted import rejection, no save or catalog mutation, independent source and local state, no credentials required.

## PS-04/05 — clipboard codes, catalog resolution and validation

See [PS-04 BL1 clipboard codec](ps04-status.md) for the strict text exchange subset, provenance and tests. Native item validation remains a separate gate.

The same Paste code/Copy code UI delegates to the selected game's codec. A user code is untrusted data; do not execute, fetch or transform across games.

| Game | Source to evaluate | Required separate evidence |
|---|---|---|
| BL1 | WillowTree Enhanced code and gear export formats; Gear Calculator's reference workflow | Correct edition-specific native format, title/prefix/part identities, item quality/level encoding. GPL-derived code stays isolated in headless executable. |
| BL2 | Gibbed BL2 FileFormats/GameInfo and its native code helper | Strict decode/encode and packable item type, DLC asset library and serial validity, platform envelope evidence. |
| TPS | Separate Gibbed.BorderlandsOz code and data libraries | TPS namespace, schema and resources; no treating TPS as BL2 even if shared helpers are ported. |
| BL3 | Pinned BL3 CLI data classes and resource/serial DB | Version/CRC, balance/inventory data/manufacturer/part/generic parts, profile vs character and supported edition. |

Define positive and negative synthetic/authorized fixture sets, strict version and same-game checks, equivalent no-op code roundtrip using verified native evidence (byte/text identity when format deterministic, otherwise documented canonical equivalence without loss). Code export is allowed only for a complete supported item; a reference-only recipe cannot be encoded. Never discard unknown part material to make a code encode successfully. Keep native serials opaque in display layer.

Candidate resolver takes a decoded owned gear item or complete authorized local definition, selected level/optional supported fields, target native context. Use the existing `local_catalog.py` for evidence/metadata, not a serializer. For each required slot/reference, record match, origin, allowed part count/type, exclusivity, native level range, expansion/version constraints and any missing evidence. Unknown is not valid. Distinguish a documented hybrid from one verified to survive the specific build; do not force an invalid combination or bypass sanity checks. Conventional valid item insertion first; experimental combinations remain research-only until independently proven. No new asset distribution.

See [PS-05 offline evidence checker](ps05-status.md) for implemented reference resolution and the explicit remaining G2/native validation blocker.

## PS-06 — transaction and first insertion

**Blocked at G2 and full PS-05 native validation**; see [PS-06/07/08 gates and PS-09 independent progress](ps09-status.md).

- Only an explicitly supported engine can prepare a native plan after G2. Source hash and opaque native record fingerprint protect against stale selection; check again immediately before commit. Drafts are nonexecutable until all required validation passes. Scope limited to one document/one item at first.
- Show a concise before/after preview: target character/container, gear identity, required level, changed counts, equipped/slot impacts, validated/unknown fields, source SHA and proposed change. Require explicit Apply to copy.
- Copy/serialize in a fresh private staging directory; never overwrite input native bytes. Commit the new file to a fresh local workspace identifier only after strict reparse and format-specific comparison. Compare entire native preserved state including opaque bytes/order and unaffected progression (not just display fields). Where fields cannot be verified as preserved, fail closed. Use atomic publication; on failure leave previous and original unchanged, discard incomplete candidate safely and record a sanitized diagnostic.
- First insert a normal known-valid weapon from a permissioned local item definition; test a known level. Validate record count exactly +1, all other gear records unchanged or independently justified format-derived changes, document identity and all unrelated fields preserved, original hash unchanged. Repeat from original in independent run.
- Undo is local: outgoing candidate history and retained source; cancel draft or open earlier verified copy. No remote undo. Cloud restoration not part of this package.

Proposed endpoints: `POST /api/gear/decode`, `POST /api/gear/validate`, `POST /api/gear/plan`, `POST /api/gear/apply` (plan ID and confirmation), `GET /api/gear/history`, `POST /api/gear/cancel`. Never conflate old recipe intent/draft endpoints with an executable plan. Capability gates checked on every server operation, not just hiding buttons.

## PS-07/08 — simple UI and inventory actions

Three screen layout, retaining existing original card and visual language:

1. **Savegames**: import, list local backups, open character/profile, inspect and verify, history of local working copies.
2. **Inventory**: gear list and one card; basic supported inventory/bank tabs, search/filter, select item(s). Main action Add gear; contextual Copy code, Save to Armory, Duplicate, Remove, Move, Sync level. Show only supported actions for this document. No additional full-screen 3D/skill editor.
3. **My Armory**: saved gear references/verified material, game filter, favorite/tags; add to current matching save.

Add gear has a single consistent flow: Select catalog/armory/paste code → review card and effects → choose level + destination → validate → preview diff → apply to new copy. If only a symbolic reference is available, button remains Save research plan, not Add. All UI actions route to shared plans and native engine validation.

Sequence of inventory actions:
- Duplicate a complete verified item within a document; engine handles any native identifier collision rules. Do not assume duplicates are equivalent because names match.
- Remove explicitly selected items with equipped status and counts reviewed, skip/disable if equipped mapping unknown; never silently remove dependencies/other records.
- Move between verified same-document containers with capacity/slot checks; cross-character/profile moves intentionally out of first release (can copy permissioned code/definition into other verified document using Add; don't remove from source). Cross-document atomicity requires a separate later two-file transaction with recovery.
- Sync selected, then equipped, then all supported gear to an observed character level. BL1 raw quality/level index is not display level; BL2 OP is separate, TPS does not inherit OP, BL3 item Mayhem is distinct from character Mayhem. Do not upgrade fields beyond verified range, change character level or change raw quality as a side effect. Support preview of skipped opaque records or block whole operation if complete safety cannot be established.
- Multi-select uses stable original refs, deterministic ordering, batch atomic apply; never partially write after a failure. No bulk deletion without review; no duplicate purge by name.
- Each operation has an independent capability flag and positive/negative fixture, readback and invariant tests before enabling.

## PS-09 — adapters per title

Keep the BL1 GPL executable and its license/source obligations. Finish compatible macOS native build/running smoke for optional BL2/BL3. Evaluate dedicated zlib TPS source [Gibbed.BorderlandsOz](editor-feature-audit.md#separate-tps-engine-identified), isolate dependencies, maintain separate native GameInfo and selectors, no code-copy into incompatible licenses. Do not depend on Windows GUI.

For each adapter, get strict inspect/no-op fixtures first, then native code roundtrip, complete candidate resolver, correct level/slot semantics, one ordinary weapon addition, other gear categories, duplicate/move/sync. BL3 profile bank/lost loot is a distinct document; profile writes and cross-file moves remain disabled until separately verified. Run macOS/Linux/Windows when supported; actual Xbox format needs own evidence. Do not import more third-party resource databases into public source; use authorized private catalog files and license/provenance checks.

## PS-10 — only useful extras

Search/sort by observed level/type/rarity/manufacturer/element/DLC and favorite/notes. Type grouping for weapons, shields, grenade mods, class mods and game-specific relics/oz kits/artifacts when independently supported. Show unknown values as unknown. Lightweight two-card comparison only when matching stat units and provenance; do not calculate damage from raw quality or inaccurate unverified formula. Add capacity/SDU and equipped status read-only when observed; changes deferred until necessary and separately verified.

## Test strategy and release decisions

| Test suite | Examples |
|---|---|
| Contract and data | Unknown enum, duplicate refs, malformed/oversize input, missing engine, mismatched game/edition/document/profile, wrong serial, invalid catalog source |
| Armory | Fresh/migrated DB, persistence, no mutation of original save/catalog, import/export with untrusted validation flags, malformed data, cross-game selection rejected |
| Codec/validation | Valid owned or synthetic codes, wrong prefixes, checksum/version errors, missing required parts, DLC/edition unknown, out-of-range levels, no unknown-field loss |
| Plans and transactions | Base hash stale before Apply, wrong target, capacity full, collision, unsupported action, cancellation, failure midway, atomic publication/recovery, complete native diff |
| Integration | Real isolated engine fixture by game/platform/document, no-op byte identity, one controlled verified local item change; then operation-specific fixture and repeat |
| UI | Loopback token, no credential/serial logging, keyboard navigation, narrow-screen check, unsupported actions disabled; user can perform Add with minimal interactions |
| Restoration | Separate G4, supported method only, fresh backup and explicit approval, readback and disposable character in-game check; not run automatically in CI |

Definition of done for any code task: tests added and passing, pinned source/license notes, docs and capability matrix updated, no game dumps, secrets, actual backups or arbitrary logs on GitHub, no hidden writes; inspect real native format only when authorized. Never report synthetic test success as real game support. If a capability is unavailable, state it explicitly rather than hiding or inventing a substitute.

Release targets:
- **R1 — Armory & Code Explorer:** local reference library + reviewed codec for supported local format, synthetic plans, no binary writes needed.
- **R2 — BL1 local editor:** proven first insertion into a new local file (G3) plus simple UI, individual code import/export, own Armory reuse; actual Series S only if format evidence proves it.
- **R3 — Inventory toolkit:** validated duplicate/delete/move/sync and safe batch, working-copy history, basic filters; additional games enabled capability by capability.
- **R4 — supported restoration (optional):** separate G4 evidence; otherwise continue as local-only tool.

The first user-visible demonstration should be selecting a known ordinary item, viewing the card, and generating a validated **local copy** that reopens without unrelated changes. Fancy UI, complete catalogs, and all four adapters are not prerequisites for that narrow success.
