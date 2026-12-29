"""Local read-only integrity checks. No token handling or network access."""
from dataclasses import dataclass, asdict
import hashlib
import json
from pathlib import Path, PurePosixPath
import re
from typing import Any

from .upstream_helpers import sha

BLOCK = 1024 * 1024
MAX_MANIFEST = 16 * 1024 * 1024


class ValidationError(ValueError):
    """Malformed or invalid input."""


def hash_file(path: Path) -> tuple[str, int]:
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        while block := stream.read(BLOCK):
            digest.update(block)
            size += len(block)
    return digest.hexdigest(), size


def signature(head: bytes) -> str:
    # These are format hints only, not a Borderlands parser.
    if head.startswith(b"GVAS"):
        return "GVAS (Unreal save candidate; game unconfirmed)"
    if head.startswith(b"WSG"):
        return "WSG (possible Borderlands classic save)"
    if head.startswith((b"CON ", b"LIVE", b"PIRS")):
        return "possible Xbox 360 package"
    if head.startswith(b"\x1f\x8b"):
        return "gzip"
    if head.startswith(b"PK\x03\x04"):
        return "ZIP"
    if not head:
        return "empty"
    return "unknown"


def inspect_file(path: Path) -> dict[str, Any]:
    digest, size = hash_file(path)
    with path.open("rb") as stream:
        head = stream.read(32)
    return {"size_bytes": size, "sha256": digest, "signature_hint": signature(head),
            "header_hex": head.hex(), "header_sha256": sha(head)}


def atom_path(root: Path, relative: object) -> Path:
    if not isinstance(relative, str) or "\\" in relative:
        raise ValidationError("invalid atom path")
    pure = PurePosixPath(relative)
    if (len(pure.parts) != 2 or pure.parts[0] != "raw_atoms"
            or pure.parts[1] in (".", "..") or not pure.parts[1].endswith(".bin")
            or pure.is_absolute() or pure.as_posix() != relative):
        raise ValidationError("invalid atom path")
    candidate = root.joinpath(*pure.parts)
    if any(p.is_symlink() for p in (candidate.parent, candidate)):
        raise ValidationError("symlink in atom path")
    if not candidate.is_file() or not candidate.resolve().is_relative_to(root.resolve()):
        raise ValidationError("atom missing or outside backup")
    return candidate


@dataclass
class Verification:
    ok: bool
    blobs: int
    atom_records: int
    unique_atoms: int
    verified_bytes: int
    errors: list[str]
    warnings: list[str]


def verify_export(root: Path) -> dict[str, Any]:
    """Validate a v1 upstream raw export against its local manifest.

    This proves local consistency, not account ownership, remote authenticity or
    whether the format can be restored.
    """
    manifest = root / "export_manifest.json"
    if manifest.is_symlink() or not manifest.is_file():
        raise ValidationError("missing or linked export manifest")
    if manifest.stat().st_size > MAX_MANIFEST:
        raise ValidationError("manifest exceeds size limit")
    data = json.loads(manifest.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("version") != 1 or data.get("status") != "exported":
        raise ValidationError("not a completed upstream v1 export")
    blobs = data.get("blobs")
    if not isinstance(blobs, list) or not blobs:
        raise ValidationError("missing or empty blob list")
    result = Verification(True, len(blobs), 0, 0, 0, [], [])
    verified: dict[str, tuple[str, int]] = {}
    seen: dict[str, tuple[str, int]] = {}
    for bi, blob in enumerate(blobs):
        if not isinstance(blob, dict) or not isinstance(blob.get("atoms"), list):
            result.errors.append(f"blob {bi}: invalid atoms")
            continue
        atom_total = 0
        for ai, atom in enumerate(blob["atoms"]):
            result.atom_records += 1
            label = f"blob {bi}, atom {ai}"
            try:
                if not isinstance(atom, dict):
                    raise ValidationError("invalid atom record")
                expected = atom.get("sha256")
                size = atom.get("size_bytes")
                relative = atom.get("raw_relative_path")
                if not isinstance(expected, str) or not re.fullmatch(r"[a-fA-F0-9]{64}", expected):
                    raise ValidationError("invalid SHA-256")
                if type(size) is not int or size < 0:
                    raise ValidationError("invalid atom size")
                path = atom_path(root, relative)
                ref = (expected.lower(), size)
                if relative in seen and seen[relative] != ref:
                    raise ValidationError("conflicting duplicate atom record")
                seen[relative] = ref
                if relative not in verified:
                    actual = hash_file(path)
                    if actual != ref:
                        raise ValidationError("size/hash mismatch")
                    verified[relative] = actual
                    result.verified_bytes += size
                atom_total += size
            except (OSError, ValidationError) as exc:
                result.errors.append(f"{label}: {exc}" if isinstance(exc, ValidationError)
                                     else f"{label}: file read failed")
        if type(blob.get("reported_size")) is int and blob["reported_size"] != atom_total:
            result.warnings.append(f"blob {bi}: reported aggregate size differs")
    result.unique_atoms = len(verified)
    if data.get("blob_count") != result.blobs or data.get("atom_count") != result.atom_records:
        result.errors.append("manifest counts do not match entries")
    if data.get("unique_atom_bytes") != result.verified_bytes:
        result.errors.append("manifest unique byte count does not match verified payloads")
    if not result.unique_atoms:
        result.errors.append("no verified payload atoms")
    result.ok = not result.errors
    return asdict(result)


def compare_files(a: Path, b: Path) -> dict[str, Any]:
    """Bounded-memory same-offset comparison, not structural diff."""
    changed = 0
    first = None
    last = None
    offset = 0
    with a.open("rb") as left, b.open("rb") as right:
        while True:
            x, y = left.read(BLOCK), right.read(BLOCK)
            if not x and not y:
                break
            if x != y:
                n = min(len(x), len(y))
                for i in range(n):
                    if x[i] != y[i]:
                        changed += 1
                        if first is None:
                            first = offset + i
                        last = offset + i
                if len(x) != len(y):
                    changed += abs(len(x) - len(y))
                    if first is None:
                        first = offset + n
                    last = offset + max(len(x), len(y)) - 1
            offset += max(len(x), len(y))
    return {"identical": changed == 0, "different_bytes_at_same_offset": changed,
            "first_difference_offset": first, "last_difference_offset": last}
