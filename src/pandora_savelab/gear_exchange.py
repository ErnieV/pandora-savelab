"""Local WillowTree text exchange gateway and evidence-only candidate checks.

The C# process owns the codec. A local catalog match is not a game-valid
component or slot rule. This module cannot create an executable plan.
"""
import json
import os
from pathlib import Path
import sqlite3
import subprocess

from .editor_engine import WILLOWTREE_PIN
from .gear_contract import digest, require
from .local_catalog import open_catalog
from .offline import ValidationError

FORMATS = {'willowtree-bl1-text-v4': 4, 'willowtree-bl1-text-v6': 6}
KINDS = {'weapon': 14, 'item': 9}
MAX_INPUT = 65536
MAX_OUTPUT = 512 * 1024
MAX_SOURCES = 24


def _text(value, limit, message, allow_empty=False):
    require(isinstance(value, str), message)
    try:
        size = len(value.encode('utf-8'))
    except UnicodeError:
        raise ValidationError(message) from None
    require(size <= limit and (allow_empty or size > 0) and '\x00' not in value, message)
    return value


def _namespace(format_id, kind):
    require(isinstance(format_id, str) and format_id in FORMATS
            and isinstance(kind, str) and kind in KINDS, 'Unsupported BL1 exchange namespace or kind.')


def _check_envelope(data, format_id, kind):
    _namespace(format_id, kind)
    require(isinstance(data, dict) and type(data.get('schemaVersion')) is int
            and data['schemaVersion'] == 1 and data.get('game') == 'bl1'
            and data.get('engine') == 'willowtree-headless'
            and data.get('upstreamRevision') == WILLOWTREE_PIN
            and data.get('format') == format_id and data.get('kind') == kind
            and data.get('canonicalRoundtrip') is True
            and all(data.get(k) is False for k in ('nativeItemVerified', 'compatibilityVerified', 'executable')),
            'Unexpected exchange response identity.')
    parts, values = data.get('parts'), data.get('values')
    require(isinstance(parts, list) and len(parts) == KINDS[kind]
            and isinstance(values, list) and len(values) == FORMATS[format_id],
            'Unexpected exchange field counts.')
    for part in parts:
        _text(part, 1024, 'Invalid exchange part line.', allow_empty=True)
        require(not any(ord(c) < 32 or 127 <= ord(c) <= 159 for c in part), 'Invalid exchange part line.')
    require(all(type(v) is int and -2**31 <= v < 2**31 for v in values)
            and all(-32768 <= values[i] <= 32767 for i in (1, 3))
            and (len(values) == 4 or all(v in (0, 1) for v in values[4:])),
            'Invalid exchange numeric fields.')
    # This is an independent wire-integrity check, not a save serializer.
    canonical = '\r\n'.join(parts + [str(v) for v in values]) + '\r\n'
    require(data.get('canonicalCode') == canonical, 'Exchange canonical text mismatch.')
    return {'schemaVersion': 1, 'game': 'bl1', 'engine': 'willowtree-headless',
            'upstreamRevision': WILLOWTREE_PIN, 'format': format_id, 'kind': kind,
            'parts': parts, 'values': values, 'canonicalCode': canonical,
            'canonicalRoundtrip': True, 'nativeItemVerified': False,
            'compatibilityVerified': False, 'executable': False}


