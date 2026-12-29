# Weapon recipe research

The local UI's **Weapon recipes** tab contains a small, curated reference
catalog, available offline without an Xbox session. It is not yet a native weapon
generator. Names and slot labels are descriptive, not serialized object IDs.
No game assets, textures, complete databases, or third-party weapon codes
are bundled.

## Evidence and edition

| Status | Meaning |
|---|---|
| documented | BL1 hybrid explicitly described by a weapon-specific source; not a console validation |
| reference | Named weapon or conventional god-roll research link; no exact optimal build asserted |
| edition-warning | Historical hybrid with evidence of a change in Enhanced |
| mod-only | PC mod project describes these combinations as blocked in the unmodified game; no Xbox preset |

Every record starts with `seriesSVerified: false`. The catalog contains
five documented hybrids, one edition warning, eight PC-mod research leads,
and four god-roll references for BL1; plus two named weapon references each for BL2, TPS and BL3 (24 total). It is intentionally not exhaustive. A
god-roll is an optimized conventional item, not necessarily a hybrid;
damage, fire rate, handling, element and character build can change what
is optimal.

The [Lootlemon BL1 weapon catalog](https://www.lootlemon.com/db/borderlands-1/weapons)
and individual source links document named weapons and part choices.
The [More Hybrids SDK mod](https://bl-sdk.github.io/willow1-mod-db/mods/morehybrids/)
specifically reports eight blocked combinations and the restoration of
Dove Hornet in Enhanced; these are not promises of Xbox support.
The [Gear Calculator source](https://github.com/L0VE-HATE/gear-calculator-source)
is a useful future reference for stat calculations. Its MIT grant covers
its own code, not the underlying game assets or original third-party files.
Review and pin the source before adopting any independently licensed code.
No code from these sources has been imported here.

## Path to actual presets

1. Establish actual console payload access and byte-identical no-op roundtrip.
2. Collect part references observed in consenting users' own saves, recording
   format revision, game edition, type and source evidence.
3. Map each symbolic component to exact verified references and slot types.
   Retain unmapped parts as unknown, never guess their identifiers.
4. Implement a separate, validated recipe-to-draft resolver with all required
   slots, item type, legal level, edition, provenance and compatibility checks.
   Preview the original and proposed parts without writing a save.
5. On a disposable local copy only, test serializer preservation and, where
   authorized and supported, test that the item survives game restart.
   Record failures as well as successes. Restoration remains separately gated.

A source describing a PC drop or showing a clipboard code does not establish
legal parts, injectability, persistence, or compatibility on Xbox. The
existing level/quality draft operation remains independent of this catalog.
Sources are linked for manual inspection, not scraped automatically.

The Add weapon screen filters by game, renders an original card and accepts a desired level. In sample mode it adds a reference to the in-memory inventory. On a parsed real character it saves only an unresolved JSON intent (source hash, recipe ID, desired level and source links), explicitly non-executable. Warning/mod-only recipes and cross-game plans are rejected. No native file is modified.

The card distinguishes source-linked effect summaries and warnings from original red text. Documented BL1 hybrids have component-specific notes. See [weapon text sources and optional private text overlay](weapon-texts.md).
