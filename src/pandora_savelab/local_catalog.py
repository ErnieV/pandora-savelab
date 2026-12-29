"""Private, read-only catalog projection. Never downloads data or writes saves."""
import argparse
import csv
from contextlib import closing
import hashlib
import io
import json
import lzma
import os
from pathlib import Path
import sqlite3
import tempfile

DB_NAME = 'weapon-catalog.sqlite3'
MAX_BYTES = 64 * 1024 * 1024
GAMES = {'bl1', 'bl2', 'tps', 'bl3'}
FORMATS = {'willow-titles', 'willow-partnames', 'willow-components', 'gear-calculator', 'bl3-part-effects',
           'bl3-balance-csv', 'bl3-item-links', 'name-map', 'json-resource', 'localized-csv'}
SCHEMA = """
CREATE TABLE sources(id INTEGER PRIMARY KEY, format TEXT NOT NULL, game TEXT NOT NULL,
 edition TEXT NOT NULL, locale TEXT NOT NULL, label TEXT NOT NULL, sha256 TEXT NOT NULL);
CREATE TABLE records(source_id INTEGER NOT NULL REFERENCES sources(id), kind TEXT NOT NULL,
 ref TEXT NOT NULL, native INTEGER NOT NULL, name TEXT, flavor TEXT, description TEXT,
 payload TEXT NOT NULL);
CREATE INDEX lookup ON records(native,ref,source_id);
PRAGMA user_version=1;
"""


def _read(path):
    if not path.is_file() or path.stat().st_size > MAX_BYTES:
        raise ValueError('Input must be a regular file up to 64 MiB.')
    raw = path.read_bytes()
    if len(raw) > MAX_BYTES:
        raise ValueError('Input exceeds size limit.')
    digest = hashlib.sha256(raw).hexdigest()
    if path.suffix.lower() == '.xz':
        with lzma.LZMAFile(io.BytesIO(raw)) as stream:
            raw = stream.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError('Decompressed input exceeds size limit.')
    return raw.decode('utf-8-sig'), digest


def _unquote(value):
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] == '"':
        return value[1:-1]
    return value


def _ini(text):
    """Keep ordered fields, including duplicate keys and original value strings."""
    section, fields = None, []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith((';', '#')):
            continue
        if stripped.startswith('[') and stripped.endswith(']'):
            if section is not None:
                yield section, fields
            section, fields = stripped[1:-1], []
        elif section is not None and '=' in line:
            key, value = line.split('=', 1)
            fields.append((key.strip(), _unquote(value)))
    if section is not None:
        yield section, fields


def _row(kind, ref, native=False, name=None, flavor=None, description=None, payload=None):
    if not isinstance(ref, str) or not ref.strip():
        raise ValueError('Empty reference in source data.')
    for value in (name, flavor, description):
        if value is not None and not isinstance(value, str):
            raise ValueError('Unexpected text field.')
    return (kind, ref, int(native), name, flavor, description, json.dumps(payload, ensure_ascii=False))


def _required_csv(text, headers):
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames or not set(headers).issubset(reader.fieldnames):
        raise ValueError('Unexpected CSV header.')
    for row in reader:
        if None in row or any(row[h] is None for h in headers):
            raise ValueError('Malformed CSV row.')
        yield row


