import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from pandora_savelab.editor_engine import WillowTreeAdapter, WILLOWTREE_PIN, GIBBED_PIN
from pandora_savelab.gear_contract import (
    CapabilitySet, DocumentRef, EngineIdentity, NativeItemRef, inspection_contract,
)
from pandora_savelab.offline import ValidationError
from pandora_savelab.ui import Workspace

SHA = 'a' * 64
KEY = 'b' * 32


class GearContractTests(unittest.TestCase):
    def identity(self):
        return EngineIdentity('bl1', 'bl1-wsg', 'character', 'willowtree-headless', WILLOWTREE_PIN)

    def test_all_new_capabilities_default_off_and_cannot_be_enabled(self):
        caps = CapabilitySet()
        self.assertFalse(caps.inspect)
        self.assertFalse(caps.add)
        for flag in ('code_decode', 'code_encode', 'resolve', 'validate', 'add', 'duplicate',
                     'delete', 'move', 'level_sync', 'equipped_state', 'write_local', 'write_cloud',
                     'restore', 'console_verified'):
            self.assertFalse(getattr(caps, flag))
            with self.assertRaises(ValidationError):
                CapabilitySet(**{flag: True})
        self.assertTrue(CapabilitySet.for_inspection(self.identity()).draft)
        self.assertFalse(CapabilitySet.for_inspection(self.identity()).write_local)

    def test_namespace_and_document_identity(self):
        with self.assertRaises(ValidationError):
            EngineIdentity('bl2', 'bl2-pc', 'profile', 'gibbed-bl2', GIBBED_PIN)
        with self.assertRaises(ValidationError):
            EngineIdentity('bl1', 'bl1-wsg', 'character', 'willowtree-headless', WILLOWTREE_PIN,
                           platform_confirmed=True)
        doc = DocumentRef(KEY, SHA, self.identity())
        doc.require_current(SHA)
        with self.assertRaises(ValidationError):
            doc.require_current('c'*64)
        with self.assertRaises(ValidationError):
            DocumentRef('../path', SHA, self.identity())
        with self.assertRaises(ValidationError):
            NativeItemRef(doc, 'sharedBank', 'bank', 0)
        with self.assertRaises(ValidationError):
            NativeItemRef(doc, 'bank', 'bank', True)
        with self.assertRaises(ValidationError):
            NativeItemRef(doc, 'bank', 'bank', 0, SHA)

    def test_projection_duplicate_across_containers_and_mixed_document(self):
        doc = {'document':'character','container':'weapons','nativeCollection':'same','nativeIndex':0}
        view = {'preview':False, 'sourceSha256':SHA,'documentKind':'character',
                'game':{'id':'bl1'},'containers':{'weapons':[{'ref':doc}], 'items':[], 'bank':[]}}
        contract = inspection_contract(self.identity(), KEY, SHA, view)
        self.assertEqual(contract['items'][0]['native_collection'], 'same')
        self.assertIsNone(contract['items'][0]['native_fingerprint'])
        view['containers']['bank'].append({'ref':dict(doc, container='bank')})
        with self.assertRaises(ValidationError):
            inspection_contract(self.identity(), KEY, SHA, view)
        view['containers']['bank'].clear()
        doc['document'] = 'profile'
        with self.assertRaises(ValidationError):
            inspection_contract(self.identity(), KEY, SHA, view)

    def test_willowtree_gateway_and_workspace_contract(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            engine = root/'engine.dll'
            engine.touch()
            workspace = Workspace(root/'private', engine)
            key = workspace.import_save('synthetic.sav', b'WSG synthetic')
            path = workspace.entry(key)[0]
            sha = hashlib.sha256(path.read_bytes()).hexdigest()
            native = {'schemaVersion':1, 'parser':'WillowTreeBLDEnhanced-headless-research',
                      'platformConfirmed':False,'restorationVerified':False,
                      'sourceSha256':sha, 'character':{},'weapons':[], 'items':[], 'bank':[]}
            with patch('pandora_savelab.editor_engine.subprocess.run') as run:
                run.return_value = subprocess.CompletedProcess([],0,json.dumps(native),'')
                result = workspace.inspect(key)
                contract = result['view']['contract']
                self.assertEqual(contract['document']['source_sha256'],sha)
                self.assertEqual(contract['document']['workspace_id'],key)
                self.assertFalse(contract['capabilities']['write_cloud'])
                native['sourceSha256'] = SHA
                run.return_value.stdout = json.dumps(native)
                self.assertIsNone(workspace.inspect(key)['view'])
                roundtrip = {'schemaVersion':1,'originalSha256':sha,'originalBytes':path.stat().st_size,
                             'serializedSha256':sha,'identical':True,'restorationVerified':False}
                run.return_value.stdout = json.dumps(roundtrip)
                self.assertTrue(WillowTreeAdapter(engine).inspect(path,'roundtrip')['identical'])
                roundtrip['serializedSha256'] = 'invalid'
                run.return_value.stdout = json.dumps(roundtrip)
                with self.assertRaises(ValidationError):
                    WillowTreeAdapter(engine).inspect(path,'roundtrip')
