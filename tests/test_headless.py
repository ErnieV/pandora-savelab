import tempfile
from pathlib import Path
import unittest

from pandora_savelab.headless import command_for
from pandora_savelab.offline import ValidationError


class HeadlessTests(unittest.TestCase):
    def test_commands(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            engine, save = root / "WillowTree.Headless.dll", root / "sample.sav"
            engine.touch()
            save.touch()
            for action in ("inspect", "roundtrip"):
                self.assertEqual(command_for(action, save, engine),
                                 ["dotnet", str(engine.resolve()), action, str(save.resolve())])
            with self.assertRaises(ValidationError):
                command_for("upload", save, engine)

    def test_missing_engine(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            with self.assertRaises(ValidationError):
                command_for("inspect", root / "save.sav", root / "missing.dll")