def records(format_id, text):
    """Yield searchable records; symbolic keys never masquerade as native paths."""
    if format_id == 'willow-titles':
        for ref, fields in _ini(text):
            d = dict(fields)
            yield _row('part', ref, True, d.get('PartName'),
                       '\n'.join(v for k,v in fields if k == 'NoConstraintText') or None,
                       '\n'.join(v for k,v in fields if k == 'Description') or None, fields)
    elif format_id == 'willow-partnames':
        for section, fields in _ini(text):
            if section == 'NameTable':
                for ref, name in fields:
                    yield _row('part-name', ref, True, name, payload={'name': name})
    elif format_id == 'willow-components':
        for ref, fields in _ini(text):
            yield _row('symbolic-part', ref, name=dict(fields).get('PartName'), payload=fields)
    elif format_id == 'gear-calculator':
        data = json.loads(text)
        if not isinstance(data, dict) or not isinstance(data.get('types'), dict):
            raise ValueError('Unexpected gear calculator structure.')
        # Keep every top-level section as supplied, plus a searchable symbolic part projection.
        for key, value in data.items():
            yield _row('resource-section', key, payload=value)
        for ty, value in data['types'].items():
            for slot, definitions in value.get('slots', {}).items():
                for token, part in definitions.get('parts', {}).items():
                    yield _row('symbolic-part', f'{ty}/{slot}/{token}', name=part.get('pn') or part.get('name'),
                               description=part.get('desc'), payload=part)
        for section in ('materials', 'shieldMaterials', 'sharedPrefixes', 'sharedTitles'):
            for token, part in data.get(section, {}).items():
                if isinstance(part, dict):
                    yield _row('symbolic-part', f'{section}/{token}', name=part.get('pn') or part.get('name'),
                               description=part.get('desc'), payload=part)
    elif format_id == 'bl3-part-effects':
        for row in _required_csv(text, ('Part','Positives','Negatives','Effects')):
            yield _row('symbolic-part', row['Part'], description=row['Effects'], payload=row)
    elif format_id == 'bl3-balance-csv':
        for row in csv.reader(io.StringIO(text)):
            if not row:
                continue
            if len(row) != 2:
                raise ValueError('Expected two columns in balance CSV.')
            yield _row('balance-name', row[0], name=row[1], payload=row)
    elif format_id == 'bl3-item-links':
        for row in _required_csv(text, ('Item - Name','Item - Code','Item - Link')):
            # Codes are retained privately as references, never applied or validated.
            yield _row('item-reference', row['Item - Link'], name=row['Item - Name'], payload=row)
    elif format_id in ('name-map', 'json-resource'):
        data = json.loads(text)
        if not isinstance(data, dict):
            raise ValueError('Expected JSON object.')
        for key, value in data.items():
            if format_id == 'name-map' and not isinstance(value, str):
                raise ValueError('Expected string name mapping.')
            yield _row(format_id, key, name=value if format_id == 'name-map' else None, payload=value)
    elif format_id == 'localized-csv':
        # Explicit user-provided exact reference mapping; no generated IDs or fuzzy matching.
        for row in _required_csv(text, ('reference','name','flavor','description')):
            yield _row('part', row['reference'], True, row['name'] or None,
                       row['flavor'] or None, row['description'] or None, row)
    else:
        raise ValueError('Unsupported input format.')


def _source(entry, base):
    if not isinstance(entry, dict):
        raise ValueError('Invalid source entry.')
    fmt, game = entry.get('format'), entry.get('game')
    if fmt not in FORMATS or game not in GAMES:
        raise ValueError('Unknown format or game.')
    if (fmt.startswith('willow-') or fmt == 'gear-calculator') and game != 'bl1':
        raise ValueError('BL1 input requires bl1.')
    if fmt.startswith('bl3-') and game != 'bl3':
        raise ValueError('BL3 input requires bl3.')
    for field in ('path','edition','locale','label'):
        if not isinstance(entry.get(field), str) or not entry[field].strip() or len(entry[field]) > (4096 if field == 'path' else 200):
            raise ValueError('Input needs path, edition, locale and source label.')
    path = Path(entry['path']).expanduser()
    if not path.is_absolute():
        path = base / path
    return fmt, game, entry['edition'], entry['locale'], entry['label'], path


def build(manifest, workspace, *, replace=False):
    """Build fresh private SQLite via same-directory atomic publication."""
    manifest = Path(manifest).expanduser().resolve()
    workspace = Path(workspace).expanduser().resolve()
    # Protect even when run from a source checkout, and reject any Git checkout ancestor.
    if any((p / '.git').exists() or ((p / 'AGENTS.md').exists() and (p / 'pyproject.toml').exists())
           for p in (workspace, *workspace.parents)):
        raise ValueError('Choose a private workspace outside any source repository.')
    raw, _ = _read(manifest)
    config = json.loads(raw)
    if not isinstance(config, dict) or config.get('schemaVersion') != 1 or not isinstance(config.get('sources'), list) or not config['sources']:
        raise ValueError('Expected schemaVersion 1 and a nonempty sources array.')
    workspace.mkdir(mode=0o700, parents=True, exist_ok=True)
    target = workspace / DB_NAME
    if target.is_symlink() or (target.exists() and not replace):
        raise ValueError('Catalog exists; use --replace explicitly to rebuild.')
    fd, temp = tempfile.mkstemp(prefix='.catalog-', suffix='.sqlite3', dir=workspace)
    os.close(fd)
    counts = []
    try:
        with closing(sqlite3.connect(temp)) as db, db:
            db.executescript(SCHEMA)
            for entry in config['sources']:
                fmt, game, edition, locale, label, path = _source(entry, manifest.parent)
                text, digest = _read(path)
                sid = db.execute('INSERT INTO sources(format,game,edition,locale,label,sha256) VALUES(?,?,?,?,?,?)',
                                 (fmt, game, edition, locale, label, digest)).lastrowid
                count = 0
                for row in records(fmt, text):
                    db.execute('INSERT INTO records VALUES(?,?,?,?,?,?,?,?)', (sid, *row))
                    count += 1
                if count == 0:
                    raise ValueError(f'No records parsed for {fmt}.')
                counts.append({'format':fmt, 'game':game, 'records':count, 'sha256':digest})
        if replace:
            os.replace(temp, target)
        else:
            os.link(temp, target)  # Atomic no-overwrite publication.
        return counts
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def open_catalog(workspace):
    path = Path(workspace) / DB_NAME
    if path.is_symlink():
        raise ValueError('Catalog must not be a symlink.')
    if not path.exists():
        return None
    if not path.is_file():
        raise ValueError('Catalog must be a regular file.')
    db = sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)
    try:
        if db.execute('PRAGMA user_version').fetchone()[0] != 1:
            raise ValueError('Unsupported local catalog schema.')
        return db
    except Exception:
        db.close()
        raise


