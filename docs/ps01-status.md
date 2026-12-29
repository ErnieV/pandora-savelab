# PS-01 — actual BL1 save feasibility

Status: **in progress; real Xbox evidence requires the owner on their device.** 2026-12-29. No authentication or console access was attempted in this execution environment; no actual save was available, the optional cloud dependency and dotnet executable were not installed here. Existing locally cached synthetic binaries do not establish macOS or Xbox runtime success.

## Verified CI evidence

- [Earlier WillowTree CI run 52616723742](https://github.com/ErnieV/pandora-savelab/actions/runs/52616723742) at f4fae27c7184ac8128f577896afa7f99293ebcbd: Linux, macOS and Windows jobs all succeeded, including .NET build and synthetic WillowTree self-test.
- [Later headless CI run 52625491940](https://github.com/ErnieV/pandora-savelab/actions/runs/52625491940) at 356e500260f3ab1a91084cce46e56a11d336f4dd: Linux and Windows jobs succeeded (.NET build, WillowTree self-test and Gibbed bridge build); macOS job was cancelled. Overall workflow conclusion failure. No job log available for cancelled step; do not infer a code failure or success. Workflow now allows independent matrix jobs to finish and a manual dispatch.
- [BL3 smoke run 52625491904](https://github.com/ErnieV/pandora-savelab/actions/runs/52625491904) at 356e500260f3ab1a91084cce46e56a11d336f4dd: synthetic pinned worker smoke succeeded on Linux, macOS and Windows. This is separate from PS-01, not actual gear or Xbox evidence.
- [Offline CI run 52631817985](https://github.com/ErnieV/pandora-savelab/actions/runs/52631817985) at ea2222516174ac9f8c3cccb745c74244be9e5eed: success before this change. Local Linux Python 3.12.16: 56 offline tests pass with new PS-01 synthetic/mock tests; no dotnet runtime here.

## Owner-controlled experiment (macOS)

Start with [first-run.md](first-run.md). The optional read-only cloud adapter is unofficial; check upstream and applicable terms. Only use your own permitted account and title. Do not pass passwords, device codes, tokens or save files to GitHub/ChatGPT. Stop on denied access, missing metadata, unsupported platform or a request for unexpected permissions.

1. Install Python 3.12+ and .NET 10 SDK on your Mac; in a local private checkout:
   ```bash
   python3.12 -m venv .venv
   source .venv/bin/activate
   python -m pip install -e .
   dotnet build engines/willowtree-headless/WillowTree.Headless.csproj -c Release
   dotnet run --project engines/willowtree-headless/WillowTree.Headless.csproj -c Release --no-build -- self-test
   ```
2. On your Xbox Series S, create a disposable BL1 GOTY test character, save and fully quit the game, let normal sync complete. Review optional cloud dependency before installation. If permitted, on your Mac run the existing read-only commands:
   ```bash
   python -m pip install -e '.[cloud]'
   pandora cloud-login
   pandora cloud-list
   ```
   Authenticate on Microsoft's official sign-in page yourself. If the exact title is listed, use the discovered ID privately (never guess). If not listed/denied, stop and report only the redacted outcome. See [first-run.md](first-run.md) for precise command flags and caveats.
3. Export into a fresh private directory using the exact discovered title ID. Run `pandora verify /path/to/actual/exported-title-folder`, retaining original bytes.
4. Make a controlled ordinary in-game change on the same disposable character (e.g. pick up an ordinary item), save/quit and allow normal sync. Export again to a different fresh directory. Verify the second export. Do not modify or reuse either export.
5. Run the new read-only evidence collector against the two folders containing their respective `export_manifest.json` files:
   ```bash
   pandora ps01-check /path/to/first/exported-title-folder /path/to/second/exported-title-folder \
     --engine engines/willowtree-headless/bin/Release/net10.0/WillowTree.Headless.dll
   ```
   The command verifies both manifests/atoms locally. If exactly one raw WSG candidate per export, it selects that candidate for strict read-only inspection and in-memory no-op roundtrip; otherwise it stops with a clear status. Select explicitly with `--atom-first raw_atoms/FILE.bin --atom-second raw_atoms/FILE.bin` if multiple verified raw WSG candidates exist, using your own local manifests and confirmed matching character. No wrapper extraction, conversion, raw save edit or writes. An optional run without `--engine` only checks backups/candidates.

## Safe result sharing

The command only prints fixed status labels, raw candidate counts, title metadata same/different/unknown, whether selected payloads differ, native inspection/no-op outcomes, and unchanged original checks. It does not print title IDs, paths, private bytes, per-file hashes, account names, character data, stderr or private engine output. No automatic uploads. Share **only this sanitized output**; do not share the actual manifests or saves.

The report status `offline-evidence-collected` means both selected exports passed local checks and both selected raw WSG candidates were inspected and serialized in-memory identically by the supplied local engine. It is not proof of correct title/edition, independent export activity, source permission, coverage of all save variants, actual Xbox compatibility or restoration. The owner must confirm the two exports really came from the same authorized game/character before G1/G2 are reviewed. Mismatched known title metadata, non-WSG candidates, tampering, repairs, invalid engine response, differing no-op and unknown/ambiguous inputs are non-success outcomes; do not bypass.

## Remaining gate

- [x] Offline unit tests and historical CI evidence recorded.
- [x] Repeatable local evidence command and synthetic tests.
- [ ] Owner runs authorized Xbox discovery/export twice on the actual device.
- [ ] Verify raw format and perform strict roundtrip on both owned saves with the local engine.
- [ ] Independently review title/edition/character match and native evidence before any local binary edit.
- [ ] Restoration remains independently gated and disabled.

PS-01 remains incomplete until evidence arrives or availability is explicitly ruled out. Independent G0 work (typed model, reference-only Armory) may proceed using synthetic inputs; do not enable real edit capabilities based on this record alone.
