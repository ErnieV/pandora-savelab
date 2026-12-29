# Contributor and coding-agent instructions

- Primary target: Xbox Series S, Borderlands GOTY from Legendary Collection; macOS-first Python.
- Read README.md and docs/README.md before work. Keep architecture and roadmap current.
- Phase 1 first: no weapon editor implementation based on guessed save structures.
- Do not implement cloud writes, forced lock handling, authorization workarounds or live automated testing before the documented restoration gates.
- Keep cloud integration optional and read-only; maintain explicit title selection and a fresh output directory.
- Never commit secrets, private backups, actual game asset dumps or account identifiers. Use synthetic fixtures, offline tests and original artwork only.
- Pin and audit upstream revisions; preserve third-party licenses and notices when copying code.
- Do not claim live access, compatibility or successful restoration without evidence.
- Run `PYTHONPATH=src python -m unittest discover -s tests -v` before committing. Keep implementation, docs and tests in sync.

- Treat WillowTree as the first external backend. Follow docs/willowtree-integration.md; do not merge GPL-derived code into the MIT package without a documented licensing/distribution decision.

- Code under engines/willowtree-headless/ is GPL-3.0-or-later (separate executable). Preserve the source headers and corresponding-source obligations. Run its self-test on .NET 10; do not import/link its code into the MIT Python package.
