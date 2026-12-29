from pathlib import Path
import unittest

from pandora_savelab.cloud import command_for
from pandora_savelab.offline import ValidationError


class CloudTests(unittest.TestCase):
    def test_scoped_discovery(self):
        self.assertEqual(command_for("list", probe=True)[-3:], ["--filter", "Borderlands", "--probe-storage"])

    def test_export_is_exact_id(self):
        cmd = command_for("export", title_id="123", out_dir=Path("new path"))
        self.assertEqual(cmd[-6:], ["export", "--title-id", "123", "--out-dir", "new path", "--no-reconstruct"])

    def test_invalid_id(self):
        with self.assertRaises(ValidationError):
            command_for("export", title_id="--all", out_dir=Path("test"))

    def test_no_upload(self):
        with self.assertRaises(ValidationError):
            command_for("upload")
