# PS-05 — evidence-only candidate resolution (BL1)

**Implemented offline subset:** private BL1 text decoding and encoding gateway,
explicit namespace and strict response identity checks, independent canonical
wire equivalence, read-only exact-reference lookup, per-slot evidence report,
CLI and My Armory check. **Full PS-05 acceptance remains blocked on genuine
native data and reviewed compatibility evidence.** Every candidate remains
nonexecutable and native validation is unknown.

## Why this is not yet a native validator

The inspected pinned WillowTree source
[db.cs](https://github.com/Nicolas-Constanty/WillowTreeBLDEnhanced/blob/8382be2368de2fc7119707d7ae5e856965912eee/WillowTree%23/db.cs)
(blob a34363fb97209a2f50672e75b04be60d5ed70a7c) provides naming, part attributes,
rarity and effective level/stat routines. The local catalog is a metadata
projection; its source labels are supplied by the user. It does not contain
an independently proven native slot/edition/DLC compatibility matrix.
A matching localization key or name is not proof of a loadable native item.
Symbolic calculator tokens are not converted to package paths.

The gateway requires an explicitly selected four- or six-value BL1 text layout
and weapon/item kind. A malformed code or unexpected codec response is rejected.
The raw signed halves are kept intact; no level arithmetic or large-level
heuristic is applied. The checker performs exact case-sensitive native ref
lookup in the same game and **exact selected catalog edition label**. No
fuzzy matching, cross-game conversion, empty-slot filling or asset downloads.
The read-only SQLite snapshot returns bounded source matches including source
SHA-256, source label, format, locale and record kind; these are catalog
provenance, not attested build identifiers.

Slot statuses:

- matched-local-reference — exact catalog key found, not native validation;
- unresolved-exact-reference — no exact entry for game and selected label;
- empty-slot-unverified — empty string or None, optionality not established;
- catalog-unavailable — local catalog does not exist;
- edition-not-selected — no exact label supplied;
- excessive-source-matches — too many matches for a bounded report.

Even 100% matching references never enables insertion. A target document has
not been validated; required slot cardinality, exclusivity, edition, DLC,
native level constraints, full record and strict readback remain unknown.
There is no native write, and no new native fingerprint or executable plan.

## Use

Build the [headless engine](../engines/willowtree-headless/README.md) and
optionally build the [private catalog](local-catalog.md) with authorized data.
Read an authorized code from stdin, keeping output private:

```sh
pandora gear-check --engine engines/willowtree-headless/bin/Release/net10.0/WillowTree.Headless.dll \
  --format willowtree-bl1-text-v4 --kind weapon \
  --edition "Exact label from your catalog manifest" < private-code.txt
```

Omit edition to decode without reference matching. Exit code 0 means the
evidence report was produced, not that the weapon is valid. In My Armory,
select a BL1 opaque code and select its **known** layout/kind, optionally
provide an exact catalog edition label, then check. The canonical text can
be copied manually; the original stored code remains untouched. Reference
recipes cannot be converted into native codes without trusted complete data.
The token-checked POST /api/gear/check accepts only game, format, kind, code,
edition; it uses the configured local engine/catalog, never an arbitrary path.

## Tests and gate

Offline tests exercise the mocked native boundary, source text matching,
mixed namespace, wrong revision, malformed responses, exact edition and
case, symbolic and cross-game mismatch, missing catalog, complete matches
remaining unknown, token checks and immutable save/catalog. The native
cross-platform smoke script checks the actual Python-to-C# boundary using
synthetic inputs and a synthetic local catalog. No proprietary game data
or private save is used.

PS-06 cannot begin real insertion until PS-01/G2 and full PS-05 acceptance
are proven. PS-07/08 native insertion, PS-09 native format verification
and PS-11 restore remain separately gated. Do not treat this report as a
replacement for an authorized target save.
