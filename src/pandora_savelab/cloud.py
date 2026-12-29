"""Opt-in wrapper of the pinned upstream read-only CLI.

We intentionally do not obtain tokens ourselves or implement cloud writes.
The user's local upstream authentication remains outside this repository.
"""
import importlib.util
import os
from pathlib import Path
import re
import subprocess
import sys

from .offline import ValidationError


def command_for(action: str, *, title_id: str | None = None,
                out_dir: Path | None = None, probe: bool = False) -> list[str]:
    base = [sys.executable, "-m", "xbox_save_harvest"]
    if action == "login":
        return base + ["login"]
    if action == "list":
        return base + ["list", "--filter", "Borderlands"] + (["--probe-storage"] if probe else [])
    if action == "export":
        if not title_id or not re.fullmatch(r"[0-9]{1,10}", title_id):
            raise ValidationError("provide the exact numeric title ID from discovery")
        if out_dir is None:
            raise ValidationError("provide a new private output directory")
        return base + ["export", "--title-id", title_id, "--out-dir", str(out_dir),
                       "--no-reconstruct"]
    raise ValidationError("unsupported cloud action")


def run(action: str, *, title_id: str | None = None, out_dir: Path | None = None,
        probe: bool = False) -> int:
    if importlib.util.find_spec("xbox_save_harvest") is None:
        raise ValidationError("optional cloud extra is not installed; read docs/first-run.md")
    cmd = command_for(action, title_id=title_id, out_dir=out_dir, probe=probe)
    if action == "export":
        assert out_dir is not None
        # Refuse reuse or overwrite. Keep any partial failure for local diagnosis.
        out_dir.mkdir(mode=0o700, parents=False, exist_ok=False)
    options = {"umask": 0o077} if os.name == "posix" else {}
    return subprocess.run(cmd, check=False, **options).returncode
