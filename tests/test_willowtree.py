"""Synthetic handoff tests; they do not prove WillowTree compatibility."""
from pathlib import Path
import tempfile
import unittest
from pandora_savelab.offline import ValidationError
from pandora_savelab.upstream_helpers import sha, canonical
from pandora_savelab.willowtree import stage, review


class WillowTreeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.backup = self.root / "backup"
        (self.backup / "raw_atoms").mkdir(parents=True)
        self.source = self.backup / "raw_atoms" / "test.bin"
        self.dest = self.root / "handoff"
        self.fixture(b"WSG test")

    def fixture(self, payload):
        self.source.write_bytes(payload)
        manifest = {"version": 1, "status": "exported", "blob_count": 1, "atom_count": 1,
                    "unique_atom_bytes": len(payload), "blobs": [{"atoms": [
                        {"raw_relative_path": "raw_atoms/test.bin", "size_bytes": len(payload),
                         "sha256": sha(payload)}]}]}
        (self.backup / "export_manifest.json").write_bytes(canonical(manifest))

    def test_stage_review(self):
        report = stage(self.backup, "raw_atoms/test.bin", self.dest)
        self.assertFalse(report["compatibility_verified"])
        self.assertTrue(review(self.dest)["identical"])
        (self.dest / "working.sav").write_bytes(b"WSG edit")
        self.assertFalse(review(self.dest)["identical"])
        self.assertEqual(self.source.read_bytes(), b"WSG test")

    def test_unknown_format(self):
        self.fixture(b"unknown")
        with self.assertRaises(ValidationError):
            stage(self.backup, "raw_atoms/test.bin", self.dest)
        self.assertFalse(self.dest.exists())

    def test_existing_destination(self):
        stage(self.backup, "raw_atoms/test.bin", self.dest)
        with self.assertRaises(FileExistsError):
            stage(self.backup, "raw_atoms/test.bin", self.dest)

    def test_tampered_backup(self):
        self.source.write_bytes(b"WSG tampered")
        with self.assertRaises(ValidationError):
            stage(self.backup, "raw_atoms/test.bin", self.dest)

    def test_pristine_changed(self):
        stage(self.backup, "raw_atoms/test.bin", self.dest)
        (self.dest / "original.sav").write_bytes(b"WSG changed")
        with self.assertRaises(ValidationError):
            review(self.dest)

    def test_invalid_working(self):
        stage(self.backup, "raw_atoms/test.bin", self.dest)
        (self.dest / "working.sav").write_bytes(b"bad")
        self.assertFalse(review(self.dest)["ok"])

    def test_unreferenced(self):
        (self.backup / "raw_atoms" / "other.bin").write_bytes(b"WSG other")
        with self.assertRaises(ValidationError):
            stage(self.backup, "raw_atoms/other.bin", self.dest)
