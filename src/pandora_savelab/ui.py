"""Local-only SaveLab workspace with a loopback UI, no cloud writes."""
import argparse
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files
import json
import sqlite3
from pathlib import Path
import re
import secrets
import subprocess
import uuid
import webbrowser
from datetime import datetime, timezone

from . import ui_cloud
from .editor_engine import select_adapter, EngineConfig
from .editor_model import editor_catalog, preview_model
from .gear_contract import inspection_contract
from .armory import Armory, MAX_BUNDLE
from .gear_exchange import check_code
from .local_catalog import part_texts
from .weapon_cards import catalog as recipe_catalog, recipe_card, local_card_texts, attach_part_texts
from .offline import inspect_file, verify_export, atom_path, ValidationError, hash_file

MAX_SAVE = 16 * 1024 * 1024


class Workspace:
    def __init__(self, root: Path, engine: Path, config: EngineConfig | None = None):
        self.root = root.expanduser().resolve()
        self.root.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.engine = engine.expanduser().resolve()
        self.config = config or EngineConfig()
        self.armory = Armory(self.root / "armory.sqlite3")
        for name in ('local', 'exports', 'drafts'):
            self.root.joinpath(name).mkdir(mode=0o700, exist_ok=True)

    def entries(self):
        result = {}
        for p in self.root.glob('local/*/original.sav'):
            if p.is_symlink() or p.parent.is_symlink(): continue
            try:
                name = (p.parent / 'name.txt').read_text()[:100]
                result[p.parent.name] = (p, name, None, 'Local import')
            except OSError:
                continue
        for m in self.root.glob('exports/*/*/export_manifest.json'):
            if any(p.is_symlink() for p in (m, m.parent, m.parent.parent)): continue
            try:
                if m.stat().st_size > MAX_SAVE: continue
                data = json.loads(m.read_text())
                if data.get('status') != 'exported': continue
                for blob in data.get('blobs', []):
                    for atom in blob.get('atoms', []):
                        p = atom_path(m.parent, atom.get('raw_relative_path'))
                        key = hashlib.sha256(str(p.relative_to(self.root)).encode()).hexdigest()[:32]
                        result[key] = (p, atom.get('atom_name') or 'Cloud payload', m.parent, data.get('title_name') or 'Cloud backup')
            except (OSError, ValueError, TypeError, KeyError, AttributeError):
                continue
        return result

    def library(self):
        result = []
        for key, (p, name, backup, source) in self.entries().items():
            try:
                st = p.stat()
                result.append({'id': key, 'name': str(name)[:100], 'source': str(source)[:100], 'kind': 'cloud' if backup else 'local', 'bytes': st.st_size, 'time': datetime.fromtimestamp(st.st_mtime, timezone.utc).isoformat()})
            except OSError: continue
        return sorted(result, key=lambda x: x['time'], reverse=True)

    def entry(self, key):
        data = self.entries().get(key)
        if not data: raise ValidationError('Save not found in this workspace.')
        p, name, backup, source = data
        if not p.resolve().is_relative_to(self.root): raise ValidationError('Invalid workspace path.')
        if backup and not verify_export(backup)['ok']: raise ValidationError('Cloud backup integrity check failed.')
        return p, name, backup, source

    def import_save(self, name, data):
        if not data or len(data) > MAX_SAVE: raise ValidationError('Choose a save file up to 16 MiB.')
        key = uuid.uuid4().hex
        dest = self.root / 'local' / key
        dest.mkdir(mode=0o700)
        name = Path(name.replace('\\', '/')).name[:100] or 'Savegame'
        (dest / 'name.txt').write_text(name, encoding='utf-8')
        p = dest / 'original.sav'
        with p.open('xb') as f: f.write(data)
        p.chmod(0o600)
        return key

    def inspect(self, key, action='inspect', format_id='auto'):
        p, _, backup, _ = self.entry(key)
        info = inspect_file(p)
        response = {'info': info, 'verifiedBackup': bool(backup), 'parsed': None, 'view': None, 'note': None}
        adapter = select_adapter(info['signature_hint'], self.engine, self.config, format_id)
        if adapter is None:
            response['note'] = 'No automatic parser selected. For BL2 or BL3, explicitly choose the known native format and configure its engine.'
            return response
        try:
            native = adapter.inspect(p, action)
            if action == 'inspect':
                view = adapter.project(native)
                view['contract'] = inspection_contract(adapter.contract_identity(), key, hash_file(p)[0], view)
                response['view'] = view
                imported = {}
                try:
                    imported = part_texts(self.root, response['view'])
                except (ValueError, OSError, sqlite3.Error):
                    response['note'] = 'Private catalog could not be loaded. Native inspection is unaffected.'
                try:
                    _, manual = local_card_texts(self.root, recipe_catalog()['entries'])
                    imported.update(manual)
                except (ValueError, OSError):
                    response['note'] = 'Private card text file could not be loaded. Native inspection is unaffected.'
                attach_part_texts(response['view'], imported)
            response['parsed'] = native
        except ValidationError as exc:
            response['note'] = str(exc)
        except (OSError, ValueError, subprocess.TimeoutExpired):
            response['note'] = 'Backend unavailable, timed out or rejected this format. See engine setup.'
        return response

    def draft(self, key, body):
        p, _, _, _ = self.entry(key)
        result = self.inspect(key)['parsed']
        if not result: raise ValidationError('Parse the save successfully before planning an edit.')
        kind = body.get('kind')
        index = body.get('index')
        if kind not in ('weapons', 'items', 'bank') or type(index) is not int or not 0 <= index < len(result.get(kind, [])):
            raise ValidationError('Select a valid inventory record.')
        fields = body.get('fields')
        if not isinstance(fields, dict) or not fields or set(fields) - {'level', 'quality'} or any(type(v) is not int or not 0 <= v <= 32767 for v in fields.values()):
            raise ValidationError('Draft level/quality must be nonnegative integers within 16-bit bounds.')
        original = result[kind][index]
        draft = {'schemaVersion': 1, 'state': 'draft-only', 'sourceSha256': hash_file(p)[0], 'kind': kind, 'index': index, 'before': {k: original.get(k) for k in fields}, 'proposed': fields}
        target = self.root / 'drafts' / (uuid.uuid4().hex + '.json')
        with target.open('x') as f: json.dump(draft, f, indent=2)
        target.chmod(0o600)
        return draft


    def recipe_plan(self, key, body):
        """Research intent only: never convert symbolic recipe names to IDs."""
        p, _, _, _ = self.entry(key)
        view = self.inspect(key, format_id=body.get('format', 'auto'))['view']
        if not view or view.get('preview') or view.get('documentKind') != 'character':
            raise ValidationError('Open a parsed character save before planning an addition.')
        recipe = next((r for r in recipe_catalog()['entries'] if r['id'] == body.get('recipeId')), None)
        if not recipe or recipe['game'] != view['game']['id'] or recipe['status'] not in ('reference', 'documented'):
            raise ValidationError('Recipe is not a same-game documented reference.')
        level = body.get('level')
        if type(level) is not int or not 1 <= level <= 32767:
            raise ValidationError('Choose a positive desired level; actual game limits are not yet validated.')
        digest = hash_file(p)[0]
        if view.get('sourceSha256') != digest:
            raise ValidationError('Original changed or source hash was not verified.')
        intent = {'schemaVersion': 1, 'state': 'unresolved-recipe-intent', 'game': recipe['game'],
                  'sourceSha256': digest, 'formatSelection': body.get('format', 'auto'),
                  'recipeId': recipe['id'], 'name': recipe['name'], 'desiredLevel': level,
                  'destination': 'backpack', 'sources': recipe['sources'],
                  'executable': False, 'compatibilityVerified': False}
        target = self.root / 'drafts' / (uuid.uuid4().hex + '.json')
        with target.open('x') as f: json.dump(intent, f, indent=2)
        target.chmod(0o600)
        return intent


