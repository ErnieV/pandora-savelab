import json
from pathlib import Path
import tempfile
import unittest

from pandora_savelab.offline import inspect_file, verify_export, compare_files, ValidationError
from pandora_savelab.upstream_helpers import canonical, sha


class OfflineTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.addCleanup(self.temp.cleanup)
        (self.root / "raw_atoms").mkdir()
        self.payload = self.root / "raw_atoms" / "example.bin"
        self.payload.write_bytes(b"WSG synthetic!")
        self.atom = {"raw_relative_path": "raw_atoms/example.bin",
                     "size_bytes": self.payload.stat().st_size,
                     "sha256": sha(self.payload.read_bytes())}

    def manifest(self, atoms=None):
        atoms = [self.atom] if atoms is None else atoms
        data = {"version": 1, "status": "exported", "blob_count": 1,
                "atom_count": len(atoms), "unique_atom_bytes": self.atom["size_bytes"],
                "blobs": [{"atoms": atoms}]}
        (self.root / "export_manifest.json").write_bytes(canonical(data))

    def test_verify(self):
        self.manifest()
        self.assertTrue(verify_export(self.root)["ok"])

    def test_duplicate_reference(self):
        self.manifest([self.atom, self.atom])
        self.assertEqual(verify_export(self.root)["unique_atoms"], 1)

    def test_tamper(self):
        self.manifest()
        self.payload.write_bytes(b"bad")
        self.assertFalse(verify_export(self.root)["ok"])

    def test_traversal(self):
        self.manifest([dict(self.atom, raw_relative_path="../outside.bin")])
        self.assertFalse(verify_export(self.root)["ok"])

    def test_symlink(self):
        self.manifest()
        other = self.root / "other.bin"
        self.payload.rename(other)
        self.payload.symlink_to(other)
        self.assertFalse(verify_export(self.root)["ok"])

    def test_incomplete(self):
        (self.root / "export_manifest.json").write_text('{"version":1,"status":"partial"}')
        with self.assertRaises(ValidationError):
            verify_export(self.root)

    def test_inspect(self):
        self.assertTrue(inspect_file(self.payload)["signature_hint"].startswith("WSG"))

    def test_diff(self):
        other = self.root / "different"
        other.write_bytes(b"WSG synthetic?")
        report = compare_files(self.payload, other)
        self.assertEqual(report["different_bytes_at_same_offset"], 1)
        self.assertEqual(report["first_difference_offset"], 13)

    def test_diff_length(self):
        other = self.root / "different"
        other.write_bytes(self.payload.read_bytes() + b"x")
        self.assertEqual(compare_files(self.payload, other)["different_bytes_at_same_offset"], 1)

    def test_identical(self):
        self.assertTrue(compare_files(self.payload, self.payload)["identical"])
