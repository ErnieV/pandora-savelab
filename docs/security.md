# Security and privacy

Threats: disclosure of tokens or private saves, malicious packages or fixtures, malformed binary input, path traversal, account restrictions, cloud conflicts and accidental overwrites.

- The repository is public. Do not commit credentials, session JSON, device codes, private keys, account IDs, raw manifests or real saves. .gitignore is a convenience, not a security barrier.
- Do not trust an unfamiliar OAuth prompt; use official sign-in on your own device. Do not share codes with anyone.
- Keep dependency installation isolated and reviewed. No live credentials in CI.
- Run cloud commands only when expressly requested, for permitted access to your own saves. Stop on denied or throttled requests, without attempts to work around restrictions.
- Cloud operations are intentionally read-only. The sign-in operation naturally exchanges tokens; it does not modify save storage.
- The verifier only reads ordinary raw atom files under the export directory, rejects traversal and symlinks, and bounds manifest size. It is not a hardened sandbox for hostile archives. Inspect only trusted local export folders.
- Files created with POSIX mode 0700 / umask 077 still require private parent directories; Windows requires appropriate ACLs. Existing session-cache permissions must be checked separately.
- Backups are never written back by this project. Preserve pristine copies for any later restoration research.
- Report security concerns privately to the repository maintainer; never include private save files or secrets in a public issue.
