"""Optional synthetic fixture smoke with the actual pinned upstream library.

Run from the separately installed BL3 venv. No game assets or real saves used.
"""
from pathlib import Path
import tempfile
import subprocess
import sys
import json
import hashlib

from bl3save.bl3save import BL3Save
from bl3save.bl3profile import BL3Profile
from bl3save import OakSave_pb2, OakProfile_pb2

ROOT = Path(__file__).resolve().parents[1]
WORKER = ROOT / 'src/pandora_savelab/bl3_worker.py'
sys.path.insert(0, str(ROOT / 'src'))
from pandora_savelab.editor_engine import EngineConfig, select_adapter


def make_fixture(kind, target):
    cls = BL3Save if kind == 'character' else BL3Profile
    ob = cls.__new__(cls)
    ob.sg_version = 2
    ob.pkg_version = 0
    ob.engine_major = 4
    ob.engine_minor = 0
    ob.engine_patch = 0
    ob.engine_build = 0
    ob.build_id = 'Synthetic'
    ob.fmt_version = 0
    ob.custom_format_data = []
    if kind == 'character':
        ob.sg_type = 'OakSaveGame'
        ob.save = OakSave_pb2.Character(preferred_character_name='Synthetic')
    else:
        ob.sg_type = 'BP_DefaultOakProfile_C'
        ob.prof = OakProfile_pb2.Profile()
    ob.save_to(str(target))


with tempfile.TemporaryDirectory() as d:
    for kind in ('character','profile'):
        path = Path(d)/f'{kind}.sav'
        make_fixture(kind, path)
        original = path.read_bytes()
        for action in ('inspect','roundtrip'):
            p = subprocess.run([sys.executable,'-I',str(WORKER),action,kind,str(path)],
                               capture_output=True,text=True,check=True)
            data = json.loads(p.stdout)
            assert data['documentKind'] == kind
            if action == 'roundtrip':
                assert data['identical'] is True
            assert original == path.read_bytes()
            print(f'{kind} {action}: passed')
        # Exercise the parent gateway, not only the isolated worker.
        adapter = select_adapter('GVAS hint', Path('unused.dll'),
                                 EngineConfig(bl3_python=Path(sys.executable)), 'bl3-'+kind)
        inspected = adapter.inspect(path, 'inspect')
        assert inspected['sourceSha256'] == hashlib.sha256(original).hexdigest()
        assert inspected['platformConfirmed'] is False
        view = adapter.project(inspected)
        expected = ['inventory'] if kind == 'character' else ['sharedBank','lostLoot']
        assert list(view['containers']) == expected
        assert not view['game']['capabilities']['writeLocal']
        assert adapter.inspect(path, 'roundtrip')['identical']
        wrong = 'profile' if kind == 'character' else 'character'
        for invalid_path, selected_kind in [(path, wrong)]:
            p = subprocess.run([sys.executable,'-I',str(WORKER),'inspect',selected_kind,str(invalid_path)],
                               capture_output=True,text=True,timeout=30)
            assert p.returncode == 2 and not p.stdout
        corrupt = Path(d)/'truncated.sav'
        corrupt.write_bytes(original[:-1])
        p = subprocess.run([sys.executable,'-I',str(WORKER),'inspect',kind,str(corrupt)],
                           capture_output=True,text=True,timeout=30)
        assert p.returncode == 2 and not p.stdout
        assert path.read_bytes() == original
        print(f'{kind} parent gateway and negative cases: passed')
