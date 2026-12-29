import http.client
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch

from pandora_savelab.ui import Workspace, handler
from pandora_savelab.ui_cloud import avatar_url


class WorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.workspace = Workspace(self.root / 'private', self.root / 'engine.dll')

    def test_import_preserves_original(self):
        key = self.workspace.import_save('../test.sav', b'WSG synthetic')
        entry = self.workspace.library()[0]
        self.assertEqual(entry['name'], 'test.sav')
        self.assertEqual(entry['id'], key)
        p, *_ = self.workspace.entry(key)
        self.assertEqual(p.read_bytes(), b'WSG synthetic')
        self.assertIsNone(self.workspace.inspect(key)['parsed'])

    def test_draft_does_not_change_original(self):
        key = self.workspace.import_save('synthetic.sav', b'WSG synthetic')
        with patch.object(self.workspace, 'inspect', return_value={'parsed': {'weapons': [{'level': 12, 'quality': 3}]}}):
            r = self.workspace.draft(key, {'kind': 'weapons', 'index': 0, 'fields': {'level': 15}})
        self.assertEqual(r['state'], 'draft-only')
        self.assertEqual(r['before']['level'], 12)
        self.assertEqual(self.workspace.entry(key)[0].read_bytes(), b'WSG synthetic')
        self.assertEqual(len(list((self.workspace.root / 'drafts').glob('*.json'))), 1)

    def test_loopback_token_and_import(self):
        server = ThreadingHTTPServer(('127.0.0.1', 0), handler(self.workspace, 'token-test'))
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        conn = http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=5)
        self.addCleanup(conn.close)
        conn.request('GET', '/')
        response = conn.getresponse()
        self.assertEqual(response.status, 200)
        self.assertIn(b'token-test', response.read())
        conn.request('GET', '/api/library')
        response = conn.getresponse()
        self.assertEqual(response.status, 403)
        response.read()
        conn.request('GET', '/api/recipes')
        response = conn.getresponse()
        self.assertEqual(response.status, 403)
        response.read()
        conn.request('GET', '/api/recipes', headers={'X-Pandora-Token': 'token-test'})
        response = conn.getresponse()
        self.assertEqual(response.status, 200)
        catalog = json.loads(response.read())
        self.assertTrue(any(r['id'] == 'nemesis-invader' for r in catalog['entries']))
        conn.request('GET', '/api/editor-catalog', headers={'X-Pandora-Token': 'token-test'})
        response = conn.getresponse()
        self.assertEqual(response.status, 200)
        self.assertEqual(len(json.loads(response.read())['games']), 4)
        conn.request('POST', '/api/preview', json.dumps({'game': 'bl3'}), {'X-Pandora-Token': 'token-test'})
        response = conn.getresponse()
        self.assertEqual(response.status, 200)
        self.assertFalse(json.loads(response.read())['game']['capabilities']['draft'])
        conn.request('POST', '/api/preview', json.dumps({'game': 'invalid'}), {'X-Pandora-Token': 'token-test'})
        response = conn.getresponse()
        self.assertEqual(response.status, 400)
        response.read()
        conn.request('POST', '/api/import', b'WSG test', {'X-Pandora-Token': 'token-test', 'X-File-Name': 'sample.sav'})
        response = conn.getresponse()
        self.assertEqual(response.status, 200)
        key = json.loads(response.read())['id']
        conn.request('GET', '/api/library', headers={'X-Pandora-Token': 'token-test'})
        response = conn.getresponse()
        self.assertEqual(response.status, 200)
        self.assertEqual(json.loads(response.read())['saves'][0]['id'], key)

    def test_avatar_allowlist(self):
        self.assertEqual(avatar_url('https://images-eds.xboxlive.com/image?a=1'), 'https://images-eds.xboxlive.com/image?a=1')
        self.assertIsNone(avatar_url('https://images-eds.xboxlive.com.other.invalid/x'))
        self.assertIsNone(avatar_url('http://images-eds.xboxlive.com/x'))
