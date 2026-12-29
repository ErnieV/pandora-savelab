# First run (macOS, Windows, Linux)

Start with Python 3.12 or newer and Git. macOS examples use a POSIX shell; on Windows activate with .venv\Scripts\Activate.ps1 instead.

## 1. Offline setup

```bash
git clone https://github.com/ErnieV/pandora-savelab.git
cd pandora-savelab
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
pandora --help
python -m unittest discover -s tests -v
```

This does not require Microsoft credentials or install the optional cloud adapter. The local CLI has no third-party runtime dependencies. The build tool may need a package install.

## 2. Prepare a controlled experiment

- Read the pinned upstream code and applicable Microsoft/Xbox terms. This is an unofficial third-party adapter, not an officially supported consumer API.
- Use only a permitted account and title you control; a disposable test account or character is preferred.
- Start the GOTY Edition, create a test character, save, return to the dashboard and fully quit the game. Allow normal cloud synchronization.
- Keep output outside the checkout, preferably on an encrypted disk. Treat saves, manifests, session caches and logs as private.
- Confirm the upstream project does not unexpectedly ask for passwords, tokens or access beyond the intended account. Sign in only at the official Microsoft page. Do not send device codes to maintainers.

## 3. Optional authorized cloud experiment

Install the upstream dependency at the pinned revision in the existing virtual environment, only after review:

```bash
python -m pip install -e '.[cloud]'
pandora cloud-login
pandora cloud-list
```

The wrapper uses the current Python interpreter to run the existing upstream CLI. It does not supply client credentials, request additional permissions, or implement an alternative login flow.

If the exact Borderlands GOTY title is visible, note its numeric TitleId privately. Several editions can share similar names. Do not guess missing IDs. Missing metadata is an inconclusive result, not a reason to bypass service restrictions.

Optionally probe the listed Borderlands titles read-only:

```bash
pandora cloud-list --probe
```

If authorized storage exists, substitute the ID reported by discovery, and choose a new output directory whose parent exists:

```bash
mkdir -p "$HOME/pandora-private"
chmod 700 "$HOME/pandora-private"
pandora cloud-export --title-id YOUR_DISCOVERED_ID --out-dir "$HOME/pandora-private/export-01"
```

The CLI refuses an existing output directory and requests raw export only. Partial exports remain private; do not treat them as complete. If an authorization or permission error occurs, stop. Do not change identity claims or probe guessed title identifiers. A 404 or empty storage can also mean the title is not accessible by the upstream mechanism.

## 4. Offline verification

The exported title folder containing export_manifest.json and raw_atoms/ is the input directory for verify:

```bash
pandora verify "/path/to/exported-title-folder"
pandora inspect "/path/to/raw_atoms/example.bin"
pandora diff "/path/to/first.bin" "/path/to/second.bin"
```

Verify checks local consistency, unique payload hashes, declared sizes and record counts. It does not prove that Microsoft will accept the save for restoration. Inspect only identifies candidate signatures, not characters or item properties. Diff reports same-offset changes; it is not a structural parser.

## 5. Report results

Share a redacted result using [the research record](research-record.md). Do not share screenshots of login codes or full upstream logs. Never upload real save data to public GitHub. Phase 1 is complete only after a real console save is exported and verified more than once.

## 6. WillowTree handoff

After verification, follow [the WillowTree integration guide](willowtree-integration.md) to stage a candidate WSG atom in a private directory and compare a local edited copy. This does not require or implement cloud writes.

For the two-export redacted PS-01 procedure see [PS-01 status](ps01-status.md). The new evidence collector does not upload data or modify any save.
