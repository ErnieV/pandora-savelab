import hashlib
import http.client
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import sqlite3
import subprocess
import tempfile
import threading
import unittest
from unittest.mock import patch

from pandora_savelab.editor_engine import WILLOWTREE_PIN
from pandora_savelab.gear_exchange import check_code, exchange
from pandora_savelab.local_catalog import SCHEMA, DB_NAME
from pandora_savelab.offline import ValidationError
from pandora_savelab.ui import Workspace, handler

FMT = 'willowtree-bl1-text-v4'
PARTS = ['Synthetic.Exact', 'Synthetic.Symbolic', 'Synthetic.OtherEdition',
         'Synthetic.OtherGame', 'synthetic.exact', '', 'None', *['Synthetic.Unknown']*7]
VALUES = [7, -2, 0, 12]
TEXT = '\r\n'.join(PARTS + list(map(str, VALUES))) + '\r\n'


def envelope(**changes):
    return dict(schemaVersion=1, game='bl1', engine='willowtree-headless',
                upstreamRevision=WILLOWTREE_PIN, format=FMT, kind='weapon',
                parts=PARTS, values=VALUES, canonicalCode=TEXT, canonicalRoundtrip=True,
                compatibilityVerified=False, nativeItemVerified=False, executable=False) | changes


def populate(path):
    with sqlite3.connect(path) as db:
        db.executescript(SCHEMA)
        for sid, game, edition in [(1,'bl1','Edition A'), (2,'bl1','Edition B'), (3,'bl2','Edition A')]:
            db.execute('INSERT INTO sources VALUES (?,?,?,?,?,?,?)',
                       (sid,'localized-csv',game,edition,'en','Synthetic source','a'*64))
        for sid, ref, native in [(1,'Synthetic.Exact',1),(1,'Synthetic.Symbolic',0),
                                 (2,'Synthetic.OtherEdition',1),(3,'Synthetic.OtherGame',1)]:
            db.execute('INSERT INTO records VALUES (?,?,?,?,?,?,?,?)',
                       (sid,'part',ref,native,'Synthetic name',None,None,'{}'))


class ExchangeTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.engine = self.root/'dummy.dll'
        self.engine.touch()
        self.mock = patch('pandora_savelab.gear_exchange.subprocess.run').start()
        self.addCleanup(patch.stopall)
        self.reply(envelope())

    def reply(self, body, code=0):
        self.mock.return_value = subprocess.CompletedProcess([],code,json.dumps(body).encode(),b'')

    def test_gateway_decode_encode_and_source_matching(self):
        self.assertEqual(exchange(self.engine,'decode',FMT,'weapon',TEXT)['values'],VALUES)
        self.assertEqual(self.mock.call_args.kwargs['input'],TEXT.encode())
        self.assertEqual(exchange(self.engine,'encode',FMT,'weapon',{'parts':PARTS,'values':VALUES})['canonicalCode'],TEXT)
        with self.assertRaises(ValidationError):
            exchange(self.engine,'decode',FMT,'weapon',TEXT.replace('Synthetic.Exact','Wrong'))
        with self.assertRaises(ValidationError):
            exchange(self.engine,'encode',FMT,'weapon',{'parts':PARTS,'values':[True,-2,0,12]})
        for change in ({'game':'bl2'}, {'nativeItemVerified':True}, {'schemaVersion':True},
                       {'format':'willowtree-bl1-text-v6'}, {'canonicalCode':'wrong'}, {'upstreamRevision':'unknown'}):
            self.reply(envelope(**change))
            with self.assertRaises(ValidationError):
                exchange(self.engine,'decode',FMT,'weapon',TEXT)
        self.reply(envelope(),2)
        with self.assertRaises(ValidationError):
            exchange(self.engine,'decode',FMT,'weapon',TEXT)

    def test_exact_lookup_and_no_false_validity(self):
        path = self.root/DB_NAME
        populate(path)
        before = hashlib.sha256(path.read_bytes()).hexdigest()
        result = check_code(self.root,self.engine,FMT,'weapon',TEXT,'Edition A')
        self.assertEqual(result['slots'][0]['status'],'matched-local-reference')
        self.assertEqual(result['slots'][0]['sources'][0]['sourceSha256'],'a'*64)
        self.assertEqual([x['status'] for x in result['slots'][1:5]],['unresolved-exact-reference']*4)
        self.assertEqual(result['slots'][5]['status'],'empty-slot-unverified')
        self.assertEqual(result['slots'][6]['status'],'empty-slot-unverified')
        self.assertFalse(result['validation']['eligibleForInsertion'])
        self.assertEqual(result['validation']['status'],'unknown')
        self.assertFalse(result['editionVerified'])
        self.assertFalse(result['executable'])
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),before)
        self.assertEqual(check_code(self.root,self.engine,FMT,'weapon',TEXT)['slots'][0]['status'],'edition-not-selected')

    def test_even_all_matches_not_native_validation(self):
        path = self.root/DB_NAME
        populate(path)
        parts = ['Synthetic.Exact']*14
        text = '\r\n'.join(parts+list(map(str,VALUES)))+'\r\n'
        self.reply(envelope(parts=parts,canonicalCode=text))
        r = check_code(self.root,self.engine,FMT,'weapon',text,'Edition A')
        self.assertEqual(r['referenceCounts'],{'matched-local-reference':14})
        self.assertFalse(r['validation']['eligibleForInsertion'])
        self.assertFalse(any(s['slotRuleVerified'] for s in r['slots']))

    def test_missing_catalog_and_namespace(self):
        r = check_code(self.root,self.engine,FMT,'weapon',TEXT,'Edition A')
        self.assertEqual(r['slots'][0]['status'],'catalog-unavailable')
        self.assertFalse((self.root/DB_NAME).exists())
        with self.assertRaises(ValidationError):
            check_code(self.root,self.engine,'bl3','weapon',TEXT,'Edition A')

    def test_loopback_endpoint_and_original_untouched(self):
        workspace = Workspace(self.root/'private',self.engine)
        key = workspace.import_save('synthetic.sav',b'WSG synthetic')
        server = ThreadingHTTPServer(('127.0.0.1',0),handler(workspace,'test-token'))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        conn = http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=5)
        self.addCleanup(conn.close)
        body = dict(game='bl1',format=FMT,kind='weapon',code=TEXT,edition='Edition A')
        def post(data,token):
            conn.request('POST','/api/gear/check',json.dumps(data),{'X-Pandora-Token':token})
            res = conn.getresponse()
            return res.status,json.loads(res.read())
        self.assertEqual(post(body,'wrong')[0],403)
        self.assertEqual(post(body | {'game':'bl3'},'test-token')[0],400)
        status,result = post(body,'test-token')
        self.assertEqual(status,200)
        self.assertFalse(result['executable'])
        self.assertEqual(workspace.entry(key)[0].read_bytes(),b'WSG synthetic')
        self.assertEqual(list((workspace.root/'drafts').iterdir()),[])
