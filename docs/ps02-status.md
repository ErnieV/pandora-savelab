# PS-02 — shared identity and capability contract

**Implemented:** contract v1, read-only gateway integration, synthetic contract tests.
**Not claimed:** verified edition/build, actual Xbox compatibility, binary attestation,
native record fingerprints, native gear editing, or a functioning restore route.

The existing normalized UI JSON remains schema v1 and retains its legacy fields.
A successful workspace inspection now includes `view.contract`, with:

- `version: 1`: independent contract version;
- `document`: workspace ID, source SHA-256 and typed engine identity;
- `capabilities`: explicit booleans and supported containers, from the selected adapter;
- `items`: exact native collection and index scoped to that document; fingerprints remain null.

The engine identity separates BL1 WSG, BL2 PC/X360, BL3 character/profile.
Upstream revision identifies the pinned source baseline, **not** a verified
hash of the installed executable. Edition/build remain null; platform confirmation
remains false. TPS and synthetic previews have no native document identity.
The available inspection and no-op commands do not assert that a particular
save roundtrips identically. Legacy BL1 draft means a non-executable JSON intent.

Contract v1 rejects unknown/mixed namespaces, invalid source IDs/hashes,
duplicate collection/index pairs, wrong document kinds and any attempt to
enable unsupported capabilities. A source hash must match a fresh local hash
before using the inspection reference. The contract binds to native references,
never a display name or weapon-card hash; no verified fingerprint is available yet.

WillowTree gateway now verifies response schema, native source hash, original
unchanged, parser identity and roundtrip hash/return-code consistency, failing
closed on malformed or mismatched evidence. External gateway rejects invalid
roundtrip digests. Native engines are still separate processes.

## Acceptance and follow-on

| Criterion | Result |
|---|---|
| Engine/edition/document identity | Implemented; unverified edition/build explicit null |
| Unsupported capabilities default false | Implemented; mutation/restore flags cannot be enabled in v1 |
| Mock tests | Synthetic identity, capability, duplicate, stale and gateway tests |
| Existing inspection/preview/draft compatibility | Existing offline test suite retained |
| Native candidates/validation/transaction result | Deferred to PS-04/05/06 when actual format evidence exists |

Contract v1 intentionally defines no executable ChangePlan or EditResult.
The existing draft/recipe intents remain separate and non-executable. Future
candidate and plan contracts must be versioned and backed by reviewed native
evidence rather than introducing a generic serialization API today.

PS-01 remains blocked at the real authorized Series S export and independent
macOS native checks. PS-03 is independently actionable without save access.
