"""File-based handoff to a separately installed WillowTree application.

No WillowTree source is embedded, and this module never launches it or writes
cloud storage. A WSG signature is only a candidate, not proof of compatibility.
"""
import json
from pathlib import Path
import shutil
from typing import Any

from .offline import ValidationError, atom_path, compare_files, hash_file, inspect_file, verify_export


def stage(backup: Path, relative: str, destination: Path) -> dict[str, Any]:
    """Make pristine and editable copies of a verified, selected WSG atom."""
    report = verify_export(backup)
    if not report["ok"]:
        raise ValidationError("backup verification failed")
    manifest = json.loads((backup / "export_manifest.json").read_text(encoding="utf-8"))
    matching = [a for b in manifest["blobs"] for a in b["atoms"]
                if a["raw_relative_path"] == relative]
    if not matching:
        raise ValidationError("atom is not referenced by the verified export")
    source = atom_path(backup, relative)
    info = inspect_file(source)
    if not info["signature_hint"].startswith("WSG"):
        raise ValidationError("not a raw WSG candidate; identify its format first")
    if info["sha256"] != matching[0]["sha256"].lower() or info["size_bytes"] != matching[0]["size_bytes"]:
        raise ValidationError("source changed since manifest verification")
    destination.mkdir(mode=0o700, parents=False, exist_ok=False)
    for name in ("original.sav", "working.sav"):
        target = destination / name
        with source.open("rb") as src, target.open("xb") as dst:
            shutil.copyfileobj(src, dst)
        target.chmod(0o600)
        if hash_file(target) != (info["sha256"], info["size_bytes"]):
            raise ValidationError("copy integrity check failed; discard staging directory")
    record = {"version": 1, "original_sha256": info["sha256"],
              "original_size_bytes": info["size_bytes"], "format_hint": "WSG",
              "original": "original.sav", "working": "working.sav"}
    with (destination / "handoff.json").open("x", encoding="utf-8") as stream:
        json.dump(record, stream, indent=2)
    (destination / "handoff.json").chmod(0o600)
    return {"staged": True, "format_hint": "WSG", "compatibility_verified": False,
            "original_size_bytes": info["size_bytes"], "working_file": "working.sav"}


def review(directory: Path) -> dict[str, Any]:
    """Check that the pristine copy survived and describe differences offline."""
    record_path = directory / "handoff.json"
    original = directory / "original.sav"
    working = directory / "working.sav"
    for path in (record_path, original, working):
        if path.is_symlink() or not path.is_file():
            raise ValidationError("handoff file missing or linked")
    if record_path.stat().st_size > 65536:
        raise ValidationError("handoff metadata too large")
    record = json.loads(record_path.read_text(encoding="utf-8"))
    if not isinstance(record, dict) or record.get("version") != 1 or record.get("format_hint") != "WSG":
        raise ValidationError("invalid handoff metadata")
    if hash_file(original) != (record.get("original_sha256"), record.get("original_size_bytes")):
        raise ValidationError("pristine staged copy changed")
    result = compare_files(original, working)
    working_status = inspect_file(working)
    result["working_size_bytes"] = working_status["size_bytes"]
    result["working_is_wsg_candidate"] = working_status["signature_hint"].startswith("WSG")
    result["ok"] = result["working_is_wsg_candidate"]
    result["compatibility_verified"] = False
    result["restorable_verified"] = False
    return result
