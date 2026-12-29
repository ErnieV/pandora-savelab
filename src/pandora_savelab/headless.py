"""Invoke the separately built GPL WillowTree engine over a file/process interface."""
from pathlib import Path
import subprocess

from .offline import ValidationError


def command_for(action: str, save: Path, engine: Path) -> list[str]:
    if action not in ("inspect", "roundtrip"):
        raise ValidationError("unsupported headless engine operation")
    if engine.suffix.lower() != ".dll" or not engine.is_file():
        raise ValidationError("provide the local built WillowTree.Headless.dll")
    if not save.is_file():
        raise ValidationError("provide a local raw WSG file")
    return ["dotnet", str(engine.resolve()), action, str(save.resolve())]


def run(action: str, save: Path, engine: Path) -> int:
    # Not a linked library; explicit local process and no cloud commands.
    return subprocess.run(command_for(action, save, engine), check=False).returncode