def part_texts(workspace, view):
    """Only exact observed native references in the same game are eligible."""
    game = view['game']['id']
    refs = {p['reference'] for group in view['containers'].values() for item in group
            for p in (item.get('parts') or []) if isinstance(p, dict) and isinstance(p.get('reference'), str)}
    db = open_catalog(workspace)
    if db is None:
        return {}
    result = {}
    try:
        for ref in sorted(refs):
            rows = db.execute("""SELECT r.flavor,r.description,s.edition,s.locale,s.label
              FROM records r JOIN sources s ON s.id=r.source_id
              WHERE r.native=1 AND r.ref=? AND s.game=? AND (r.flavor IS NOT NULL OR r.description IS NOT NULL)
              ORDER BY s.id""", (ref, game)).fetchall()
            # Do not silently choose conflicting local edition/locale or text entries.
            if len({tuple(row[:4]) for row in rows}) != 1:
                continue
            flavor, description, edition, locale, label = rows[0]
            lines = [{'text': t.strip(), 'part': ref + ' · ' + kind}
                     for kind, value in [('flavor',flavor),('ability',description)]
                     for t in (value or '').splitlines() if 0 < len(t.strip()) <= 500]
            if lines:
                result[game, ref] = {'lines':lines[:24], 'edition':edition,'locale':locale,
                                     'source':label,'evidence':'local-source-unverified'}
        return result
    finally:
        db.close()


def search(workspace, game, query, limit=30, *, include_payload=False):
    db = open_catalog(workspace)
    if db is None:
        return []
    try:
        columns = "r.kind,r.ref,r.name,r.flavor,r.description,s.label" + (",r.payload" if include_payload else "")
        return db.execute(f"""SELECT {columns}
          FROM records r JOIN sources s ON s.id=r.source_id
          WHERE s.game=? AND (instr(lower(r.ref),lower(?)) OR instr(lower(coalesce(r.name,'')),lower(?))
            OR instr(lower(coalesce(r.flavor,'')),lower(?)) OR instr(lower(coalesce(r.description,'')),lower(?)))
          ORDER BY r.kind,r.ref LIMIT ?""",(game,query,query,query,query,limit)).fetchall()
    finally:
        db.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--workspace', type=Path, default=Path.home()/'.pandora-savelab')
    sub = parser.add_subparsers(dest='command', required=True)
    create = sub.add_parser('build')
    create.add_argument('--manifest', required=True, type=Path)
    create.add_argument('--replace', action='store_true')
    find = sub.add_parser('search')
    find.add_argument('--game', choices=sorted(GAMES), required=True)
    find.add_argument('query')
    find.add_argument('--include-payload', action='store_true', help='Display local raw structured fields too.')
    args = parser.parse_args(argv)
    try:
        if args.command == 'build':
            print(json.dumps(build(args.manifest, args.workspace, replace=args.replace), indent=2))
        else:
            print(json.dumps(search(args.workspace, args.game, args.query, include_payload=args.include_payload), ensure_ascii=False, indent=2))
    except (ValueError, OSError, sqlite3.Error, lzma.LZMAError) as exc:
        parser.exit(1, f'Catalog error: {exc}\n')


if __name__ == '__main__':
    main()
