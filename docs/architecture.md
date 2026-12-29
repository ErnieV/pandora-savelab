# Architecture and interfaces

## Implemented

- cli.py: command parsing, dispatch and exit status.
- cloud.py: optional subprocess wrapper around the pinned upstream CLI; fixed actions (login, Borderlands listing, exact-ID raw export); no write or generic network command.
- offline.py: streamed SHA-256, local v1 export verification, signature hints and binary comparison.
- headless.py: optional local process adapter to standalone GPL .NET engine.
- willowtree.py: verified file handoff and review for a separately installed WillowTree editor; no GPL source bundled.
- upstream_helpers.py: MIT pure functions from LoozyEditor.
- tests/: synthetic regression fixtures, no network.

All payloads remain on the user's machine and outside Git. A new export directory is required. The wrapper does not certify installed dependency integrity; install only the reviewed pinned revision in an isolated environment.

- editor_engine.py: read-only adapter boundary, raw WSG plus opt-in native BL3 and Gibbed BL2 bridge; see native-engines.md.
- editor_model.py: versioned display projection and capabilities; BL2/TPS/BL3 synthetic previews.

See [universal editor design](universal-editor.md) for the source audit and native write contract. The display model is intentionally not a save serialization schema.

## Future layers

1. Read-only storage provider interface returning metadata and streamed bytes, independent of any game.
2. Backup immutable by convention: content hash + raw manifest + original payload, with an isolated workspace copy for parsing.
3. Format detector and per-version parser: explicit byte order and bounds, no fallback guesses for unsupported structures.
4. Inventory domain model: typed symbolic references to part IDs, level and quality; no proprietary assets in the repo.
5. Planned changes encoded separately from original saves, validated structurally before serialization.
6. Restoration interface only after documented permission and testing gates; no implementation now.

## Exit status

0: command succeeded (verify: all checks passed).
1: local verification found inconsistencies.
2: invalid local input or file/process operation failure.
Cloud commands return the upstream process status when launched successfully.

## Trust boundaries

Account session and upstream dependency are private local concerns. Remote metadata and save contents are untrusted bytes. Never deserialize arbitrary executable objects. A local manifest checksum is not a proof of remote origin, a supported format or future restoration.

The optional local UI (ui.py, ui_cloud.py, web/) connects the existing provider and separate engine using only a loopback server and explicit opt-in account actions. Drafts are JSON sidecars, not modified saves. See local-ui.md.

### Private Armory (PS-03)

The local workspace owns a separate transactional SQLite collection of
game-scoped references and opaque user codes. It does not depend on the
native engine process or rebuildable catalog database. The loopback UI
accesses it through token-checked routes; imports require preview and
confirmation, and no native insertion capability is granted. See
[Armory status](ps03-status.md).

### Gear exchange and candidate evidence (PS-04/05)

The GPL engine owns the strict BL1 text exchange codec. The MIT Python gateway uses private stdin and verifies the returned namespace, flags and canonical text. The candidate checker performs read-only exact reference lookups in the local catalog; all native validation and mutation remain disabled. See [PS-05](ps05-status.md).

### Explicit TPS engine routing (PS-09)

The read-only Gibbed reflection executable selects BL2 or TPS namespace and revision explicitly, with separate library directories and PC/legacy X360 settings. No game inference from compression or wrapper. See [PS-09](ps09-status.md).
