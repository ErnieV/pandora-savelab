# Cross-game editor feature gap audit

Reviewed 2026-12-29. Scope: a simple personal/offline gear editor, not feature parity with every save editor. This is a source review and prioritized design, not new editing support. The real Xbox save retrieval, platform compatibility, unchanged roundtrip, local copy write and restoration gates remain mandatory.

## Source evidence

| Editor | Reviewed source/artifact | Relevant functionality |
|---|---|---|
| WillowTree BL1 Enhanced | [ucGears.cs](https://github.com/Nicolas-Constanty/WillowTreeBLDEnhanced/blob/8382be2368de2fc7119707d7ae5e856965912eee/WillowTree%23/Plugins/ucGears.cs) (blob 77db1716dbcf317ab8815f34d22fc7154cfcca46), [README](https://github.com/Nicolas-Constanty/WillowTreeBLDEnhanced) | Copy/move/duplicate/delete, duplicate cleanup, clipboard/file/XML exchange, sort/search, all-gear level changes, locker independent of saves. Changelog describes custom locker names/comments/ratings and part info. |
| BL1 Gear Calculator | [README](https://github.com/L0VE-HATE/gear-calculator-source/blob/0927dc445e7ce2535899ff44a672448481babaf6/README.md) (blob 7951208a21b2febfe391c29cfa63b3e721afaffd) | Parts and stat preview, code exchange, sanity warnings, one-click armory presets. No asset import or 3D requirement for Pandora. |
| Gibbed BL2 | [BackpackViewModel.cs](https://github.com/gibbed/Gibbed.Borderlands2/blob/e7afdaf45265024725d55d9d19dfee5ce077ff2b/projects/Gibbed.Borderlands2.SaveEdit/Tabs/BackpackViewModel.cs) (blob 235a99387eaf61a6f8f2c8aecfbd2a21c11beec7), [BankViewModel.cs](https://github.com/gibbed/Gibbed.Borderlands2/blob/e7afdaf45265024725d55d9d19dfee5ce077ff2b/projects/Gibbed.Borderlands2.SaveEdit/Tabs/BankViewModel.cs) (blob 6ea610c8780e49d09f13d1c3125a6ca2bf79807a) | New weapon/item, clipboard import/export, duplicate/delete, bank/unbank, sync equipped/all, DLC-specific asset library set and broken-item lists. |
| Gibbed TPS (BorderlandsOz) | [BackpackViewModel.cs](https://github.com/gibbed/Gibbed.BorderlandsOz/blob/9be5c2d368ffee0ac9d7034c393700cc7a71a3ae/projects/Gibbed.BorderlandsOz.SaveEdit/Tabs/BackpackViewModel.cs) (blob 2e6d91ebff7e78d05d1e794b39926670cde386cc), [BankViewModel.cs](https://github.com/gibbed/Gibbed.BorderlandsOz/blob/9be5c2d368ffee0ac9d7034c393700cc7a71a3ae/projects/Gibbed.BorderlandsOz.SaveEdit/Tabs/BankViewModel.cs) (blob 90cae6ad2d4622d6a7310919e6b5aed083396bd2) | Same workflow as BL2, separate native TPS data and serial helpers. |
| Apocalyptech BL2/TPS CLI | [README](https://github.com/apocalyptech/borderlands2/blob/85a2275a221cb8939c07b2b8c4498a3e403d56ac/README.md) (blob b5b8fee2a46332065b900a5b4406d6f1061695dc) | Bulk item levels, backpack/bank capacity, import/export item collections, character fields. Explicitly not a full arbitrary weapon builder. |
| Apocalyptech BL3 CLI | [Character docs](https://github.com/apocalyptech/bl3-cli-saveedit/blob/d459b28a7e88f1a5ae0f16118272d8a5383b8b04/README-saves.md) (blob b248376dc0298defd88f034397ef5e1dee625dbb), [Profile docs](https://github.com/apocalyptech/bl3-cli-saveedit/blob/d459b28a7e88f1a5ae0f16118272d8a5383b8b04/README-profile.md) (blob 396b09527622f032add061b6b791a5490c1e5037) | Item code lists, bulk level/Mayhem changes, profile bank, capacity/SDUs; separate output for edited saves. |
| ZakisM BL3 | [Item editor](https://github.com/ZakisM/bl3_save_edit/blob/6480a3ceba49ad98fe830697a70fbdd98bc10f3f/bl3_save_edit_ui/src/views/item_editor/mod.rs) (blob c2f7fee93311c6d8f9ffdbacafa21b6903d40a06) | Serial import/copy, sort/filter, search favorite/junk flags, Lootlemon presets, duplicate/delete, all-item levels, categorized parts and anointments, ordering. |
| FromDarkHell BL3 | [MainWindow.xaml.cs](https://github.com/FromDarkHell/BL3SaveEditor/blob/c044e6d6f1fd78b259f2147119fbe2cdbbc7a3ee/BL3SaveEditor/MainWindow.xaml.cs) (blob 2ff9ae915f43350734b6c21acbe3a7660dd889fc), [XAML](https://github.com/FromDarkHell/BL3SaveEditor/blob/c044e6d6f1fd78b259f2147119fbe2cdbbc7a3ee/BL3SaveEditor/MainWindow.xaml) (blob 30fa8ccb0e7d7535f4f6c8875e5710d26a935bcc) | Paste/copy, duplicate/delete, sync equipped/all, force legit parts option, batch level changes, parts and generic parts. |
| KillianM00 BL2 | [README](https://github.com/KillianM00/bl2-save-editor) (blob 9333a9192247669cfd6d2b029688bfca8fbd3d08) | Browser UI, stat preview, code export/import, full item categories, skill tree, part editing, backup. Reference only (restrictive license). |

Features in other editors are evidence of desired workflows, not evidence that they work on the Xbox Series S, nor that all games share identical semantics.

## Shared feature matrix

Status refers to Pandora now. Native BL1 inspection is implemented and synthetically tested, BL2/BL3 optional adapters are experimental, TPS synthetic only. No binary save edits currently enabled.

| Capability | BL1 examples | BL2/TPS examples | BL3 examples | Pandora gap / priority |
|---|---|---|---|---|
| Open save, gear browser, part references, search | WillowTree | Gibbed | CLI / Rust / C# | Basic read-only browser present. Improve exact friendly names/known attributes. P1 |
| New item and one-click preset | WillowTree / Gear Calculator | Gibbed | Rust | 24 symbolic references and sample addition only. Resolve full native definitions; include shields, grenade mods, class mods and game-specific relics/oz kits/artifacts when supported. P1 after feasibility gate |
| Clipboard code exchange | WillowTree text | Separate BL2/TPS native namespaces | BL3 serial | Missing actual item code decode/export/import; private CSV reference storage is not a decoder. P1 |
| Persistent personal armory/locker | WillowTree locker / calculator armory | Code file exchange | Code file exchange / Lootlemon import | Missing user-owned reusable item collection. Private, organized by game; no automatic cross-game conversion. P1 |
| Duplicate, remove, move backpack/bank | WillowTree | Gibbed | Rust / C# (dup/delete); profile bank separately | Missing real actions. Cross-document moves need independent transaction/rollback. P1 |
| Sync selected, equipped or all gear to character level | WillowTree bulk | Gibbed / CLI | BL3 CLI / C# / Rust | Only individual BL1 raw-field draft; no bulk, equipped mapping or legal game level conversion. P1 |
| Sort, filter (type/element/rarity/level/DLC), multiselect | WillowTree tree | Gibbed gear categories, browser editor | Rust sorting/search | Basic text filter and categories only. Add meaningful filters only when observed; unknown not common. P1 |
| Part slot legality and DLC / version constraints | Gear Calculator sanity check | Gibbed asset set and parts | Force legit parts / valid-parts dictionaries | Private source data exists but no resolved slot rules or compatibility validator. P1 |
| Stats/hidden effects and comparison | Gear Calculator | BL2 browser editor | Part metadata in Rust | Cards, source summaries and private text present; no verified native damage/stat calculator or comparison. P2 |
| Favorite/junk/equipped and capacity | Locker ratings | Equipped sync, SDUs | Rust flags, profile capacity | Equipping/flags and trusted capacity not exposed as common capability. P2; use observed data, not inferred flags |
| Deduplicate / transfer loadout / batch plan | WillowTree purge/multiselect | Bulk sync, code files | Batch level / code files | Missing safely scoped multiselect and content fingerprints; never dedup solely by display name. P2 |
| Safeguards: snapshot, validate, diff, restore | Backup warning, validated import | Re-encode checks / broken-item lists | Separate new file, backup | Immutable import and no-op check exist; no transaction journal, working-copy diff or undo yet. P0/P1 |
| Character level, ammo, skill points and currency info | WillowTree | CLI / Gibbed | CLI / C# | Partial read-only fields; native-specific mapping remains incomplete. P2; not a priority over weapons. |

## Separate TPS engine identified

The zlib-licensed [Gibbed.BorderlandsOz](https://github.com/gibbed/Gibbed.BorderlandsOz/tree/9be5c2d368ffee0ac9d7034c393700cc7a71a3ae) repository is a closer headless candidate than trying to treat TPS as a BL2 save.

- [SaveFile.cs](https://github.com/gibbed/Gibbed.BorderlandsOz/blob/9be5c2d368ffee0ac9d7034c393700cc7a71a3ae/projects/Gibbed.BorderlandsOz.FileFormats/SaveFile.cs), blob 3755a6aa819ef9e13c1f9a70e825f6d979237913: explicitly supports PC, X360, PS3, Shield; strict SHA-1, CRC32 and re-encode checks. No explicit Xbox One/Series platform. Do not ignore these checks or substitute a guessed platform.
- [FileFormats project](https://github.com/gibbed/Gibbed.BorderlandsOz/blob/9be5c2d368ffee0ac9d7034c393700cc7a71a3ae/projects/Gibbed.BorderlandsOz.FileFormats/Gibbed.BorderlandsOz.FileFormats.csproj), blob fd36fa4e9f040bc2caf44bc61e6b5a86e9ebba2d: net40, Gearbox.Common, Oz GameInfo and ProtoBufFormats, Gibbed.IO, protobuf-net, SharpZipLib, MiniLZO. Similar porting work to BL2, but no verified native bridge now. Keep separate payload/serial namespace, parser config, tests and resource data.
- [License](https://github.com/gibbed/Gibbed.BorderlandsOz/blob/9be5c2d368ffee0ac9d7034c393700cc7a71a3ae/LICENSE.txt), blob e57ce3dabe96cb5452deb7ffe7adabad098e2d10: zlib; dependencies and game-derived resources require independent review.

## Concrete design proposal

### P0: save feasibility first

Prove authorized backup of the actual Xbox title, strict parser recognition, source hash, roundtrip and unchanged unrelated data. Then add one item to a new disposable local file. Verify it by reparsing and, only through the supported restoration pathway, in game. Never modify originals or upload before restoration gate. A valid serial or a known hybrid does not guarantee in-game persistence.

### P1: one user-friendly gear workflow

1. **Add gear**: search curated or local catalog, select supported category, choose required level, optional game-specific selectors (element/OP/Mayhem/anointment only where supported), paste same-game code or pick from My Armory, preview compatibility, target backpack/bank.
2. **My Armory**: private local store with game, edition, code format/engine version, native code or opaque verified item material, display name, notes/tags/favorite, source provenance and optional observed stats. Saving to the armory does not edit a game. Import/export a collection only with the user's own or permissioned material. No external automatic publishing. Reference-only recipes remain nonexecutable.
3. **Inventory actions**: duplicate, remove, move, multi-select, sync selected/equipped/all. Validate source hash, exact record identity and scope, native capacity, allowed level and format. No name-only identity. Don't treat profile banks like character backpacks. At first allow only successfully decoded, same-game gear; locked/opaque/unknown records remain untouched.
4. **Review and apply to copy**: item before/after, count/equipped/slot changes, unsupported fields, warnings and exact target. One explicit apply creates a separate file. Cancel/undo cancels a draft or returns to a verified retained working copy; never silently roll back cloud. Failure leaves originals and any earlier version untouched.

A suggested adapter interface, not currently implemented: inspect, decode/encode native item code, resolve item definition, validate build, plan inventory operation, apply validated plan to copy, reparse and compare unrelated fields. Provide independent capability flags per game, edition, platform, engine revision and document kind. Do not use the lossy UI display model for serialization.

P1 acceptance examples: reject malformed/wrong-game code (including BL2 vs TPS), unknown serial revisions and wrong target bank; no guessed part refs; verify copy remains stable through readback; copy a validated build between same-game characters without sharing identity; ensure sync skips opaque records and distinguishes equipped from all; reject stale plans and confirm no unrelated changes; make accidental duplicate removal reversible. Tests first use synthetic or explicitly permissioned fixtures.

### P2: helpful secondary features only

Named presets for loadouts, quick stat/effect comparisons with unknown values clearly marked, search/sorting and favorite/notes filters, SDUs/capacity and equipped status read-only when observed. Later support a separately gated capacity-change plan if required. Show only native-supported fields. More conventional game-specific gear categories should use the existing item card and shared inventory view, not a separate UI per game.

Defer full character cosmetics, 3D rendering, skill trees, quest editors, challenge/achievement manipulations, arbitrary raw editing, profile key or currency manipulation. No online competitive advantage or public modified-account data. These are not required for simple weapon insertion and can introduce unrelated save changes.
