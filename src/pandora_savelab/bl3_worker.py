"""Standalone, read-only adapter for the pinned optional BL3 CLI library.

Run with an isolated Python interpreter (-I). Never imports Pandora, accesses
cloud state, or writes any user file. Third-party resources remain external.
"""
import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import struct
import tempfile

PIN = 'd459b28a7e88f1a5ae0f16118272d8a5383b8b04'
URL = 'https://github.com/apocalyptech/bl3-cli-saveedit.git'
MAX_SIZE = 16 * 1024 * 1024
TYPES = {'character': 'OakSaveGame', 'profile': 'BP_DefaultOakProfile_C'}


def require_pinned_install():
    dist = importlib.metadata.distribution('bl3-cli-saveedit')
    direct = json.loads(dist.read_text('direct_url.json') or '{}')
    if direct.get('url') != URL or direct.get('vcs_info', {}).get('commit_id') != PIN:
        raise ValueError('Install the reviewed upstream Git commit in a separate venv.')


def preflight(data, kind):
    """Bound the observed upstream GVAS header before invoking its parser."""
    if kind not in TYPES or not 4 <= len(data) <= MAX_SIZE or data[:4] != b'GVAS':
        raise ValueError('Unsupported input.')
    cursor = 4

    def take(n):
        nonlocal cursor
        if n < 0 or cursor + n > len(data):
            raise ValueError('Truncated header.')
        result = data[cursor:cursor + n]
        cursor += n
        return result

    def integer():
        return struct.unpack('<I', take(4))[0]

    def string():
        n = integer()
        if n <= 1:
            return ''
        if n > 4096:
            raise ValueError('Oversized header string.')
        raw = take(n)
        if raw[-1:] != b'\0':
            raise ValueError('Unterminated header string.')
        return raw[:-1].decode('utf-8')

    take(18)  # two uint32, three uint16, engine build uint32
    string()
    integer()
    count = integer()
    if count > 4096:
        raise ValueError('Oversized custom format table.')
    take(count * 20)
    if string() != TYPES[kind]:
        raise ValueError('Selected document type does not match header.')
    size = integer()
    if size != len(data) - cursor:
        raise ValueError('Invalid payload length.')


def read_limited(path):
    with path.open('rb') as f:
        data = f.read(MAX_SIZE + 1)
    if len(data) > MAX_SIZE:
        raise ValueError('Save exceeds size limit.')
    return data


def item_view(item, index):
    # The pinned library exposes basic metadata publicly; its decoded part
    # arrays are private and version-specific, so do not claim a complete
    # reconstruction when it reports unsupported parts.
    try:
        name, level, balance = item.eng_name, item.level, item.balance
        parts = []
        if balance:
            parts.append({'label': 'Balance', 'reference': balance})
        if getattr(item, 'parts_parsed', False) and getattr(item, 'can_parse_parts', False):
            for label, attr in [('Component', '_parts'), ('Generic part', '_generic_parts')]:
                for reference, _ in getattr(item, attr, []):
                    parts.append({'label': label, 'reference': reference})
        return {'nativeIndex': index, 'name': name or f'Unknown serial {index + 1}',
                'parts': parts, 'attributes': {'level': level, 'mayhemLevel': item.mayhem_level,
                    'manufacturer': getattr(item, '_manufacturer', None)},
                'serialDecoded': bool(getattr(item, 'can_parse', False)),
                'partsDecoded': bool(getattr(item, 'parts_parsed', False) and getattr(item, 'can_parse_parts', False))}
    except (ValueError, KeyError, IndexError, AssertionError, TypeError, struct.error):
        return {'nativeIndex': index, 'name': f'Opaque serial {index + 1}', 'parts': [],
                'attributes': {}, 'serialDecoded': False, 'partsDecoded': False}


def project_document(obj, kind):
    if kind == 'profile':
        return {'character': {'name': 'BL3 profile', 'goldenKeys': obj.get_golden_keys(),
                              'diamondKeys': obj.get_diamond_keys()},
                'containers': {'sharedBank': [item_view(i, n) for n, i in enumerate(obj.get_bank_items())],
                               'lostLoot': [item_view(i, n) for n, i in enumerate(obj.get_lostloot_items())]}}
    try:
        character_class = obj.get_class(eng=True)
    except KeyError:
        character_class = None
    return {'character': {'name': obj.get_char_name(), 'class': character_class,
                          'level': obj.get_level(), 'experience': obj.get_xp(),
                          'cash': obj.get_money(), 'eridium': obj.get_eridium()},
            # Keep mixed inventory in native order. Do not infer a weapon
            # classification or invent a bank in a character document.
            'containers': {'inventory': [item_view(i, n) for n, i in enumerate(obj.get_items())]}}


def process(path, kind, action):
    original = read_limited(path)
    preflight(original, kind)
    require_pinned_install()
    from bl3save.bl3save import BL3Save
    from bl3save.bl3profile import BL3Profile
    with tempfile.TemporaryDirectory(prefix='pandora-bl3-') as name:
        work = Path(name)
        src = work / 'original.sav'
        src.write_bytes(original)
        obj = (BL3Save if kind == 'character' else BL3Profile)(str(src))
        result = {'schemaVersion': 1, 'engine': 'bl3-cli', 'engineRevision': PIN,
                  'documentKind': kind, 'sourceSha256': hashlib.sha256(original).hexdigest(),
                  'platformConfirmed': False}
        if action == 'inspect':
            return result | project_document(obj, kind)
        if action != 'roundtrip':
            raise ValueError('Unsupported operation.')
        candidate = work / 'candidate.sav'
        obj.save_to(str(candidate))
        encoded = read_limited(candidate)
        # Exact identity is the only success criterion; no output is retained.
        return result | {'identical': original == encoded, 'originalBytes': len(original),
                         'serializedBytes': len(encoded),
                         'serializedSha256': hashlib.sha256(encoded).hexdigest()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['inspect', 'roundtrip'])
    parser.add_argument('kind', choices=list(TYPES))
    parser.add_argument('path', type=Path)
    args = parser.parse_args()
    try:
        result = process(args.path, args.kind, args.action)
        print(json.dumps(result, allow_nan=False))
        return 0 if result.get('identical', True) else 1
    except Exception:
        import sys
        print('BL3 parser rejected input or pinned dependency unavailable.', file=sys.stderr)
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
