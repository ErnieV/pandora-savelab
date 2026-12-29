"""Explicit, read-only game-engine boundary. No generic write operation."""
from pathlib import Path
from typing import Protocol
import json
import os
import subprocess
from dataclasses import dataclass
from . import headless
from .bl3_worker import PIN as BL3_PIN
from .editor_model import normalize_bl1, normalize_external
from .offline import ValidationError, hash_file
from .gear_contract import EngineIdentity, digest

WILLOWTREE_PIN = '8382be2368de2fc7119707d7ae5e856965912eee'
GIBBED_PIN = 'e7afdaf45265024725d55d9d19dfee5ce077ff2b'
TPS_PIN = '9be5c2d368ffee0ac9d7034c393700cc7a71a3ae'
FORMATS = ('auto', 'bl3-character', 'bl3-profile', 'bl2-pc', 'bl2-x360', 'tps-pc', 'tps-x360')


class InspectionAdapter(Protocol):
    def inspect(self, path: Path, action: str) -> dict: ...
    def project(self, native: dict) -> dict: ...
    def contract_identity(self) -> EngineIdentity: ...


@dataclass(frozen=True)
class EngineConfig:
    bl3_python: Path | None = None
    gibbed_engine: Path | None = None
    gibbed_libraries: Path | None = None
    tps_libraries: Path | None = None

    def available(self):
        separate = not (self.gibbed_libraries and self.tps_libraries and
                        self.gibbed_libraries.resolve() == self.tps_libraries.resolve())
        return {'bl3': bool(self.bl3_python and self.bl3_python.is_file()),
                'bl2': bool(self.gibbed_engine and self.gibbed_engine.is_file()
                            and self.gibbed_libraries and
                            (self.gibbed_libraries / 'Gibbed.Borderlands2.FileFormats.dll').is_file()),
                'tps': bool(separate and self.gibbed_engine and self.gibbed_engine.is_file()
                            and self.tps_libraries and
                            (self.tps_libraries / 'Gibbed.BorderlandsOz.FileFormats.dll').is_file())}


class WillowTreeAdapter:
    def __init__(self, engine: Path):
        self.engine = engine

    def contract_identity(self):
        return EngineIdentity('bl1', 'bl1-wsg', 'character', 'willowtree-headless', WILLOWTREE_PIN)

    def inspect(self, path: Path, action: str) -> dict:
        if not path.is_file() or not 0 < path.stat().st_size <= 16 * 1024 * 1024:
            raise ValidationError('Native save exceeds size limit.')
        before, size = hash_file(path)
        if not 0 < size <= 16 * 1024 * 1024:
            raise ValidationError('Native save exceeds size limit.')
        cmd = headless.command_for(action, path, self.engine)
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30, check=False)
        if proc.returncode not in ((0, 1) if action == 'roundtrip' else (0,)):
            raise ValidationError('Engine could not parse this WSG variant.')
        if len(proc.stdout) > 32 * 1024 * 1024:
            raise ValidationError('Engine response exceeds size limit.')
        data = json.loads(proc.stdout)
        if (not isinstance(data, dict) or type(data.get('schemaVersion')) is not int
                or data['schemaVersion'] != 1 or data.get('restorationVerified') is not False
                or hash_file(path)[0] != before):
            raise ValidationError('Unexpected WillowTree response or changed source.')
        if action == 'inspect':
            if (data.get('parser') != 'WillowTreeBLDEnhanced-headless-research'
                    or data.get('sourceSha256') != before or data.get('platformConfirmed') is not False
                    or not isinstance(data.get('character'), dict)
                    or any(not isinstance(data.get(g), list) or
                           any(not isinstance(r, dict) for r in data[g])
                           for g in ('weapons', 'items', 'bank'))):
                raise ValidationError('Invalid WillowTree inspection identity.')
        elif (data.get('originalSha256') != before or data.get('originalBytes') != size
              or not digest(data.get('serializedSha256')) or type(data.get('identical')) is not bool
              or data['identical'] != (proc.returncode == 0)
              or data['identical'] != (data['serializedSha256'] == before)):
            raise ValidationError('Invalid WillowTree roundtrip response.')
        return data

    def project(self, native: dict) -> dict:
        return normalize_bl1(native)


