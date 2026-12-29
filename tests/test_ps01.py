import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from pandora_savelab.ps01 import check_pair


def fixture(root, content, title=123, name='private-name'):
    root.mkdir()
    (root/'raw_atoms').mkdir()
    path=root/'raw_atoms'/(name+'.bin')
    path.write_bytes(content)
    manifest={'version':1,'status':'exported','title_id':title,'title_name':'PRIVATE GAME',
              'blob_count':1,'atom_count':1,'unique_atom_bytes':len(content),
              'blobs':[{'atoms':[{'raw_relative_path':'raw_atoms/'+path.name,
                 'sha256':hashlib.sha256(content).hexdigest(),'size_bytes':len(content)}]}]}
    (root/'export_manifest.json').write_text(json.dumps(manifest))
    return path


def fake_response(engine,path,action):
    data=path.read_bytes()
    h=hashlib.sha256(data).hexdigest()
    common={'schemaVersion':1,'restorationVerified':False}
    if action=='inspect':
        return 0,{**common,'parser':'WillowTreeBLDEnhanced-headless-research',
                'platformConfirmed':False,'repairRequired':False,'sourceSha256':h,
                'character':{'name':'PRIVATE CHARACTER'},'weapons':[],'items':[],'bank':[]}
    return 0,{**common,'originalSha256':h,'serializedSha256':h,'originalBytes':len(data),
              'serializedBytes':len(data),'identical':True}


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.first,self.second=self.root/'a',self.root/'b'
        self.a=fixture(self.first,b'WSG sample 1')
        self.b=fixture(self.second,b'WSG sample 2')
        self.engine=self.root/'test.dll'

    def test_redacted_offline_report(self):
        with patch('pandora_savelab.ps01._response',side_effect=fake_response):
            r=check_pair(self.first,self.second,engine=self.engine)
        self.assertEqual(r['status'],'offline-evidence-collected')
        self.assertEqual(r['first']['roundtrip'],'byte-identical')
        self.assertTrue(r['payloadChangedBetweenExports'])
        self.assertTrue(r['second']['exportUnchanged'])
        for forbidden in ('PRIVATE','private-name','123',str(self.root),hashlib.sha256(self.a.read_bytes()).hexdigest()):
            self.assertNotIn(forbidden,json.dumps(r))
        self.assertFalse(r['consoleCompatibilityVerified'])
        self.assertFalse(r['restorationVerified'])
        self.assertEqual(self.a.read_bytes(),b'WSG sample 1')

    def test_no_engine_and_same_directory(self):
        self.assertEqual(check_pair(self.first,self.second)['status'],'engine-required')
        self.assertEqual(check_pair(self.first,self.first)['status'],'distinct-exports-required')

    def test_wrong_title_and_bad_requested_atom(self):
        m=self.second/'export_manifest.json'
        x=json.loads(m.read_text()); x['title_id']=321; m.write_text(json.dumps(x))
        self.assertEqual(check_pair(self.first,self.second)['status'],'different-title-metadata')
        x['title_id']=123;m.write_text(json.dumps(x))
        self.assertEqual(check_pair(self.first,self.second,atom_first='../bad')['status'],'raw-candidate-required')

    def test_tamper_and_invalid_engine_response(self):
        with patch('pandora_savelab.ps01._response',return_value=(0,{'schemaVersion':1})):
            r=check_pair(self.first,self.second,engine=self.engine)
        self.assertEqual(r['status'],'native-check-failed-or-unavailable')
        self.a.write_bytes(b'changed')
        self.assertEqual(check_pair(self.first,self.second)['status'],'integrity-or-selection-failed')

    def test_engine_drift_not_success(self):
        def drift(engine,path,action):
            code,result=fake_response(engine,path,action)
            if action=='roundtrip':
                result['serializedSha256']='0'*64;result['identical']=False
                code=1
            return code,result
        with patch('pandora_savelab.ps01._response',side_effect=drift):
            r=check_pair(self.first,self.second,engine=self.engine)
        self.assertEqual(r['status'],'native-check-failed-or-unavailable')
        self.assertEqual(r['first']['roundtrip'],'drift')
