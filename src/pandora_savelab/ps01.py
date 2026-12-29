"""Read-only, redacted PS-01 evidence collector for two local raw exports.

No authentication, cloud calls, save writes, automatic wrapper conversion, or
assertions of Xbox ownership/compatibility. Never print data from private saves.
"""
import json
from pathlib import Path
import subprocess

from .headless import command_for
from .offline import MAX_MANIFEST, ValidationError, atom_path, hash_file, signature, verify_export

MAX_SAVE = 16 * 1024 * 1024
MAX_ENGINE_OUTPUT = 32 * 1024 * 1024


def _snapshot(root, requested=None):
    """Return private internal evidence. The caller publishes only fixed labels."""
    result = {'integrity': 'not-verified', 'candidate': 'not-selected', 'rawWsgCandidates': 0}
    manifest = root / 'export_manifest.json'
    try:
        if manifest.is_symlink() or not manifest.is_file() or manifest.stat().st_size>MAX_MANIFEST:
            raise ValidationError('manifest missing')
        before = hash_file(manifest)
        if not verify_export(root)['ok']:
            result['integrity'] = 'failed'
            return result, None
        data = json.loads(manifest.read_text(encoding='utf-8'))
        if hash_file(manifest) != before:
            raise ValidationError('manifest changed')
        result['integrity'] = 'verified'
        atoms = {}
        for blob in data['blobs']:
            for atom in blob['atoms']:
                relative = atom['raw_relative_path']
                path = atom_path(root, relative)
                with path.open('rb') as stream:
                    hint = signature(stream.read(4))
                atoms[relative] = (path, atom, hint)
        candidates = [rel for rel, (_, _, hint) in atoms.items() if hint.startswith('WSG')]
        result['rawWsgCandidates'] = len(candidates)
        if requested is None and len(candidates) != 1:
            result['candidate'] = 'selection-required' if candidates else 'no-raw-wsg'
            return result, {'manifest':before, 'title':data.get('title_id'), 'path':None}
        chosen = requested if requested is not None else candidates[0]
        if chosen not in candidates:
            result['candidate'] = 'requested-atom-not-verified-raw-wsg'
            return result, {'manifest':before, 'title':data.get('title_id'), 'path':None}
        path, atom, _ = atoms[chosen]
        payload = hash_file(path)
        if payload != (atom['sha256'].lower(), atom['size_bytes']) or not 7 <= payload[1] <= MAX_SAVE:
            result['candidate'] = 'size-or-integrity-failed'
            return result, None
        result['candidate'] = 'selected-raw-wsg'
        return result, {'manifest':before, 'title':data.get('title_id'), 'path':path, 'payload':payload}
    except (OSError, ValueError, KeyError, TypeError):
        result['integrity'] = 'failed'
        return result, None


def _response(engine, path, action):
    proc = subprocess.run(command_for(action, path, engine), capture_output=True,
                          timeout=30, check=False)
    if len(proc.stdout) > MAX_ENGINE_OUTPUT:
        raise ValidationError('engine output exceeded bound')
    if proc.returncode not in ((0, 1) if action == 'roundtrip' else (0,)):
        raise ValidationError('engine operation failed')
    data = json.loads(proc.stdout)
    if not isinstance(data, dict) or data.get('schemaVersion') != 1:
        raise ValidationError('unexpected engine response')
    return proc.returncode, data


