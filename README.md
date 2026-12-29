# Pandora SaveLab

An experimental, cross-platform toolkit for backing up and inspecting **your own** Borderlands (Game of the Year Edition) save games on Xbox One / Xbox Series X|S, starting with the Xbox release included in the Borderlands Legendary Collection.

**Status: v0.1.0 research prototype — offline tools implemented; Xbox console access unverified.**

The project aims to make save-game preservation and local experimentation possible without owning an Xbox 360. macOS is the primary development platform; Windows and Linux are secondary targets. No console modifications are required by the proposed approach.

This is an independent fan project, not affiliated with Microsoft, Xbox, Gearbox or 2K.

## Quick start

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
pandora --help
# Optional local UI after building the headless engine
pandora ui
python -m unittest discover -s tests -v
```

For user-authorized read-only cloud experiments, see [the Mac setup and test guide](docs/first-run.md). The optional `cloud` extra pins the upstream downloader; install it only after review. Local tools require no credentials or third-party dependencies.

WillowTree is the first editing backend. A [standalone GPL headless .NET 10 engine](engines/willowtree-headless/README.md) compiles and passes synthetic tests on Linux, macOS and Windows; actual console save compatibility remains to be verified. The [file handoff](docs/willowtree-integration.md) is also implemented.

The [local UI](docs/local-ui.md) brings the save library, Xbox gamerpic lookup, raw cloud export and inventory inspector into a single loopback workspace. Edit plans are local drafts; binary save editing is not enabled.

[My Armory](docs/ps03-status.md) stores private references and opaque user-supplied codes across all four games, independent of savegames. Local search, tags, favorites and confirmed JSON import/export are implemented; no native gear insertion.

Build a private searchable weapon data catalog from authorized local sources with [pandora-catalog](docs/local-catalog.md). The public repository contains the importer and pinned source inventory, not game data dumps.

The [weapon recipe catalog](docs/weapon-recipes.md) lists documented hybrids, edition warnings, PC-mod research and god-roll references in the UI. The compact original weapon cards and Add weapon workflow cover all four games; sample additions work in memory, real saves only produce non-executable addition plans. No executable presets or Xbox compatibility are claimed.

The [universal editor design](docs/universal-editor.md) now uses a shared view model across BL1, BL2, The Pre-Sequel, and BL3. BL1 is wired; optional BL3 character/profile and separate BL2/TPS bridge integration candidates require external setup. BL3 pinned synthetic CI passed; actual native BL2/TPS library execution and console compatibility remain unverified. See [native engine setup](docs/native-engines.md).

See [cross-game editor feature audit](docs/editor-feature-audit.md) for missing shared workflows and the separate TPS source, and the [implementation plan](docs/implementation-plan.md) for the prioritized work packages, acceptance tests and release gates.

See [documentation index](docs/README.md), [roadmap](docs/roadmap.md) and [contributor / agent guidance](AGENTS.md).

## Project goals

- Discover the installed/played Borderlands edition through the user's own Xbox account.
- Determine whether its cloud-save containers can be accessed with an authorized session.
- Download an exact, verifiable backup without modifying cloud storage.
- Identify the save format and inspect characters, inventory and weapon components offline.
- Preserve unknown fields, quest progress and unrelated save data.
- Investigate safe restoration of a modified save only after read-only access and format compatibility are established.
- Eventually offer a local inventory and weapon workshop for personal, offline play.

## Prior art and upstream projects

These projects provide the starting points for the research. We do not assume that any of them currently supports Xbox Borderlands GOTY.

| Project | Role |
|---|---|
| [Xbox Cloud Save Downloader](https://github.com/ardax12/xbox-cloud-save-downloader) | Python-based, read-only cloud save export; interactive Microsoft authentication, title discovery, container and binary payload downloads. Primarily targets PC/Game Pass saves. |
| [LoozyEditor](https://github.com/Kl3tuS-X/loozy-editor) | Experimental Xbox One / Series X\|S cloud save editor; useful reference for backup, concurrency checks, uploads, verification and restoration. Uses Windows-specific Xbox app authentication. |
| [WillowTree# (current upstream)](https://sourceforge.net/projects/willowtree/) | Existing Borderlands 1 save editor and reference for save formats and inventory editing. |
| [WillowTree# (original source archive)](https://github.com/xanderfrangos/willowtree) | Historical C# source; archived and outdated. |
| [WillowTreeBLDEnhanced](https://github.com/Nicolas-Constanty/WillowTreeBLDEnhanced) | Community fork targeting Borderlands GOTY Enhanced; console compatibility still requires verification. |
| [WillowTree community fork](https://github.com/LiquidDeath911/WillowTree) | Additional Borderlands save-format and editor research. |
| [Microsoft Xbox Connected Storage developer documentation](https://learn.microsoft.com/en-us/gaming/gdk/docs/tools/tools-services/live-connected-storage-tool) | Official background on game-save storage and developer tooling. Developer access is not equivalent to unrestricted consumer access. |
| [Gearbox save import documentation](https://support.borderlands.com/hc/en-us/articles/40048563353875-Borderlands-Importing-Old-Saves-To-Game-of-the-Year-Edition) | Official previous-generation character import route; not the primary solution for this project. |

Check the exact upstream licenses and commit revisions before copying code. Preserve attribution, license notices and source obligations. Prefer isolated adapters over maintaining large forks. Do not copy game assets or proprietary binaries into this repository.

## Technical findings

### Downloader

The relevant upstream Python modules are located under `src/xbox_save_harvest/`:

- `auth/oauth.py`, `auth/xbox.py`, `auth/signing.py`, `auth/session.py`: authentication and session management.
- `discovery/titlehub.py`: title discovery and game metadata.
- `storage/connected.py`: read-only cloud container, manifest and payload retrieval.
- `export/`: raw backups and reconstruction.

Core dependencies are `httpx` and `cryptography`; the project requires Python 3.12+. Much of the inspected code is platform-neutral, although macOS operation has not been tested.

The first potential experiment requires no new save editing code. After reviewing the source, dependencies, and service terms, use the existing upstream CLI on an account you control:

```bash
xbox-save-harvest login
xbox-save-harvest list --filter "Borderlands" --probe-storage
xbox-save-harvest export --filter "Borderlands" --out-dir ./private-saves
```

These are upstream commands, not implemented Pandora SaveLab commands. Discovery alone does not establish access to a title's save data. Confirm the exact title and platform; do not guess identifiers or retry access denials.

### LoozyEditor

Relevant modules under `engine/xbox_cloud/`:

- `storage.py`: container/manifest operations.
- `backup.py`: backup and verification.
- `workspaces.py`: isolated working copies.
- `uploads.py`: upload preparation, conflict checks and read-back.
- `transport.py`: request handling and error classification.
- `native_bridge.py`: Windows-specific integration and authentication.
- `discovery.py`: game discovery.

The native bridge is not directly portable to macOS. Whether authorized sessions from the downloader support the necessary console operations is unknown. A macOS-first tool should use supported authentication and a small transport interface rather than port the Windows broker wholesale.

Both repositories were reviewed at source-module level; neither has been fully audited or tested against a live Borderlands Xbox account.

## Architecture

```mermaid
flowchart TD
    CLI[Local CLI] --> Auth[Authorized account session]
    Auth --> Discovery[Title discovery]
    Discovery --> Read[Read-only storage adapter]
    Read --> Backup[Immutable backup + hashes]
    Backup --> Workspace[Isolated working copy]
    Workspace --> Inspect[Format detection and parser]
    Inspect --> Editor[Optional offline editor]
    Editor --> Validate[Round-trip and validation]
    Validate --> Review[Explicit user review]
    Review -. Future, gated research .-> Restore[Authorized restoration adapter]