def handler(workspace, token):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_): pass
        def allowed_host(self):
            return self.headers.get('Host') == f'127.0.0.1:{self.server.server_port}'
        def send(self, code, payload, content_type='application/json'):
            if not isinstance(payload, bytes): payload = json.dumps(payload).encode()
            self.send_response(code)
            self.send_header('Content-Type', content_type)
            self.send_header('Content-Length', str(len(payload)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Referrer-Policy', 'no-referrer')
            self.send_header('Content-Security-Policy', "default-src 'self'; img-src 'self' https://*.xboxlive.com https://*.xbox.com; script-src 'self'; style-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; connect-src 'self'")
            self.end_headers(); self.wfile.write(payload)
        def authorized(self):
            return self.allowed_host() and secrets.compare_digest(self.headers.get('X-Pandora-Token', ''), token) and self.headers.get('Origin', f'http://127.0.0.1:{self.server.server_port}') == f'http://127.0.0.1:{self.server.server_port}'
        def do_GET(self):
            if not self.allowed_host(): return self.send(403, {'error': 'Invalid host.'})
            static = {'/': ('index.html', 'text/html; charset=utf-8'), '/style.css': ('style.css', 'text/css; charset=utf-8'), '/app.js': ('app.js', 'text/javascript; charset=utf-8')}
            if self.path in static:
                name, mime = static[self.path]
                data = files('pandora_savelab').joinpath('web', name).read_bytes()
                if self.path == '/': data = data.replace(b'__LOCAL_TOKEN__', token.encode())
                return self.send(200, data, mime)
            if not self.authorized(): return self.send(403, {'error': 'Local session required.'})
            if self.path in ('/api/armory', '/api/armory/export'):
                try:
                    return self.send(200, workspace.armory.export() if self.path.endswith('/export')
                                     else {'entries': workspace.armory.search()})
                except (ValidationError, OSError, sqlite3.Error):
                    return self.send(400, {'error': 'Private Armory could not be opened.'})
            if self.path == '/api/editor-catalog': return self.send(200, editor_catalog())
            if self.path == '/api/recipes':
                data = recipe_catalog()
                try:
                    supplied, _ = local_card_texts(workspace.root, data['entries'])
                except (ValueError, OSError):
                    supplied = {}
                    data['textWarning'] = 'Private card text file could not be loaded. Check its documented schema.'
                for r in data['entries']: r['card'] = recipe_card(r, supplied.get(r['id']))
                return self.send(200, data)
            if self.path == '/api/library': return self.send(200, {'saves': workspace.library(), 'account': ui_cloud.status(), 'engine': workspace.engine.is_file(), 'externalEngines': workspace.config.available()})
            return self.send(404, {'error': 'Not found.'})
        def do_POST(self):
            if not self.authorized(): return self.send(403, {'error': 'Local session required.'})
            try:
                size = int(self.headers.get('Content-Length', 0))
                if not 0 <= size <= MAX_SAVE: raise ValidationError('Request too large.')
                data = self.rfile.read(size)
                if self.path == '/api/import':
                    return self.send(200, {'id': workspace.import_save(self.headers.get('X-File-Name', 'save.sav'), data)})
                if size > (MAX_BUNDLE if self.path == '/api/armory/import' else 65536): raise ValidationError('Request too large.')
                body = json.loads(data or b'{}')
                if not isinstance(body, dict): raise ValidationError('Invalid request.')
                if self.path == '/api/gear/check':
                    if set(body) != {'game','format','kind','code','edition'} or body['game'] != 'bl1':
                        raise ValidationError('Select a BL1 exchange namespace, kind and catalog edition label.')
                    result = check_code(workspace.root, workspace.engine, body['format'], body['kind'],
                                        body['code'], body['edition'])
                elif self.path == '/api/armory/search': result = {'entries': workspace.armory.search(body)}
                elif self.path == '/api/armory/entries': result = workspace.armory.create(body)
                elif self.path == '/api/armory/update': result = workspace.armory.update(body.get('id'), body.get('changes'))
                elif self.path == '/api/armory/delete':
                    if body.get('confirm') is not True: raise ValidationError('Confirm entry deletion.')
                    result = workspace.armory.delete(body.get('id'))
                elif self.path == '/api/armory/import': result = workspace.armory.import_bundle(body.get('bundle'), body.get('confirm', False))
                elif self.path == '/api/preview': result = preview_model(body.get('game'))
                elif self.path == '/api/profile': result = ui_cloud.profile()
                elif self.path == '/api/titles': result = ui_cloud.list_titles()
                elif self.path == '/api/export':
                    root = workspace.root / 'exports' / uuid.uuid4().hex; root.mkdir(mode=0o700)
                    result = {'status': ui_cloud.export(str(body.get('id', '')), root)}
                elif self.path == '/api/inspect': result = workspace.inspect(body.get('id'), format_id=body.get('format', 'auto'))
                elif self.path == '/api/roundtrip': result = workspace.inspect(body.get('id'), 'roundtrip', body.get('format', 'auto'))
                elif self.path == '/api/recipe-plan': result = workspace.recipe_plan(body.get('id'), body)
                elif self.path == '/api/draft': result = workspace.draft(body.get('id'), body)
                else: return self.send(404, {'error': 'Not found.'})
                return self.send(200, result)
            except ValidationError as exc: return self.send(400, {'error': str(exc)})
            except Exception: return self.send(400, {'error': 'Operation failed. Check local setup, session or service permissions; no retry made.'})
    return Handler


def serve(root: Path, engine: Path, port: int = 0, open_browser: bool = True, config: EngineConfig | None = None):
    workspace = Workspace(root, engine, config)
    server = ThreadingHTTPServer(('127.0.0.1', port), handler(workspace, secrets.token_urlsafe(32)))
    url = f'http://127.0.0.1:{server.server_port}/'
    print(f'Pandora local workspace: {url}', flush=True)
    if open_browser: webbrowser.open(url)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()
    return 0
