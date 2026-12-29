# Upstream research and code reuse

See NOTICE.md in the repository root for immutable commit references and license notices.

## Downloader (Arda Günaydın)

Inspected modules at or corresponding to the pinned revision:

- auth/session.py: session path falls back to the user's home directory outside Windows.
- auth/oauth.py, auth/xbox.py, auth/signing.py: existing authentication stack. Do not port these blindly or publish tokens; keep the dependency isolated.
- discovery/titlehub.py: title name, title ID, devices and storage metadata; both SCID and PFN are required by the inspected discovery model.
- storage/connected.py: list_blobs, get_blob_atoms, download_atom; response models distinguish access denial, missing storage and rate limits.
- export/archive.py: raw atom files plus a version-1 JSON manifest with blob_count, atom_count, unique_atom_bytes, blobs[].atoms[].raw_relative_path, size_bytes and sha256.
- cli.py and __main__.py: the verified command arguments used by our wrapper, including --title-id and --no-reconstruct.

The upstream README describes primarily PC / Game Pass use. Console-only Borderlands support is not demonstrated. Package installation and platform-specific authentication are unverified on macOS; code inspection is not a security audit. Direct dependency reuse minimizes maintenance.

## LoozyEditor

- common.py: two pure helper functions reused under MIT, with original notice.
- backup.py: raw backups and verification, used as design reference.
- storage.py / uploads.py: conflict-aware restoration machinery, not copied into the initial project.
- transport.py: request abstraction and errors.
- controller.py / native_bridge.py: Windows Xbox app broker, including PowerShell and native process integration. Not portable by simple extraction.
- discovery.py: title metadata and eligibility checks.

The repository has an early beta implementation for other games. It does not list Borderlands as supported. The fact that both upstreams implement Connected Storage operations does not prove credentials or access are interchangeable.

## WillowTree

See [WillowTree integration](willowtree-integration.md) for reviewed source revisions, component mapping and the implemented file-based adapter. The two inspected forks carry GPL-3.0-or-later source headers, so their code is not incorporated in the MIT package. The Enhanced raw parser has since been isolated as a separately licensed GPL .NET 10 executable; see engines/willowtree-headless/README.md.


Original Windows C# software and community forks are references for classic PC / Xbox 360 save representations and enhanced-edition analysis. Do not assume the Xbox One edition uses the same container, compression or checksum. Check a current source snapshot and its licenses before incorporating any code or game database. In particular, do not redistribute copyrighted game artwork or extracted proprietary data.

## Source verification policy

Pin revisions before implementation, retain license texts and note any modifications. Dependency updates require review and an offline test pass. No automatic live account tests or third-party binary downloads in CI. For an authorized live experiment, use local interactive consent and record the precise revision and platform as private metadata.
