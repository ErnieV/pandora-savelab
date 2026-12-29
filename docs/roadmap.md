# Roadmap and acceptance criteria

### Phase 0 — Research and repository bootstrap

- [ ] Record exact upstream commit hashes and licenses.
- [ ] Review authentication, token handling, dependencies and applicable service terms.
- [ ] Establish Python 3.12+ environment, linting and offline unit tests.
- [ ] Determine the exact Xbox One/Series Borderlands GOTY title from user-authorized metadata.
- [ ] Create a disposable test character and use a separate test account if practical.

**Exit criterion:** documented scope, pinned dependencies and an approved read-only experiment.

### Phase 1 — Read-only feasibility (highest priority)

- [ ] Verify login via the official Microsoft sign-in flow on the user's own device.
- [ ] Discover the target title and its storage metadata.
- [ ] Distinguish missing storage, missing metadata, access denial and transient errors.
- [ ] Download all authorized containers and payloads without changing cloud state.
- [ ] Record file sizes and SHA-256 digests; preserve raw bytes and metadata.
- [ ] Verify backups offline and repeat the download after a controlled in-game save.

**Exit criterion:** a reproducible, hash-verified export of the actual Xbox Borderlands save. If access is denied, stop and document the limitation.

### Phase 2 — Offline format analysis

- [ ] Identify file signatures, wrappers, compression, checksums and byte order.
- [ ] Compare two saves differing by a single known in-game action.
- [x] Implement and synthetically test a verified WillowTree file handoff.
- [ ] Test actual WillowTree compatibility on copies only, prioritizing the Enhanced fork.
- [x] Compile a separate GPL headless backend and pass independent synthetic no-op roundtrip tests on Linux.
- [ ] Verify macOS CI and actual GOTY console WSG roundtrip; then test one controlled offline inventory edit.
- [ ] Identify character level, inventory, bank, equipped items and progression fields.
- [ ] Preserve unknown data and prove an unchanged parse/serialize round-trip.
- [ ] Document version and platform differences.

**Exit criterion:** read a real character and its inventory from a verified backup. No changes to the Xbox are required.

### Phase 3 — Local editor

- [ ] Display the contents of a save in a CLI.
- [ ] Define a typed inventory/item model.
- [ ] Support additive edits to a working copy while preserving existing progress.
- [ ] Validate compatible item components and levels.
- [ ] Produce a human-readable diff and a new local file; never overwrite the original.
- [ ] Use synthetic or permissioned fixtures for automated regression tests.

**Exit criterion:** a modified local save passes parser checks and does not change unrelated fields.

### Phase 4 — Restoration feasibility (optional, strictly gated)

Only proceed if supported and permitted write access is confirmed. Never force a lock, ignore an authorization error or overwrite an unexpected remote version.

- [ ] Review platform terms, account risk and upstream restoration implementation.
- [ ] Test the restoration workflow using a disposable character on a separate test account.
- [ ] Require a fresh verified backup and explicit confirmation before each write.
- [ ] Abort if remote data changes; do not silently resolve sync conflicts.
- [ ] Verify the result by reading it back and checking in game.
- [ ] Validate restoration of the untouched backup before considering real saves.

**Exit criterion:** independently verified, repeatable restoration with no unrelated data loss. If it cannot be established, the project remains a read-only backup and offline analysis tool.

### Phase 5 — Simple weapon addition

- [x] Local save manager and inventory inspector with synthetic preview and draft-only edit plans.
- [x] Shared presentation model and game-specific field descriptors with BL1 adapter and synthetic BL2/TPS/BL3 samples.
- [x] Pin BL3 and BL2 upstream references, implement opt-in BL3 worker and BL2 bridge/routing, add synthetic tests.
- [ ] Verify native BL3 smoke, complete compatible Gibbed dependencies and test native bridge; assess separate pinned Gibbed.BorderlandsOz TPS parser. See [native setup](native-engines.md).

- [x] Local character and inventory browser with simple rarity-accented weapon cards.
- [x] Game-filtered reference catalog, desired level, sample additions and real-save symbolic intent.
- [ ] Resolve complete native item IDs and add validated weapons to a disposable local copy.
- [ ] Validate compatible game-item combinations and level requirements.
- [ ] Export proposed changes and review them before applying them locally.
- [ ] Keep cloud functionality disabled by default.

Detailed dependency-ordered backlog, capability gates and release milestones: [implementation plan](implementation-plan.md).

Shared feature gaps and prioritized acceptance criteria: [cross-game editor audit](editor-feature-audit.md). After the real save feasibility gate, prioritize same-game code exchange and personal armory, validated gear insertion, inventory copy/move/delete and level sync on reviewed working copies; keep UI simple.

No online competitive advantage, achievement manipulation, marketplace integration or public distribution of modified account data is a project goal.


### Shared editor work packages

PS-02 read-only shared identity/capability contract and PS-03 private Armory
are implemented. PS-01 still requires a genuine authorized Series S save
and native verification. See the [ordered implementation plan](implementation-plan.md)
and [Armory status](ps03-status.md); later mutation and restore gates remain closed.

PS-04 BL1 text exchange and the PS-05 offline evidence subset now have separate implementation records. Full candidate validation and PS-06 insertion are still gated by an authorized target save and format-specific compatibility evidence. See [PS-05 status](ps05-status.md).

PS-06/07/08 mutation packages remain blocked; PS-09 independent TPS routing and synthetic engine verification have progressed. Actual compatible BL2/TPS libraries and authorized target documents are still required. See [PS-09 status](ps09-status.md).