```

Keep cloud storage independent of the Borderlands parser. Backups and offline analysis must work without any write capability. If official or permitted consumer access is unavailable, stop cloud integration rather than circumvent access controls.

## Planned repository layout (not all modules exist yet)

```text
pandora-savelab/
  README.md
  LICENSE
  pyproject.toml
  .gitignore
  docs/
    research.md
    save-format.md
    compatibility.md
    security.md
  src/pandora_savelab/
    cli.py
    auth.py
    discovery.py
    storage/
      read.py
      backup.py
    formats/
      detect.py
      borderlands.py
    inventory/
      models.py
      validation.py
  tests/
    fixtures/       # synthetic or redistributable, scrubbed samples only
    test_backup.py
    test_formats.py
    test_cli.py
```

A write adapter is intentionally omitted from the initial tree. No account data, personal save files, credentials or cloud responses belong in public source control.

## Roadmap

See [phase-by-phase roadmap with acceptance criteria](docs/roadmap.md). The critical gate is a real verified read-only console export.

## CLI status

```text
pandora cloud-login       # optional upstream sign-in
pandora cloud-list        # discover Borderlands titles (optional upstream)
pandora cloud-export --title-id ID --out-dir NEW_DIRECTORY
pandora verify BACKUP     # verify upstream-exported atom hashes offline
pandora inspect FILE      # offline signature/size/hash inspection
pandora diff A B           # offline binary comparison summary
pandora willowtree-stage BACKUP --atom raw_atoms/FILE.bin --out-dir NEW_DIRECTORY
pandora willowtree-review HANDOFF_DIRECTORY
pandora headless-inspect FILE --engine PATH_TO_DLL
pandora headless-roundtrip FILE --engine PATH_TO_DLL
```

Future commands such as `edit` and `restore` require explicit design review and separate acceptance tests.

## Security and privacy

- Use only accounts and save data you have permission to access.
- Do not use the project to evade platform restrictions, access unrelated accounts or interfere with other players.
- Keep OAuth/device codes, access and refresh tokens, private keys, account identifiers and save payloads local. Never post them in issues, logs, screenshots or commits.
- Do not run third-party executables blindly; inspect source and pin dependencies first.
- Store secrets with OS-supported protection where practical; never commit session caches.
- Exclude private saves, backups, logs, session files, environment files and workspace exports from Git.
- No production cloud credentials or live write operations in CI.
- Respect authentication failures, permissions, service limits and terms.
- Treat save data as untrusted input; enforce safe file paths and bounded parsing.
- Test with expendable characters first. Before any authorized restoration, fully close the game and confirm cloud synchronization; do not rely on Quick Resume.

Saving or restoring data may result in lost progress, compatibility issues or platform account restrictions. There is no guarantee this project will work on the Xbox console edition.

## Open research questions

1. Can an authorized consumer session retrieve the Xbox-only Borderlands GOTY save containers?
2. Does title discovery return the storage identifiers required for this title, and do they correspond to the console edition?
3. Is the retrieved payload a WillowTree-compatible save or a different console-specific wrapper?
4. Is it possible to faithfully preserve and reserialize unknown fields?
5. Is a permitted restoration mechanism available for this title without an Xbox 360?
6. Can macOS support the required authorized authentication without Windows-specific components?

The first question is the critical go/no-go gate. Avoid building a full weapon editor before Phase 1 is complete.

## Contributing

Contributions to reproducible read-only research, local save format analysis, documentation and tests are welcome. Include the relevant game edition, test platform, upstream version and sanitized evidence. Never attach credentials, actual account identifiers or personal save data.

## License

New Pandora SaveLab code uses MIT. Third-party code retains its own MIT notices in `third_party/`; see [NOTICE.md](NOTICE.md). The isolated engines/willowtree-headless component is GPL-3.0-or-later with its own license and original source notices; it is not part of the MIT Python package.
