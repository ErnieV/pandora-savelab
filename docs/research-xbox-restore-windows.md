# Research: Xbox Series S Cloud Save Restore Feasibility on Windows (G4 Pre-Decision)

**Date:** 2026-12-30  
**Scope:** Technical, authentication, protocol, and account-safety feasibility of restoring (writing) a modified *Borderlands: Game of the Year Edition* (BL1 GOTY) save back to Xbox Series S from Windows, before committing to G4 or editor mutation work.  
**Evidence level:** Inspected upstream source code + official Microsoft/Xbox/Gearbox primary documentation. **No live Xbox authentication, discovery, download, or cloud write was performed**; BL1 GOTY live cloud compatibility remains unverified until G1.

---

## Executive Summary (Input for G4 Go/No-Go)

1. **Unofficial Windows write path exists in prior art, including for Xbox One/Series console-only titles — but relies on an unsupported Windows Xbox App package-context broker.**  
   `LoozyEditor` (`v0.2.0beta`) authenticates on Windows by using `Invoke-CommandInDesktopPackage` to launch PowerShell inside the official Windows Xbox App (`Microsoft.GamingApp_8wekyb3d8bbwe`), calling internal WinRT identity APIs with `IgnoreTitleIdentity = $true`, and writing to `https://titlestorage.xboxlive.com/connectedstorage/...` using exclusive locks (`PUT /lock`), Azure Blob block uploads, `If-Match` ETag updates, and byte-level read-back verification. Its supported roster includes console-only Xbox One titles (e.g., *Dark Souls III*, *Sekiro*, *Dying Light 1*, *Far Cry 3 Classic Edition*), showing that Connected Storage endpoints are not strictly limited to Play Anywhere / PC Game Pass titles. **However, BL1 GOTY is not supported or tested by `LoozyEditor`, and whether BL1 GOTY exposes a writable `,savedGame` Connected Storage layout is unverified until G1.**
2. **Standalone OAuth (`xbox-cloud-save-downloader`) proves read-only `GET` patterns only.**  
   `xbox-cloud-save-downloader` uses interactive OAuth 2.0 Device Code + an ECDSA P-256 Proof-of-Possession `Win32` `DeviceToken`, and is strictly `GET`-only. It provides no evidence that standalone OAuth tokens can acquire locks or write to console-only titles.
3. **Writing to a main Xbox account carries non-trivial technical and policy risk even with a disposable character.**  
   - **Policy/enforcement risk:** The Microsoft Services Agreement and Community Standards for Xbox explicitly prohibit tampering with console title data, unauthorized console mods, and circumventing service controls, with penalties up to permanent account closure or device ban. Using `Invoke-CommandInDesktopPackage` + `IgnoreTitleIdentity = $true` + direct `PUT /lock` / `PUT /savedgames/...` writes leaves clear server-side telemetry (including client-supplied `friendlyName` and Windows Xbox App credentials modifying a console-only SCID).
   - **Save/sync risk:** Connected Storage locks and conflict prompts operate at the title/container level, not necessarily per-character. Quick Resume, partial multi-container failures, stale local console caches, or a malformed save payload can trigger a Local-vs-Cloud overwrite or corrupt shared profile/character data.
4. **The only official Microsoft/Gearbox-supported route is one-way Xbox 360 → Xbox One/Series import — which cannot round-trip an existing Series S GOTY character and requires an Xbox 360 to inject PC-edited saves.**

---

## 1. How `LoozyEditor` Authenticates and Uploads on Windows