class ExternalAdapter:
    def __init__(self, config: EngineConfig, format_id: str):
        self.config = config
        self.format_id = format_id
        self.game = format_id.split('-', 1)[0]
        self.kind = 'profile' if format_id == 'bl3-profile' else 'character'
        self.revision = {'bl3': BL3_PIN, 'bl2': GIBBED_PIN, 'tps': TPS_PIN}[self.game]
        self.identity = {'bl3': 'bl3-cli', 'bl2': 'gibbed-bl2', 'tps': 'gibbed-tps'}[self.game]

    def contract_identity(self):
        return EngineIdentity(self.game, self.format_id, self.kind, self.identity, self.revision)

    def command(self, path, action):
        if action not in ('inspect', 'roundtrip'):
            raise ValidationError('Unsupported backend operation.')
        if not self.config.available()[self.game]:
            raise ValidationError('Selected engine is not configured. See multi-engine setup.')
        if self.game == 'bl3':
            # Do NOT resolve the venv python symlink: that can exit its venv.
            return [os.path.abspath(self.config.bl3_python), '-I',
                    str(Path(__file__).with_name('bl3_worker.py').resolve()), action,
                    self.kind, str(path.resolve())]
        libraries = self.config.tps_libraries if self.game == 'tps' else self.config.gibbed_libraries
        prefix = ['tps'] if self.game == 'tps' else []
        return ['dotnet', str(self.config.gibbed_engine.resolve()), *prefix, action,
                'PC' if self.format_id.endswith('-pc') else 'X360',
                str(path.resolve()), str(libraries.resolve())]

    def inspect(self, path, action):
        if not path.is_file() or not 0 < path.stat().st_size <= 16 * 1024 * 1024:
            raise ValidationError('Native save exceeds size limit.')
        before, size = hash_file(path)
        if not 0 < size <= 16 * 1024 * 1024:
            raise ValidationError('Native save exceeds size limit.')
        env = {k: v for k, v in os.environ.items()
               if k in ('PATH', 'HOME', 'USERPROFILE', 'SYSTEMROOT', 'TMPDIR', 'TMP', 'TEMP', 'DOTNET_ROOT')}
        env['DOTNET_GCHeapHardLimit'] = '10000000'  # 256 MiB in hex; not a sandbox
        cmd = self.command(path, action)
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30, check=False, env=env)
        if proc.returncode not in ((0, 1) if action == 'roundtrip' else (0,)) or len(proc.stdout) > 32 * 1024 * 1024:
            raise ValidationError('Backend rejected payload or could not start. No changes were requested.')
        data = json.loads(proc.stdout)
        if (not isinstance(data, dict) or type(data.get('schemaVersion')) is not int or data.get('schemaVersion') != 1
                or data.get('engine') != self.identity or data.get('engineRevision') != self.revision
                or data.get('documentKind') != self.kind or data.get('sourceSha256') != before
                or data.get('platformConfirmed') is not False or hash_file(path)[0] != before):
            raise ValidationError('Backend response did not match selected engine or original hash.')
        if self.game in ('bl2', 'tps') and data.get('selectedPlatform') != ('PC' if self.format_id.endswith('-pc') else 'X360'):
            raise ValidationError('Backend platform selection mismatch.')
        if action == 'roundtrip':
            if (not digest(data.get('serializedSha256')) or type(data.get('identical')) is not bool or data['identical'] != (proc.returncode == 0)
                    or (data['identical'] != (data.get('serializedSha256') == before))):
                raise ValidationError('Invalid roundtrip response.')
        return data

    def project(self, native):
        return normalize_external(native, self.game)


def select_adapter(signature_hint: str, engine: Path, config: EngineConfig | None = None,
                   format_id: str = 'auto') -> InspectionAdapter | None:
    if format_id not in FORMATS:
        raise ValidationError('Unknown format selection.')
    if format_id == 'auto':
        return WillowTreeAdapter(engine) if signature_hint.startswith('WSG') else None
    if format_id.startswith('bl3-') and not signature_hint.startswith('GVAS'):
        raise ValidationError('Selected BL3 type requires a raw GVAS payload.')
    if format_id.startswith(('bl2-', 'tps-')) and signature_hint != 'unknown':
        raise ValidationError('Selected Gibbed type requires an unwrapped native payload.')
    return ExternalAdapter(config or EngineConfig(), format_id)
