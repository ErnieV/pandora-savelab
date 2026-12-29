# Pandora local workspace

A compact local web UI for save management and WillowTree inventory inspection. It runs on 127.0.0.1 only with a per-process request token, same-origin checks, no CDN scripts and local static files. This is not a hosted service. Never expose the server on a public interface.

## Start

From the repository root, install the Python package and build the separate engine:

```bash
python -m pip install -e .
dotnet build engines/willowtree-headless/WillowTree.Headless.csproj -c Release
pandora ui
```

The default workspace is ~/.pandora-savelab (outside the repo). To specify private paths:

```bash
pandora ui --workspace "$HOME/pandora-private/ui" --engine engines/willowtree-headless/bin/Release/net10.0/WillowTree.Headless.dll
```

It opens a browser automatically; use --no-browser to only print the local URL. Do not copy or share the per-session local page/token. Stop the process with Ctrl-C.

## Save library and inventory

- Import a local save file (max 16 MiB). A fresh immutable-by-convention original is created inside a virtual library folder; the user's source file is untouched.
- Browse local imports and cloud-export raw atoms. Cloud entries are checked against the upstream manifest before inspection.
- Raw WSG files can be inspected with the separately built GPL .NET engine. Character fields, weapons, item parts and bank records are rendered from JSON. Unknown/wrapped formats remain visible but not parsed.
- Filter records, inspect part references, and run in-memory roundtrip checks. A successful roundtrip does not establish Xbox compatibility.
- Select an item and enter intended raw level/quality values. **Save edit plan** records a local JSON draft, original payload hash, record index and before/proposed values. It does not create edited binary saves, validate in-game item combinations or write cloud state. Draft file lives under the private workspace's drafts directory.
- Preview synthetic data without importing a save; all sample items are invented placeholders and the sample does not create a draft.

## Multi-game preview

Choose Explore sample data, then select Borderlands 1, 2, The Pre-Sequel or 3. The same screens render different fields and containers from the common model. BL3 shows profile-owned bank and lost loot separately. All sample data is synthetic, all file writes from previews are disabled (sample additions are in-memory only), and BL1 raw WSG is wired, and optional BL2/TPS/BL3 format selectors now invoke the experimental external adapters when configured. See [universal editor](universal-editor.md) and [native engine setup](native-engines.md).

## Weapon recipes

Choose Add weapon from the inventory or open Weapon recipes. Search the 24 bundled references by name or component, game and evidence type. Select a reference to see its compact original rarity-colored weapon card and choose a desired level. Unknown stats display —; synthetic values are labeled. In sample mode, add to the temporary example inventory. On a parsed matching character save, Save addition plan creates private, non-executable JSON only. No binary save is written. Warning/mod-only entries cannot be planned. Source links open externally only when selected. See [recipe research](weapon-recipes.md).

## Xbox profile and cloud

Enable the previously reviewed upstream extra and sign in in your local terminal:

```bash
pip install -e '.[cloud]'
pandora cloud-login
```

Refresh the profile in the UI. The UI reads the existing valid local session from the upstream package, then can ask Microsoft's [documented profile API](https://learn.microsoft.com/en-us/gaming/gdk/docs/reference/live/rest/uri/profilev2/uri-usersbatchprofilesettingspost) for your own Gamertag and GameDisplayPicRaw gamerpic (a profile picture, not the 3D Xbox avatar). It uses the official read-only batch profile lookup. The avatar image is requested by your browser only if the response contains an HTTPS Xbox domain URL; if unavailable or denied, a neutral initial is shown. No account IDs or auth tokens are exposed to the UI. This consumer-session access is unverified and is optional; the feature does not attempt any alternate credentials or bypass access denials.

In Xbox cloud choose Find games. The UI uses upstream discovery against the existing authorized account, filtered to Borderlands, then lets you select an eligible title to download to a fresh export folder. It re-discovers the title from the same authorized session before export. No operation writes cloud data. A failed/partial export remains private and is not identified as a completed backup. Do not retry denied or throttled requests.

## Evidence and limits

The UI API, file import, draft preservation, and session token enforcement are covered by offline tests with synthetic data. JavaScript syntax checked. Actual visual browser execution and macOS/Xbox profile and cloud access remain pending in the current environment. No live credentials have been used. Workspaces contain private information; keep them out of source control and use trusted local files. The engine is separately GPL; the Python UI only launches its CLI and remains MIT.

For red text and special abilities, see [weapon text sources and optional private text overlay](weapon-texts.md).

The optional [private catalog builder](local-catalog.md) indexes authorized local data in SQLite; matching native part texts are displayed during inspection.

## My Armory

The sidebar now includes a private collection of recipe references and opaque
codes. See [PS-03 status](ps03-status.md) for usage, bounds, import/export and API.
This collection never modifies an inventory or savegame.
