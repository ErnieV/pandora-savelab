# Build the private weapon data catalog

The public repository contains the original importer, schema, synthetic tests and a pinned [source inventory](catalog-sources.json), **not the extracted game assets, localization databases, third-party serial databases or private saves**. Obtain only inputs you are authorized to use. No downloader, extraction of protected game files, site scraper, or automatic upstream checkout is provided. The source inventory records the observed paths/revisions; the builder reads user-selected local files, records their actual SHA-256, and never claims these hashes match the stated upstream revision unless independently checked.

## Create

Install the project (Python 3.12+, standard library only):

```bash
python -m pip install -e .
```

Outside the repository, prepare a JSON manifest with one entry per local file. Example with fictitious file names:

```json
{
  "schemaVersion": 1,
  "sources": [
    {
      "format": "willow-titles",
      "game": "bl1",
      "edition": "GOTY Enhanced",
      "locale": "en",
      "label": "My authorized WillowTree-compatible titles",
      "path": "local-catalog-inputs/titles.ini"
    },
    {
      "format": "gear-calculator",
      "game": "bl1",
      "edition": "GOTY Enhanced",
      "locale": "en",
      "label": "My authorized local component data",
      "path": "local-catalog-inputs/gearData.json"
    },
    {
      "format": "localized-csv",
      "game": "bl2",
      "edition": "My installed edition",
      "locale": "en",
      "label": "My own exact-reference localization table",
      "path": "local-catalog-inputs/bl2-localization.csv"
    }
  ]
}
```

Delete inapplicable entries, use your own paths and actual edition/locale. A relative input path is relative to the manifest. The same manifest can hold multiple games and editions.

```bash
pandora-catalog --workspace "$HOME/.pandora-savelab" build --manifest "$HOME/local-catalog-manifest.json"
pandora-catalog --workspace "$HOME/.pandora-savelab" search --game bl1 "nemesis"
pandora ui --workspace "$HOME/.pandora-savelab"
```

Alternatively run `PYTHONPATH=src python -m pandora_savelab.local_catalog` with the same arguments from the repo. SQLite core tables are created automatically. The builder prints source format, game, imported row count and SHA-256, never the source text itself. Search intentionally prints local matching text. Add `--include-payload` to see the structured source fields as well. Keep that output private. To rebuild with a changed manifest, add `--replace` to build; on invalid input the previous database is preserved. A source input is bounded to 64 MiB (including decompressed size) and generated file permissions are private. The DB is read-only to the UI. No external dependencies.

## Formats

| Importer | Game | Contents and limits |
|---|---|---|
| willow-titles | BL1 | Ordered INI assignments, exact section ID, PartName, NoConstraintText, Description; repeated lines are retained. |
| willow-partnames | BL1 | NameTable key/name assignments. |
| willow-components | BL1 | Section-keyed component data and raw modifier assignments; keys remain symbolic because package IDs are not independently validated. |
| gear-calculator | BL1 | All JSON top-level sections, searchable symbolic slots and parts, descriptions and full original per-part payload including numeric modifiers. Does not fabricate full native IDs from tokens. |
| bl3-part-effects | BL3 | Part/Positives/Negatives/Effects CSV, symbolic part identifiers. |
| bl3-balance-csv | BL3 | Headerless two-column balance/name CSV. |
| bl3-item-links | BL3 | Item name, code, source link; private reference only, never executable. |
| name-map | Any | JSON object whose values are strings (also .json.xz). Searchable names, no inferred association. |
| json-resource | Any | JSON object (also .json.xz); stores top-level resource sections with original JSON values, not a native decoder. |
| localized-csv | Any | Explicit user-supplied CSV mapping exact native references: columns `reference,name,flavor,description`. Only actual observed same-game exact refs match a save. |

The full source files are not changed. The builder indexes the relevant data and preserves structured input payloads in the private SQLite catalog; it is not a byte-for-byte archive of the originals. Keep the original authorized files separately. The source inventory is not a promise all formats have been tested against a current real installation. Tests use synthetic data for every format.

## Display and safety

Same-game exact native-ID matches of flavor/ability text can appear on existing inventory cards when a parsed save is inspected. A conflicting local edition, locale or different text for the same key is skipped; a manually entered private [card overlay](weapon-texts.md) takes precedence. Edition tags are supplied by the user, not verified by the engine. A symbolic part, balance name or item code never becomes an exact native ref by guessing. Source labels and text are displayed locally; no field is executed. No automatic merging of different editions or proof of compatibility. Named recipe cards still require explicit recipe associations (see private overlay); the existing 24 reference recipes remain independent. Imported names/modifiers are searchable metadata, not computed stats or executable recipes.

This is not a full localization database for BL2/TPS/BL3: source coverage varies and the upstream repositories do not supply a verified complete text mapping for those games. More sources may be registered via the generic authorized input adapters after validating format and provenance. No 3D assets, images, voices, game binaries or complete third-party game dumps are published. No save modification or Xbox cloud writes.