Primary source: [`Kl3tuS-X/loozy-editor`](https://github.com/Kl3tuS-X/loozy-editor/tree/2128c6c4ac6b867f2875d8b5ecb8252e8c7e142a) at commit `2128c6c4ac6b867f2875d8b5ecb8252e8c7e142a` (`v0.2.0beta`).

### 1.1 Windows Xbox App Native Broker Authentication

Instead of running an interactive OAuth Device Code flow, `LoozyEditor` piggybacks on the locally signed-in Windows Xbox App (`Microsoft.GamingApp`):

1. **Package-identity launch:** [`engine/xbox_cloud/native_bridge.py`](https://github.com/Kl3tuS-X/loozy-editor/blob/2128c6c4ac6b867f2875d8b5ecb8252e8c7e142a/engine/xbox_cloud/native_bridge.py) invokes [`engine/xbox_cloud/windows/launch_xbox_app_broker.ps1`](https://github.com/Kl3tuS-X/loozy-editor/blob/2128c6c4ac6b867f2875d8b5ecb8252e8c7e142a/engine/xbox_cloud/windows/launch_xbox_app_broker.ps1), which runs:
   ```powershell
   Invoke-CommandInDesktopPackage -PackageFamilyName 'Microsoft.GamingApp_8wekyb3d8bbwe' `
       -AppId 'Microsoft.Xbox.App' -Command $powershell -Args $brokerArguments -PreventBreakaway
   ```
   Per [Microsoft Learn — `Invoke-CommandInDesktopPackage`](https://learn.microsoft.com/en-us/powershell/module/appx/invoke-commandindesktoppackage), this Appx troubleshooting cmdlet creates a non-AppContainer process carrying the target MSIX/AppX package's identity and virtualized resources.
2. **Internal WinRT identity stack:** Inside that package context, [`engine/xbox_cloud/windows/native_storage_broker.ps1`](https://github.com/Kl3tuS-X/loozy-editor/blob/2128c6c4ac6b867f2875d8b5ecb8252e8c7e142a/engine/xbox_cloud/windows/native_storage_broker.ps1) (lines 284–306) reflects private WinRT types from `Microsoft.GamePlatform.Services`:
   - `XboxAuthInitializationArgs`, `XboxAuthManager`, `User`, `TokenRequest`, `TokenRequestResult`.
   - Initializes `XboxAuthInitializationArgs('000000004424da1f', [uint32]704208617)` (the Windows Xbox App client/title identity) and calls `$manager.TryAddDefaultUserSilentlyAsync()` to acquire the active Xbox App user (`$user.XuidStr`).
   - Verifies identity against `GET https://profile.xboxlive.com/users/me/profile/settings`.
3. **Per-request token & signature generation:** For every proxied Xbox Live HTTP request received over an owner-SID-restricted named pipe (`XboxSaveTransfer-<32-hex>`), `native_storage_broker.ps1` (lines 116–161) constructs `TokenRequest($method, $url)` with **`$request.IgnoreTitleIdentity = $true`**, attaches the request body buffer, and awaits `$user.GetTokenAndSignatureAsync($request)`. The returned `Authorization` and `Signature` headers are attached to the outbound `HttpClient` call inside the broker process.
4. **Host/method allowlisting:** `native_storage_broker.ps1` (lines 395–405) restricts brokered requests to `titlehub.xboxlive.com`, `achievements.xboxlive.com`, `userstats.xboxlive.com`, and `https://titlestorage.xboxlive.com/connectedstorage/users/xuid({xuid})/scids/{scid}...`, and restricts `DELETE` exclusively to `/lock?...`. Binary block uploads to Azure Storage SAS URLs (`*.blob.core.windows.net`) bypass the broker and run directly from Python ([`engine/xbox_cloud/transport.py`](https://github.com/Kl3tuS-X/loozy-editor/blob/2128c6c4ac6b867f2875d8b5ecb8252e8c7e142a/engine/xbox_cloud/transport.py), `check_url`, `_direct`).

### 1.2 Upload & Verification Pipeline

Implemented in [`engine/xbox_cloud/storage.py`](https://github.com/Kl3tuS-X/loozy-editor/blob/2128c6c4ac6b867f2875d8b5ecb8252e8c7e142a/engine/xbox_cloud/storage.py) and [`engine/xbox_cloud/uploads.py`](https://github.com/Kl3tuS-X/loozy-editor/blob/2128c6c4ac6b867f2875d8b5ecb8252e8c7e142a/engine/xbox_cloud/uploads.py) (contract version `x-xbl-contract-version: 107`, header `x-xbl-pfn: <PFN>`):

| Step | Endpoint / Mechanism | Safety Guard Observed in Source |
|---|---|---|
| 1. Target check | `GET titlehub.xboxlive.com/.../decoration/scid,image,detail,titleHistory,achievement,stats` (`discovery.py`) | Requires decimal `title_id`, matching `SCID` suffix (`{title_id:08x}`), and valid `PFN` (`common.py` `require_target`). |
| 2. Plan staging | Local `plan.json` + copied payload bytes (`uploads.py` `prepare`, `validate_plan`) | Refuses containers not ending in `,savedGame`; refuses adding unbacked atom names; checks local file SHA-256 hasn't drifted since preview. |
| 3. Lock acquire | `PUT .../scids/{scid}/lock?friendlyName=LoozyEditor` with `x-xbl-lock-ver: 1` and 16-byte base64 `x-xbl-lock-ext` (`storage.py` `acquire_lock`) | Persists `lock_ext` in `locks.json` (7-day TTL) to clean up crashed sessions (`release_leftover`). On `HTTP 409` / service code `2019`, waits `(30, 30, 60, 60)` s (`take_lock`); never forcibly steals locks. |
| 4. Pre-upload snapshot & drift check | Fresh `backup()` under lock + `GET /<container>` (`uploads.py` lines 279–318) | Aborts if server returns no `ETag`, if atom set changed, or (in `edited` mode) if remote `ETag` or canonical manifest differs from original download; re-checks manifest immediately before write. |
| 5. Atom upload (immutable new UUID) | `POST .../atoms/{new_uuid}` → SAS `blobUri` → direct `PUT` blocks (`comp=block`, `x-ms-blob-type: BlockBlob`) → `POST .../atoms/{new_uuid}?commit=true` (`storage.py` `upload_atom`) | Validates `blobUri` host matches `https://<account>.blob.core.windows.net`. Never mutates existing cloud atom blobs in place. |
| 6. Container manifest commit | `PUT .../savedgames/{name}?clientFileTime=<utc>&displayName=<disp>` with `{"atoms":[{"name":...,"atom":"<uuid>"}]}` and **`If-Match: <etag>`** (`storage.py` `update`) | Optimistic concurrency check; `HTTP 409`/`412` aborts as `xbox_cloud_changed` (`errors.py`). |
| 7. Read-back verification | Re-fetch manifest (`storage.manifest`) + download modified atoms (`storage.download`) (`uploads.py` lines 360–406) | Checks `reference_fingerprint` matches intended manifest and every downloaded atom matches exact size and SHA-256; writes an `after` snapshot. |
| 8. Lock release | `DELETE .../lock?newSavesUploaded=true\|false` (`storage.py` `release_lock`, `uploads.py` `finally`) | Runs in `finally`; retries transient `429`/`5xx` once; marks `lock_release_failed` in `journal.json` on failure. |

### 1.3 Console-Only Titles vs. Play Anywhere / PC Game Pass

- **Evidence for console-only titles in `LoozyEditor`:**  
  [`README.md`](https://github.com/Kl3tuS-X/loozy-editor/blob/2128c6c4ac6b867f2875d8b5ecb8252e8c7e142a/README.md), [`RELEASE_NOTES.md`](https://github.com/Kl3tuS-X/loozy-editor/blob/2128c6c4ac6b867f2875d8b5ecb8252e8c7e142a/RELEASE_NOTES.md), and [`engine/xbox_cloud/common.py`](https://github.com/Kl3tuS-X/loozy-editor/blob/2128c6c4ac6b867f2875d8b5ecb8252e8c7e142a/engine/xbox_cloud/common.py) target Xbox One / Series console-only titles that are **not** Xbox Play Anywhere and have no Microsoft Store PC edition — specifically *Dark Souls III* (`1041486048`), *Sekiro: Shadows Die Twice* (`790047319`), *Dying Light 1* (`830649354`), and *Far Cry 3 Classic Edition* (`244291844`, updated against real Xbox Cloud saves in `v0.2.0beta`). [`engine/xbox_cloud/discovery.py`](https://github.com/Kl3tuS-X/loozy-editor/blob/2128c6c4ac6b867f2875d8b5ecb8252e8c7e142a/engine/xbox_cloud/discovery.py) does not exclude console-only `devices` entries; it only requires Title Hub to return a valid `SCID` and `PFN`.
- **Why it is still unverified for BL1 GOTY:**  
  Borderlands 1 GOTY is **not** in `LoozyEditor`'s supported list and has not been tested live. Until G1 runs on the owner's account, three concrete facts remain unknown:
  1. Whether BL1 GOTY's Title Hub entry exposes both `SCID` and `PFN` (some older or legacy Xbox One titles omit `PFN` or use non-standard storage).
  2. Whether BL1 GOTY stores character saves in standard `,savedGame` Connected Storage containers readable/writable via `titlestorage.xboxlive.com` (rather than returning `HTTP 403 code 2011` or using a non-`,savedGame` scheme).
  3. Whether Microsoft's server-side authorization allows Windows Xbox App tokens (`IgnoreTitleIdentity = $true`) to acquire locks and commit writes on BL1 GOTY's specific SCID.
- **Portability & maintenance caveat:**  
  `LoozyEditor`'s broker depends on Windows 10/11, an installed/signed-in `Microsoft.GamingApp` package, `Invoke-CommandInDesktopPackage`, and undocumented internal `Microsoft.GamePlatform.Services` WinRT classes. Any Xbox App update or Windows package-isolation change can break it without notice, and it is incompatible with Pandora SaveLab's repo rule against authorization workarounds (`AGENTS.md`).

---

## 2. `xbox-cloud-save-downloader` & Microsoft Official Connected Storage / GDK Documentation

### 2.1 `xbox-cloud-save-downloader` (Strictly Read-Only Reference)

Primary source: [`ardax12/xbox-cloud-save-downloader`](https://github.com/ardax12/xbox-cloud-save-downloader/tree/22a115878fec89010f3fd988666d2f5b2bcd273b) at commit `22a115878fec89010f3fd988666d2f5b2bcd273b`.

- **Strictly `GET`-only:** [`src/xbox_save_harvest/storage/connected.py`](https://github.com/ardax12/xbox-cloud-save-downloader/blob/22a115878fec89010f3fd988666d2f5b2bcd273b/src/xbox_save_harvest/storage/connected.py) implements only `list_blobs`, `get_blob_atoms`, and `download_atom`. [`README.md`](https://github.com/ardax12/xbox-cloud-save-downloader/blob/22a115878fec89010f3fd988666d2f5b2bcd273b/README.md) explicitly excludes `PUT`/`POST`/`PATCH`/`DELETE`, `AssignLock`, `ReleaseLock`, and `DeleteAtomAsync`.
- **Auth stack:** Interactive Microsoft OAuth 2.0 Device Code flow ([`auth/oauth.py`](https://github.com/ardax12/xbox-cloud-save-downloader/blob/22a115878fec89010f3fd988666d2f5b2bcd273b/src/xbox_save_harvest/auth/oauth.py), default client ID `0000000048183522`, scope `service::user.auth.xboxlive.com::MBI_SSL`) + locally generated ECDSA P-256 Proof-of-Possession `DeviceToken` (`DeviceType: "Win32"`) → `UserToken` → `XSTS` (`http://xboxlive.com`) with signed requests ([`auth/xbox.py`](https://github.com/ardax12/xbox-cloud-save-downloader/blob/22a115878fec89010f3fd988666d2f5b2bcd273b/src/xbox_save_harvest/auth/xbox.py)). Its README notes standard user-only XSTS tokens are rejected with `HTTP 403`. **It does not test or establish whether this standalone OAuth + `Win32` `DeviceToken` stack is authorized to acquire locks or write to `titlestorage.xboxlive.com`.**
- **ETags, errors, and platform discovery:** `BlobMetadata` parses `etag` and `clientFileTime` from `GET` responses, distinguishes `HTTP 404 / code 2005` (no synchronized saves) from `HTTP 403` (e.g. `code 2011` access denied), `HTTP 401`, and `HTTP 429` (fail-fast, no aggressive retry). [`discovery/titlehub.py`](https://github.com/ardax12/xbox-cloud-save-downloader/blob/22a115878fec89010f3fd988666d2f5b2bcd273b/src/xbox_save_harvest/discovery/titlehub.py) requires both `serviceConfigId` and `pfn` (`has_cloud_ids`) and preserves all devices without console exclusion. Verification is download-side only (`sum(atom_sizes) == blob.size` and SHA-256 recording).

### 2.2 Microsoft Official GDK / Connected Storage / Xbox Support Documentation

Primary sources: [Microsoft Learn — Live Connected Storage Tool](https://learn.microsoft.com/en-us/gaming/gdk/docs/tools/tools-services/live-connected-storage-tool), Microsoft GDK Game Saves (`XGameSave` / `XGameSaveFiles`) documentation (migrated to [docs.xbox.com](https://docs.xbox.com)), and Xbox Support cloud game saves / Quick Resume guidance (`support.xbox.com`).

- **Container model, atomicity, and quotas:**
  - Xbox Game Saves (formerly Connected Storage) stores data in **containers** (logical folders) holding **blobs** (files). Updates are atomic at the container level.
  - Default per-user quota is **256 MB per title** (extensions require Developer Partner Manager approval). Individual `XGameSave` update transactions are capped at **16 MB** (`XGameSaveFiles` supports individual files up to **64 MB**).
- **Exclusive device locking:**
  - Connected Storage enforces a cloud-backed exclusive **Lock** per user + SCID so only one active device can mutate save state at a time.
  - Titles acquire the lock and sync during `XGameSaveInitializeProvider` / `XGameSaveInitializeProviderAsync` and release it via `XGameSaveCloseProvider`.
  - If another device holds an active lock or hasn't finished uploading, Xbox surfaces a system prompt (*"Your previous device is still uploading your game save"*).
- **ETags, concurrency, and conflict handling:**
  - Cloud sync tracks versions/timestamps (using HTTP `ETag` optimistic concurrency on the storage REST layer; out-of-sync containers also map to GDK `E_GS_CONTAINER_NOT_IN_SYNC` / `0x8083000A`).
  - When local data diverges from cloud data, the platform displays a system conflict dialog (*"Which one do you want to use?"* — Local vs. Cloud). Canceling returns `E_GS_USER_CANCELED` (`0x80830004`).
- **Quick Resume / Process Lifetime Management (PLM):**
  - Microsoft's `XGameSaveInitializeProvider` documentation explicitly specifies that **save providers cannot be reused across a suspend/resume cycle**; titles must close providers on suspend and re-initialize after resuming.
  - Xbox Support notes that a game suspended in Quick Resume is frozen in local SSD memory and **cannot upload save data to the cloud while suspended**. Returning to a Quick Resume snapshot after cloud data changed elsewhere triggers a newer-save sync conflict / restart prompt.
- **Read-back verification:**
  - Official GDK APIs handle local-to-cloud sync transparently via the console/Windows Gaming Services runtime; there is no official consumer read-back verification API because third-party direct REST writes are not a supported consumer interface.
- **Title/platform write restrictions:**
  - Official developer tools (`gamesaveutil`, `xbstorage`, Connected Storage Tool) require Partner Center title registration (`SCID`, `MSAAppID` in `MicrosoftGame.config`) and developer sandbox access — not consumer retail access.
  - Official PC ↔ Xbox console save sharing exists only for **Xbox Play Anywhere** / cross-save titles configured by the publisher to share an SCID across Windows and console.

---

## 3. Concrete Risks of Testing Restore on a Main Xbox Account

Even when targeting a "disposable" character on the owner's own account, three distinct risk classes apply:

### 3.1 Save Corruption & Cross-Character Blast Radius
- **Shared-container blast radius:** Until G1 reveals BL1 GOTY's real container layout, we cannot assume each character sits in an isolated container. If profile data, settings, Golden Keys, or multiple characters share a container (or reference a shared index container), a bad write can affect **non-disposable characters** on the same account.
- **Non-atomic failure windows:** As `LoozyEditor`'s [`uploads.py`](https://github.com/Kl3tuS-X/loozy-editor/blob/2128c6c4ac6b867f2875d8b5ecb8252e8c7e142a/engine/xbox_cloud/uploads.py) (lines 435–448) explicitly models, a network drop or process crash during/after `PUT /savedgames/...` leaves `outcome = 'partial-or-uncertain'`, and a failed `DELETE /lock` leaves the SCID locked until `release_leftover()` succeeds or the service expires the lock.
- **In-game rejection / auto-overwrite:** If a locally modified save has an incorrect Xbox One wrapper, checksum, or unsupported field edit (unproven before G2/G3), BL1 GOTY may refuse to load the save or silently overwrite/reset a corrupted slot and sync that damaged state back to the cloud.

### 3.2 Cloud Sync Overwrite & Quick Resume Traps
- **Quick Resume lock & stale-state trap:** If BL1 GOTY is running or suspended in Quick Resume on the Xbox Series S during an external cloud upload, the console may either hold the lock (`HTTP 409` / code `2019`) or hold an older frozen memory state that collides with the cloud write on resume. Both Xbox Support and `LoozyEditor`'s `README.md` require completely quitting the game **and removing it from Quick Resume** before any cloud transfer.
- **Local-vs-Cloud prompt mistake:** Because the Xbox Series S retains a local SSD copy of the pre-upload save, launching BL1 GOTY after a PC cloud upload can trigger the system *"Which one do you want to use?"* dialog. Selecting the console copy immediately overwrites the cloud upload; selecting the cloud copy overwrites the console's last known-good local copy (so without a verified offline backup and rollback path, a broken cloud save is unrecoverable on the console).

### 3.3 Xbox Live Terms of Service & Account Enforcement Risk
- **Microsoft Services Agreement:** Prohibits bypassing or circumventing technological protection measures, reverse engineering services/software, and unauthorized access/interaction with Microsoft services ([Microsoft Services Agreement](https://www.microsoft.com/en-us/servicesagreement)).
- **Community Standards for Xbox:** Explicitly states that on consoles, mods are only allowed when provided by the developer in-game (e.g., official DLC or in-game marketplace), and that **"tampering with the data and contents of a title to add unauthorized mods to your gaming experience isn't allowed"** ([Community Standards for Xbox](https://www.xbox.com/en-US/legal/community-standards)). Manipulating achievements/gamerscore or game data via unauthorized tools is also explicitly prohibited.
- **Enforcement impact on a main account:** Xbox enforcement actions under the strike system include temporary suspensions, gamerscore resets, **permanent account bans** (losing access to online-dependent features, subscriptions, and digital library), and in severe tampering cases **console/device bans**.
- **Telemetry visibility:** Writing via `LoozyEditor`'s broker (`Invoke-CommandInDesktopPackage` into `Microsoft.GamingApp` + `IgnoreTitleIdentity = $true` + `PUT /lock?friendlyName=...` from a Windows host against a console-only SCID) is readily distinguishable server-side from an actual Xbox Series S console sync. Even if enforcement is not guaranteed for a single offline save write, **the downside on a main Xbox account is catastrophic and irreversible**, which is why [`docs/roadmap.md`](roadmap.md) Phase 4 explicitly calls for *"a disposable character on a separate test account."*

---

## 4. Official & Alternative Restoration Routes and Their Limits

| Route | Primary Source | Feasibility for BL1 GOTY on Xbox Series S | Hard Limits |
|---|---|---|---|
| **Gearbox Official Save Import (Xbox 360 → Xbox One/Series)** | [Borderlands Support — Importing Old Saves to GOTY](https://support.borderlands.com/hc/en-us/articles/40048563353875-Borderlands-Importing-Old-Saves-To-Game-of-the-Year-Edition) | **Official, zero-ToS-tampering import path**, *only* if originating from an Xbox 360 save. | • **One-way only** (Xbox 360 → Xbox One/Series; cannot export an existing Series S GOTY character back to edit).<br>• **Same console family only** (no PC → Xbox import).<br>• **One character at a time**; Japan region excluded.<br>• Getting a PC/WillowTree-edited Xbox 360 save onto Xbox 360 Cloud Saves requires an actual **Xbox 360 console** (USB → Xbox 360 → Cloud Saves → Export Character → GOTY Import), which violates the "no Xbox 360 hardware" goal. |
| **Xbox Play Anywhere / Windows `wgs` local sync** | Microsoft GDK Game Saves / Xbox Play Anywhere docs ([docs.xbox.com](https://docs.xbox.com)) | **Not available** unless BL1 GOTY ships a shared-SCID Microsoft Store PC Play Anywhere build. | BL1 GOTY Enhanced on PC is distributed via Steam, not Xbox Play Anywhere (confirmable via `devices` in Title Hub during G1). |
| **USB Save Export/Import on Xbox Series S** | Xbox platform design | **Not possible.** | Xbox One and Xbox Series X\|S do not expose consumer USB save export/import. |
| **GDK Developer Tools (`gamesaveutil` / `xbstorage`)** | [Microsoft Learn — Connected Storage Tool](https://learn.microsoft.com/en-us/gaming/gdk/docs/tools/tools-services/live-connected-storage-tool) | **Not available to consumers.** | Requires Partner Center title ownership, GDK access, and developer sandbox — cannot write retail consumer saves. |

---

## 5. Key Takeaways for the G4 Decision Ticket

- **Do not implement cloud writes or broker injection before G1–G3 and an explicit G4 decision.**
- **G1 must answer the prerequisite storage questions first (read-only):** Does BL1 GOTY expose `SCID` + `PFN` in Title Hub, use `,savedGame` Connected Storage containers, and isolate characters into separate containers vs. a shared container?
- **Account-safety recommendation for G4:** If G4 ever evaluates live restore testing, **do not test cloud writes on a main Xbox account.** Use a **separate secondary Xbox account** (with Home Xbox game sharing on the Series S, if applicable) and a disposable character, after fully quitting BL1 GOTY and removing it from Quick Resume, with an immutable verified pre-upload backup and explicit rollback verification — or keep Pandora SaveLab strictly **read-only + offline analysis/export** if the Xbox Live ToS/enforcement risk or unofficial `Microsoft.GamingApp` broker dependency is unacceptable.
