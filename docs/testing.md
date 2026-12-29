# Testing

## Offline regression

Run from the root with an editable installation or `PYTHONPATH=src`:

```bash
python -m unittest discover -s tests -v
pandora --help
```

Fixtures are generated synthetically in temporary directories. Test baseline hash, duplicate references, corruption, traversal, symlink rejection, incomplete manifests, signature hints, comparison and fixed cloud command construction. No test makes a network request. CI intentionally installs no cloud extra.

## Next tests

- Additional malformed JSON, metadata, size, duplicate and missing file cases.
- A real sanitized schema subset from an authorized export, without account identifiers or actual proprietary payloads.
- Bounded parser and property-style round trip tests per verified format.
- Manual macOS compatibility test of pinned dependency, followed by Windows/Linux if useful.
- Controlled live experiment only on a user-controlled account. Record HTTP outcome category, not full credentials or server responses.

No automatic restoration test is permitted at this stage.
