import hashlib
import json
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from pandora_savelab.bl3_worker import PIN, TYPES, preflight, project_document
from pandora_savelab.editor_engine import EngineConfig, select_adapter, GIBBED_PIN, TPS_PIN
from pandora_savelab.editor_model import normalize_external
from pandora_savelab.offline import ValidationError, signature


def gvas(kind, payload=b'synthetic'):
    def string(value):
        raw = value.encode() + b'\0'
        return struct.pack('<I', len(raw)) + raw
    return (b'GVAS' + bytes(18) + string('synthetic-build') + bytes(8)
            + string(TYPES[kind]) + struct.pack('<I', len(payload)) + payload)


class NativeEngineTests(unittest.TestCase):
    def test_bl3_header_discriminates_document_kind(self):
        for kind in TYPES:
            preflight(gvas(kind), kind)
        for data, kind in [(gvas('profile'), 'character'), (gvas('character')[:-1], 'character'),
                           (b'GVAS'+bytes(20), 'character'), (b'nope', 'profile')]:
            with self.assertRaises(ValueError):
                preflight(data, kind)

    def test_bl3_header_rejects_excessive_count(self):
        data = bytearray(gvas('character'))
        # Replace custom-version count directly after synthetic build ID and format version.
        offset = 4+18+4+len('synthetic-build')+1+4
        data[offset:offset+4] = struct.pack('<I', 100000)
        with self.assertRaises(ValueError):
            preflight(data, 'character')

    def test_native_selection_explicit_and_no_wrapper_guess(self):
        self.assertIsNone(select_adapter('GVAS hint', Path('unused')))
        with self.assertRaises(ValidationError):
            select_adapter('unknown', Path('unused'), format_id='bl3-character')
        with self.assertRaises(ValidationError):
            select_adapter('possible Xbox 360 package', Path('unused'), format_id='bl2-x360')
        self.assertEqual(select_adapter('unknown', Path('unused'), format_id='bl2-pc').revision, GIBBED_PIN)

    def test_bl3_mixed_inventory_and_separate_profile(self):
        class Character:
            get_char_name = lambda self: 'Synthetic character'
            get_class = lambda self, eng: 'Synthetic class'
            get_level = lambda self: 7
            get_xp = lambda self: 123
            get_money = lambda self: 500
            get_eridium = lambda self: 3
            get_items = lambda self: []
        class Profile:
            get_golden_keys = lambda self: 3
            get_diamond_keys = lambda self: 1
            get_bank_items = lambda self: []
            get_lostloot_items = lambda self: []
        for obj, kind, containers in [(Character(), 'character', ['inventory']),
                                      (Profile(), 'profile', ['sharedBank','lostLoot'])]:
            native = project_document(obj, kind) | {'schemaVersion': 1, 'documentKind': kind}
            view = normalize_external(native, 'bl3')
            self.assertEqual(view['game']['containers'], containers)
            self.assertTrue(view['game']['capabilities']['inspect'])
            self.assertFalse(view['game']['capabilities']['draft'])
            self.assertFalse(view['game']['capabilities']['writeLocal'])

    def test_bl2_native_indices_are_collection_scoped(self):
        records = [{'nativeCollection': n,'nativeIndex': 0,'name': n} for n in ('WeaponData','PackedWeaponData')]
        native = {'schemaVersion': 1,'documentKind':'character',
                  'containers': {'weapons':records,'items':[],'bank':[]}}
        view = normalize_external(native,'bl2')
        self.assertEqual([r['ref']['nativeCollection'] for r in view['containers']['weapons']],
                         ['WeaponData','PackedWeaponData'])
        native['containers']['weapons'].append(records[0])
        with self.assertRaises(ValidationError):
            normalize_external(native,'bl2')

    def test_worker_command_and_identity_validation(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            python = root / 'venv-python'
            python.touch()
            save = root / 'synthetic.sav'
            save.write_bytes(gvas('character'))
            adapter = select_adapter(signature(b'GVAS'), root/'unused.dll',EngineConfig(bl3_python=python), 'bl3-character')
            self.assertEqual(adapter.command(save,'inspect')[:2], [str(python),'-I'])
            sha = hashlib.sha256(save.read_bytes()).hexdigest()
            native = {'schemaVersion':1,'engine':'bl3-cli','engineRevision':PIN,'documentKind':'character',
                      'sourceSha256':sha,'platformConfirmed':False,'containers':{'inventory':[]}}
            with patch('pandora_savelab.editor_engine.subprocess.run') as run:
                run.return_value = subprocess.CompletedProcess([],0,json.dumps(native),'')
                self.assertEqual(adapter.inspect(save,'inspect'), native)
                native['engineRevision'] = 'wrong'
                run.return_value.stdout = json.dumps(native)
                with self.assertRaises(ValidationError):
                    adapter.inspect(save,'inspect')
                native['engineRevision'] = PIN
                native.update(identical=True, serializedSha256='wrong')
                run.return_value.stdout = json.dumps(native)
                with self.assertRaises(ValidationError):
                    adapter.inspect(save,'roundtrip')

    def test_configuration_not_a_claim_of_compatibility(self):
        adapter = select_adapter('GVAS hint',Path('unused'),format_id='bl3-profile')
        with self.assertRaises(ValidationError):
            adapter.command(Path('test.sav'),'inspect')


    def test_tps_separate_namespace_and_libraries(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            engine = root/'bridge.dll'
            engine.touch()
            bl2, tps = root/'bl2', root/'tps'
            bl2.mkdir()
            tps.mkdir()
            (bl2/'Gibbed.Borderlands2.FileFormats.dll').touch()
            (tps/'Gibbed.BorderlandsOz.FileFormats.dll').touch()
            path = root/'synthetic.sav'
            path.write_bytes(b'synthetic raw payload')
            config = EngineConfig(gibbed_engine=engine, gibbed_libraries=bl2, tps_libraries=tps)
            a = select_adapter('unknown', engine, config, 'tps-pc')
            self.assertEqual(a.revision,TPS_PIN)
            self.assertEqual(a.contract_identity().game,'tps')
            self.assertEqual(a.command(path,'inspect'),['dotnet',str(engine.resolve()),'tps','inspect','PC',str(path.resolve()),str(tps.resolve())])
            b = select_adapter('unknown',engine,config,'bl2-pc')
            self.assertEqual(b.command(path,'inspect')[2:4],['inspect','PC'])
            c = select_adapter('unknown',engine,config,'tps-x360')
            self.assertEqual(c.command(path,'roundtrip')[2:5],['tps','roundtrip','X360'])
            self.assertFalse(EngineConfig(gibbed_engine=engine,gibbed_libraries=bl2,tps_libraries=bl2).available()['tps'])
            with self.assertRaises(ValidationError):
                select_adapter('possible Xbox 360 package',engine,config,'tps-x360')
            sha = hashlib.sha256(path.read_bytes()).hexdigest()
            native = dict(schemaVersion=1,engine='gibbed-tps',engineRevision=TPS_PIN,
                          documentKind='character',sourceSha256=sha,platformConfirmed=False,
                          selectedPlatform='PC',containers={'weapons':[
                              {'nativeCollection':'PackedWeaponData','nativeIndex':0,'name':'Opaque'}],
                              'items':[],'bank':[]})
            with patch('pandora_savelab.editor_engine.subprocess.run') as run:
                run.return_value = subprocess.CompletedProcess([],0,json.dumps(native),'')
                view = a.project(a.inspect(path,'inspect'))
                self.assertEqual(view['game']['id'],'tps')
                self.assertFalse(view['game']['capabilities']['writeLocal'])
                self.assertFalse(view['game']['capabilities']['draft'])
                with self.assertRaises(ValidationError):
                    b.inspect(path,'inspect')
                with self.assertRaises(ValidationError):
                    c.inspect(path,'inspect')
                self.assertEqual(path.read_bytes(),b'synthetic raw payload')
