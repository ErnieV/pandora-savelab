# PS-03 — My Armory

Implemented independently of the save parser and the cloud workflow.
On first use, the local workspace creates `armory.sqlite3`, with schema version
1, a transactional entries table and related tags. The database is separate
from the rebuildable private catalog. It is created with mode 0600 on POSIX;
keep the workspace private (0700), especially for backups. Windows relies on
the user's workspace ACLs. The database is not encrypted.

## User workflow

- Open **My Armory** in the sidebar. Choose a game and store a titled opaque
  item code. The exact supplied text is preserved by the storage API; it
  is **unverified**, not decoded or executable.
- From the Weapon recipes panel, use **Save reference to My Armory**. This
  stores the catalog recipe ID scoped to the game, not a native item.
- Search title, notes, tags or provenance; use the game and favorite filters.
  Edit title, notes, tags, category, rarity and favorite; delete by exact entry
  ID with explicit confirmation. Category and rarity are user descriptions.
- Export collection as private JSON using the browser's download destination.
  The output contains raw user codes and notes; do not share or commit it.
- Import the versioned JSON, review the titles/games/states and confirm. The
  server revalidates the entire bundle in one transaction on confirmation.
  Entries keep separate new local IDs: without verified native fingerprints
  we cannot reliably identify duplicates, so none are silently merged.
  Import does not accept decoded/verified statuses from any source.

## API

All routes use the existing loopback host, session token and origin checks.
No arbitrary paths, cloud operations, or native-save actions are accepted.

| Route | Request |
|---|---|
| GET /api/armory | List private entries |
| POST /api/armory/search | Optional game/query/category/rarity/tag/favorite/provenance filters |
| POST /api/armory/entries | Reference or opaque-unverified entry |
| POST /api/armory/update | ID and changes to display metadata |
| POST /api/armory/delete | ID and confirm=true |
| GET /api/armory/export | Schema v1 private JSON, excluding internal IDs/timestamps |
| POST /api/armory/import | bundle + confirm=false (preview) or true (atomic import) |

Limits: 150 entries, 4 MiB JSON import, 4096 UTF-8 bytes per opaque code,
bounded metadata, 16 unique tags per entry. Unknown schema, unknown fields,
mixed-game reference IDs, invalid text, unsupported states and malformed
entries are rejected. Exported collections are intended for the same catalog
version; missing references fail closed. No code transforms or source fetches.
The UI shows the title/game/state in the import preview, not raw code contents.

## Verification

Synthetic tests cover persistence across instances, search/tag/favorite changes,
delete, game isolation, exact code preservation, corrupt/unsupported imports,
atomic rollback, duplicate policy, private permissions on POSIX, schema rejection,
loopback token checks and immutable save/catalog fixtures. JavaScript syntax is
checked separately; no live graphical browser or actual game save was used.

Future: decoded/verified entries, native copy-to-armory, loadouts and insertion
require reviewed format-specific evidence and later PS-04/05/06 gates. PS-01 is
still blocked on an owner-authorized real Series S export and native verification.