def exchange(engine, action, format_id, kind, value):
    """Call configured local process with bounded private stdin; never a save path."""
    _namespace(format_id, kind)
    require(action in ('decode', 'encode'), 'Unsupported exchange action.')
    engine = Path(engine).expanduser().resolve()
    require(engine.is_file() and engine.suffix.lower() == '.dll', 'Configure the local WillowTree engine.')
    if action == 'decode':
        payload = _text(value, MAX_INPUT, 'Invalid or excessive exchange code.').encode()
    else:
        require(isinstance(value, dict) and set(value) == {'parts', 'values'}, 'Expected parts and values.')
        require(isinstance(value['parts'], list) and len(value['parts']) == KINDS[kind]
                and all(isinstance(p, str) for p in value['parts'])
                and isinstance(value['values'], list) and len(value['values']) == FORMATS[format_id]
                and all(type(v) is int for v in value['values']), 'Invalid exchange field types.')
        try:
            payload = json.dumps(value, ensure_ascii=False, allow_nan=False).encode()
        except (ValueError, TypeError, UnicodeError):
            raise ValidationError('Invalid exchange fields.') from None
        require(len(payload) <= MAX_INPUT, 'Exchange input exceeds size limit.')
    env = {k: v for k, v in os.environ.items()
           if k in ('PATH', 'HOME', 'USERPROFILE', 'SYSTEMROOT', 'TMPDIR', 'TMP', 'TEMP', 'DOTNET_ROOT')}
    try:
        proc = subprocess.run(['dotnet', str(engine), 'gear-' + action, format_id, kind],
                              input=payload, capture_output=True, timeout=30, check=False, env=env)
    except (OSError, subprocess.TimeoutExpired):
        raise ValidationError('Exchange engine unavailable or timed out.') from None
    require(proc.returncode == 0 and len(proc.stdout) <= MAX_OUTPUT, 'Exchange engine rejected input.')
    try:
        data = _check_envelope(json.loads(proc.stdout), format_id, kind)
    except (UnicodeError, json.JSONDecodeError):
        raise ValidationError('Malformed exchange engine response.') from None
    if action == 'decode':
        normalized = value.replace('\r\n', '\n')
        if normalized.endswith('\n'):
            normalized = normalized[:-1]
        require('\r\n'.join(normalized.split('\n')) + '\r\n' == data['canonicalCode'],
                'Decoded code did not match supplied text.')
    else:
        require(data['parts'] == value['parts'] and data['values'] == value['values'],
                'Encoded data did not match supplied fields.')
    return data


def _evidence(db, reference, edition):
    if reference in ('', 'None'):
        return 'empty-slot-unverified', []
    if not edition:
        return 'edition-not-selected', []
    if db is None:
        return 'catalog-unavailable', []
    rows = db.execute("""SELECT DISTINCT s.format,s.edition,s.locale,s.label,s.sha256,r.kind
        FROM records r JOIN sources s ON s.id=r.source_id
        WHERE r.native=1 AND r.ref=? COLLATE BINARY AND s.game='bl1' AND s.edition=? COLLATE BINARY
        ORDER BY s.sha256,s.label,r.kind LIMIT ?""", (reference, edition, MAX_SOURCES+1)).fetchall()
    if not rows:
        return 'unresolved-exact-reference', []
    if len(rows) > MAX_SOURCES:
        return 'excessive-source-matches', []
    require(all(digest(row[4]) for row in rows), 'Invalid local source digest.')
    return 'matched-local-reference', [
        dict(format=r[0], editionLabel=r[1], locale=r[2], sourceLabel=r[3], sourceSha256=r[4], recordKind=r[5])
        for r in rows]


def check_code(workspace, engine, format_id, kind, text, edition=''):
    """Decode and report precise source matches, never authorize insertion."""
    edition = _text(edition, 200, 'Invalid edition label.', allow_empty=True)
    decoded = exchange(engine, 'decode', format_id, kind, text)
    db = None
    try:
        db = open_catalog(workspace)
        if db is not None:
            db.execute('BEGIN')  # one read-only SQLite snapshot across all slot lookups
        slots = []
        for i, part in enumerate(decoded['parts']):
            state, sources = _evidence(db, part, edition)
            slots.append({'index': i, 'reference': part, 'status': state, 'sources': sources,
                          'slotRuleVerified': False})
    except (OSError, ValueError, sqlite3.Error):
        # Keep raw catalog errors and private paths out of output.
        raise ValidationError('Private catalog could not be checked.') from None
    finally:
        if db is not None:
            db.close()
    counts = {}
    for slot in slots:
        state = slot['status']
        counts[state] = counts.get(state, 0) + 1
    return {'schemaVersion': 1, 'candidate': decoded, 'editionLabel': edition or None,
            'editionVerified': False, 'targetDocument': None, 'slots': slots,
            'referenceCounts': counts, 'validation': {
                'status': 'unknown', 'eligibleForInsertion': False,
                'reasons': ['target-native-document-unverified', 'edition-build-unverified',
                            'slot-cardinality-and-compatibility-unverified',
                            'dlc-and-level-constraints-unverified',
                            'native-item-readback-unverified'] +
                           (['unresolved-or-unverified-references'] if
                            any(s['status'] != 'matched-local-reference' for s in slots) else [])},
            'nativeItemVerified': False, 'executable': False}
