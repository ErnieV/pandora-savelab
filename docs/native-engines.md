# Optional native BL2, TPS and BL3 engines

The shared editor now has explicit external format adapters. Native engines
are opt-in, local, read-only and separate from account/cloud features.
All BL2, TPS and BL3 results are experimental; Xbox compatibility remains
unproven. No modification/export or upload command exists.

## Borderlands 3 — Mac setup

Use a separate virtual environment outside the repository. Review the
upstream and transitive dependencies before installing. We reference the
pinned upstream code only; no library, game-derived serial database, or
third-party weapon data is copied into Pandora or redistributed.

```bash
python3.12 -m venv "$HOME/.pandora-bl3"
"$HOME/.pandora-bl3/bin/python" -m pip install "protobuf==5.27.3"
"$HOME/.pandora-bl3/bin/python" -m pip install --no-deps \
  "bl3-cli-saveedit @ git+https://github.com/apocalyptech/bl3-cli-saveedit.git@d459b28a7e88f1a5ae0f16118272d8a5383b8b04"

# First run the synthetic smoke, no game or account needed.
"$HOME/.pandora-bl3/bin/python" scripts/bl3-smoke.py

pandora native-inspect /path/to/own-character.sav --format bl3-character \
  --bl3-python "$HOME/.pandora-bl3/bin/python"
pandora native-inspect /path/to/own-profile.sav --format bl3-profile \
  --bl3-python "$HOME/.pandora-bl3/bin/python"
pandora native-roundtrip /path/to/own-character.sav --format bl3-character \
  --bl3-python "$HOME/.pandora-bl3/bin/python"
pandora ui --bl3-python "$HOME/.pandora-bl3/bin/python"
```

Windows: use the venv's Scripts/python.exe. The subprocess uses isolation
mode, validates pip's direct_url commit and URL metadata (not an integrity
attestation of the installed package), and preflights the GVAS header,
bounded lengths and document-kind markers OakSaveGame or BP_DefaultOakProfile_C.
The upstream is PC-only; this is not a console crypto implementation.
Do not guess document kinds or edit game markers to bypass a rejection.

The character model contains name, level, class, XP, cash and Eridium,
and an ordered mixed inventory. The profile model displays profile keys,
shared bank and lost loot, not character progress. Raw serials remain in
the original native document. Parts and generic refs are best-effort
from the pinned upstream, not complete validated item builds; unsupported
records stay opaque when the library can retain them. No guessed
anointment or rarity mapping. Roundtrip uses a private temporary copy and
candidate, checks exact hash equality, and deletes the temporary directory.
A difference is a failure, even if it might be semantically equivalent.
Do not treat byte identity as an in-game restoration check.

CI runs the independent fixture smoke on macOS, Linux and Windows when
the worker or smoke changes. Fixtures are built from empty synthetic
Protobuf messages via upstream writer; this tests only the wrapper and
basic no-op serialization, not actual gear or console data. Historical [CI run 52625491904](https://github.com/ErnieV/pandora-savelab/actions/runs/52625491904) passed on all three platforms. This verifies actual upstream on synthetic empty documents only. Local installation was unavailable; do not disable TLS verification.

## Borderlands 2 — separate Gibbed bridge

See [Gibbed headless bridge](../engines/gibbed-headless/README.md) for the
explicit native dependency requirements. The bridge and Python
routing/projection are implemented, but porting the old dependencies,
compatible native library build and runtime testing remain outstanding. The separate TPS route is now wired; it requires reviewed TPS-specific libraries.

After you have a reviewed compatible local library build:

```bash
pandora ui \
  --gibbed-engine engines/gibbed-headless/bin/Release/net10.0/Gibbed.Headless.dll \
  --gibbed-libraries /path/to/local/libraries
```

## UI and safety

Select an imported file and choose its known Native format in the UI;
then click Inspect selected. Auto mode still only selects raw WSG (BL1).
BL2 raw PC and legacy X360 use the same strict Gibbed API with explicitly
selected platform. These are not Xbox Series selectors. No fallback or
automatic cross-platform conversion. GVAS without explicit BL3 kind stays
unparsed. External capabilities expose inspect and roundtrip only.
The old BL1 draft endpoint remains limited to the BL1 parser.

Subprocesses have timeouts, bounded input and a limited environment;
they are not an OS security sandbox. Only process own or trusted
permissioned files with reviewed libraries and dependencies. Originals
are never sent to any external service; parent verifies source hash.
Don't commit or share the private workspace. Read-only cloud export
remains independent. No account data/credentials required for smoke tests.

## The Pre-Sequel — separate Gibbed namespace

```sh
pandora ui --gibbed-engine engines/gibbed-headless/bin/Release/net10.0/Gibbed.Headless.dll --tps-libraries /path/to/reviewed-tps-libraries
pandora native-inspect /path/to/own-tps.sav --format tps-pc --gibbed-engine engines/gibbed-headless/bin/Release/net10.0/Gibbed.Headless.dll --tps-libraries /path/to/reviewed-tps-libraries
```

TPS raw PC and legacy X360 are explicit selectors; no Series S inference.
See [PS-09 status](ps09-status.md) for precise dependency pins and limitations.
