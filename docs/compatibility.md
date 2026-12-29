# Compatibility matrix

| Game / platform | Existing external tooling | Pandora status |
|---|---|---|
| Borderlands 1 classic PC | WillowTree | Unverified locally |
| Borderlands 1 Xbox 360 | WillowTree + console import path | Reference only |
| Borderlands GOTY Enhanced PC | Community WillowTree forks | Reference only |
| Borderlands GOTY Xbox One / Series X/S | Official older-console import; unofficial generic cloud tools | Primary target; live discovery/export untested |
| Borderlands 2 PC / legacy X360 | Gibbed | Explicit bridge candidate; native libraries unverified |
| The Pre-Sequel PC / legacy X360 | Gibbed BorderlandsOz | Separate bridge candidate; native libraries unverified |
| Borderlands 3 PC character/profile | BL3 CLI | Pinned upstream synthetic CI passed; real saves unverified |
| BL2/TPS/BL3 Xbox One / Series | Distinct native formats and cloud storage | Console access/restore unverified |

The Legendary Collection ships Borderlands GOTY, Borderlands 2 and The Pre-Sequel. The primary Xbox target remains GOTY; other engines have independent offline milestones. Retail store product IDs should not be confused with discovered Xbox title IDs. Test macOS first; synthetic CI is not evidence of live console access.

Evidence levels: reported upstream; inspected source; local synthetic test; live authorized read-only; validated round trip; validated restoration. Do not claim a higher evidence level than recorded.