def _native(engine, private):
    """Strict response cross-check against the selected local payload."""
    p = private['path']
    digest, size = private['payload']
    report = {'inspection':'not-run', 'roundtrip':'not-run'}
    try:
        if hash_file(p) != (digest,size):
            raise ValidationError('candidate changed')
        _, inspected = _response(engine, p, 'inspect')
        if (inspected.get('parser') != 'WillowTreeBLDEnhanced-headless-research'
            or inspected.get('sourceSha256') != digest
            or inspected.get('platformConfirmed') is not False
            or inspected.get('restorationVerified') is not False
            or inspected.get('repairRequired') is not False
            or not isinstance(inspected.get('character'), dict)
            or any(not isinstance(inspected.get(k), list) for k in ('weapons','items','bank'))):
            raise ValidationError('unexpected inspection flags')
        report['inspection'] = 'passed'
        code, result = _response(engine,p,'roundtrip')
        if (result.get('originalSha256') != digest or result.get('originalBytes') != size
            or result.get('restorationVerified') is not False or type(result.get('identical')) is not bool
            or result['identical'] != (code == 0)
            or result['identical'] != (result.get('serializedSha256') == digest and result.get('serializedBytes') == size)):
            raise ValidationError('unexpected roundtrip response')
        report['roundtrip'] = 'byte-identical' if code == 0 else 'drift'
    except (OSError, ValueError, subprocess.TimeoutExpired):
        if report['inspection'] != 'passed':
            report['inspection'] = 'failed-or-unavailable'
        else:
            report['roundtrip'] = 'failed-or-unavailable'
    try:
        report['candidateUnchanged'] = hash_file(p) == (digest,size)
    except OSError:
        report['candidateUnchanged'] = False
    return report


def _unchanged(root, private):
    try:
        manifest = root / 'export_manifest.json'
        return (hash_file(manifest) == private['manifest'] and verify_export(root)['ok']
                and hash_file(manifest) == private['manifest']
                and (private['path'] is None or hash_file(private['path']) == private['payload']))
    except (OSError, ValueError):
        return False


def _title(value):
    if type(value) is int and value >= 0:
        return str(value)
    if isinstance(value,str) and value.isascii() and value.isdecimal() and len(value)<=10:
        return str(int(value))
    return None


def check_pair(first, second, *, engine=None, atom_first=None, atom_second=None):
    """Return an allowlisted report, never a private manifest or raw engine result."""
    first, second = first.expanduser().resolve(), second.expanduser().resolve()
    report = {'schemaVersion':1, 'stage':'PS-01-local-evidence',
              'status':'incomplete', 'titleMetadata':'unknown',
              'payloadChangedBetweenExports':None,
              'consoleCompatibilityVerified':False, 'restorationVerified':False,
              'cloudWritesPerformed':False}
    if first == second:
        report['status'] = 'distinct-exports-required'
        return report
    r1,p1 = _snapshot(first, atom_first)
    r2,p2 = _snapshot(second, atom_second)
    report['first'],report['second'] = r1,r2
    if not p1 or not p2:
        report['status'] = 'integrity-or-selection-failed'
        return report
    t1,t2 = _title(p1['title']),_title(p2['title'])
    if t1 is not None and t2 is not None:
        report['titleMetadata'] = 'same' if t1 == t2 else 'different'
    if report['titleMetadata'] == 'different':
        report['status'] = 'different-title-metadata'
        return report
    if not p1['path'] or not p2['path']:
        report['status'] = 'raw-candidate-required'
        return report
    try:
        if p1['path'].samefile(p2['path']):
            report['status'] = 'distinct-payload-files-required'
            return report
    except OSError:
        report['status'] = 'local-source-changed'
        return report
    report['payloadChangedBetweenExports'] = p1['payload'] != p2['payload']
    if engine is None:
        report['status'] = 'engine-required'
        return report
    r1.update(_native(engine.expanduser(),p1))
    r2.update(_native(engine.expanduser(),p2))
    r1['exportUnchanged'] = _unchanged(first,p1)
    r2['exportUnchanged'] = _unchanged(second,p2)
    if not all(r.get('candidateUnchanged') and r.get('exportUnchanged') for r in (r1,r2)):
        report['status'] = 'local-source-changed'
    elif all(r.get('inspection')=='passed' and r.get('roundtrip')=='byte-identical' for r in (r1,r2)):
        # Evidence only. The caller must independently verify actual title/edition,
        # independent export activity, source ownership, and representative coverage.
        report['status'] = 'offline-evidence-collected'
    else:
        report['status'] = 'native-check-failed-or-unavailable'
    return report
