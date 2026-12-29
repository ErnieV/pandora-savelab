import http.client
from http.server import ThreadingHTTPServer
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import threading
import unittest

from pandora_savelab.armory import Armory
from pandora_savelab.offline import ValidationError
from pandora_savelab.ui import Workspace, handler


def opaque(game='bl1', **kw):
    return {'game':game, 'title':'Synthetic code', 'state':'opaque-unverified',
            'code':'  Example\ncode==  '} | kw


class ArmoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.path = self.root/'armory.sqlite3'
        self.armory = Armory(self.path)

    def test_persistence_search_metadata_and_delete(self):
        a = self.armory.create(opaque(tags=['Hybrid'],favorite=True,category='Rifle'))
        self.armory.create(opaque('bl2'))
        restarted = Armory(self.path)
        self.assertEqual(restarted.search({'game':'bl1','tag':'hybrid','favorite':True,'category':'rifle'})[0], a)
        self.assertEqual(restarted.search({'game':'bl3'}), [])
        changed = restarted.update(a['id'],{'title':'New name','notes':'Private','tags':['Test']})
        self.assertEqual(changed['code'], opaque()['code'])
        self.assertEqual(restarted.search({'query':'private'})[0]['title'], 'New name')
        self.assertEqual(restarted.search({'tag':'Hybrid'}), [])
        with self.assertRaises(ValidationError):
            restarted.update(a['id'], {'code':'replacement'})
        restarted.delete(a['id'])
        self.assertEqual(len(restarted.search()),1)
        if os.name != 'nt':
            self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)
        with sqlite3.connect(self.path) as db:
            self.assertEqual(db.execute('SELECT count(*) FROM tags').fetchone()[0],0)

    def test_recipe_namespaces(self):
        valid = dict(game='bl1',title='Synthetic reference',state='reference',recipeId='nemesis-invader')
        self.assertEqual(self.armory.create(valid)['state'],'reference')
        with self.assertRaises(ValidationError):
            self.armory.create(valid | {'game':'bl2'})
        with self.assertRaises(ValidationError):
            self.armory.create(valid | {'code':'bogus'})

    def test_atomic_import_preview_and_duplicate_policy(self):
        self.armory.create(opaque())
        bundle = self.armory.export()
        self.assertEqual(bundle['entries'][0]['code'],opaque()['code'])
        self.assertFalse(self.armory.import_bundle(bundle)['imported'])
        self.assertEqual(len(self.armory.search()),1)
        bad = {'schemaVersion':1,'entries':[opaque(),opaque(state='verified-local')]}
        with self.assertRaises(ValidationError):
            self.armory.import_bundle(bad,True)
        self.assertEqual(len(self.armory.search()),1)
        self.assertTrue(self.armory.import_bundle(bundle,True)['imported'])
        entries = self.armory.search()
        self.assertEqual(len(entries),2)
        self.assertNotEqual(entries[0]['id'],entries[1]['id'])
        for bad in [bundle | {'schemaVersion':True}, bundle | {'schemaVersion':2},
                    {'schemaVersion':1,'entries':[opaque(code='x'*4097)]}]:
            with self.assertRaises(ValidationError):
                self.armory.import_bundle(bad,True)

    def test_wrong_schema_and_symlink(self):
        with sqlite3.connect(self.path) as db:
            db.execute('PRAGMA user_version=9')
        with self.assertRaises(ValidationError):
            self.armory.search()
        if os.name != 'nt':
            link = self.root/'linked.sqlite3'
            link.symlink_to(self.path)
            with self.assertRaises(ValidationError):
                Armory(link).search()

    def test_http_local_token_and_no_save_mutation(self):
        workspace = Workspace(self.root/'private', self.root/'engine.dll')
        save_id = workspace.import_save('synthetic.sav',b'WSG synthetic')
        path = workspace.entry(save_id)[0]
        catalog = workspace.root/'catalog.sqlite3'
        catalog.write_bytes(b'untouched catalog fixture')
        server = ThreadingHTTPServer(('127.0.0.1',0),handler(workspace,'test-token'))
        threading.Thread(target=server.serve_forever,daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        conn = http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=5)
        self.addCleanup(conn.close)
        def request(route,body=None,token=True):
            headers = {'X-Pandora-Token':'test-token'} if token else {}
            conn.request('GET' if body is None else 'POST','/api/armory'+route,
                         None if body is None else json.dumps(body),headers)
            res = conn.getresponse()
            return res.status,json.loads(res.read())
        self.assertEqual(request('',token=False)[0],403)
        self.assertEqual(request('/entries',opaque(),False)[0],403)
        status,e = request('/entries',opaque())
        self.assertEqual(status,200)
        self.assertEqual(request('/search',{'game':'bl1'})[1]['entries'][0]['id'],e['id'])
        bundle = request('/export')[1]
        self.assertFalse(request('/import',{'bundle':bundle})[1]['imported'])
        self.assertTrue(request('/import',{'bundle':bundle,'confirm':True})[1]['imported'])
        self.assertEqual(request('/delete',{'id':e['id']})[0],400)
        self.assertEqual(request('/delete',{'id':e['id'],'confirm':True})[0],200)
        self.assertEqual(path.read_bytes(),b'WSG synthetic')
        self.assertEqual(catalog.read_bytes(),b'untouched catalog fixture')
        self.assertEqual(list((workspace.root/'drafts').iterdir()),[])
