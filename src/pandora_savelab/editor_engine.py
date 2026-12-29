"""Game-engine boundary. Only BL1 raw WSG is wired; no generic write operation."""
from pathlib import Path
from typing import Protocol
import json
import subprocess
from . import headless
from .editor_model import normalize_bl1
from .offline import ValidationError


class InspectionAdapter(Protocol):
    def inspect(self, path: Path, action: str) -> dict: ...
    def project(self, native: dict) -> dict: ...


class WillowTreeAdapter:
    def __init__(self, engine: Path):
        self.engine = engine

    def inspect(self, path: Path, action: str) -> dict:
        cmd = headless.command_for(action, path, self.engine)
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30, check=False)
        if proc.returncode not in ((0, 1) if action == 'roundtrip' else (0,)):
            raise ValidationError('Engine could not parse this WSG variant.')
        return json.loads(proc.stdout)

    def project(self, native: dict) -> dict:
        return normalize_bl1(native)


def select_adapter(signature_hint: str, engine: Path) -> InspectionAdapter | None:
    # Hint only; the engine must successfully validate the native payload.
    # GVAS, legacy packages and unknown payloads must not be sent to a guessed parser.
    if signature_hint.startswith('WSG'):
        return WillowTreeAdapter(engine)
    return None
