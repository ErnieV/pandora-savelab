"""Private reference and opaque-code collection; no native save operations."""
from contextlib import contextmanager, closing
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import sqlite3
import uuid

from .offline import ValidationError
from .weapon_cards import catalog

VERSION = 1
MAX_ENTRIES = 150
MAX_BUNDLE = 4 * 1024 * 1024
GAMES = ('bl1', 'bl2', 'tps', 'bl3')
FIELDS = ('game', 'title', 'state', 'recipeId', 'code', 'edition', 'originFormat',
          'originRevision', 'category', 'rarity', 'provenance', 'notes', 'favorite', 'tags')
MUTABLE = ('title', 'notes', 'favorite', 'tags', 'edition', 'category', 'rarity')


def require(ok, message):
    if not ok:
        raise ValidationError(message)


def string(value, limit, required=False):
    require(isinstance(value, str), 'Expected text.')
    try:
        size = len(value.encode('utf-8'))
    except UnicodeError:
        raise ValidationError('Invalid text encoding.') from None
    require(size <= limit and all(ord(c) >= 32 and ord(c) != 127 or c in '\r\n\t' for c in value) and (not required or bool(value.strip())),
            'Required text missing or text exceeds limit.')
    return value


def normalize(data):
    require(isinstance(data, dict) and not set(data) - set(FIELDS), 'Unknown Armory entry fields.')
    game = data.get('game')
    state = data.get('state')
    require(game in GAMES and state in ('reference', 'opaque-unverified'), 'Unknown game or entry state.')
    title = string(data.get('title'), 160, True)
    recipe_id = data.get('recipeId')
    code = data.get('code')
    if state == 'reference':
        require(code is None and isinstance(recipe_id, str)
                and any(r['id'] == recipe_id and r['game'] == game for r in catalog()['entries']),
                'Select a same-game catalog reference.')
    else:
        require(recipe_id is None, 'Opaque code cannot also be a recipe reference.')
        string(code, 4096, True)  # Keep exact text, including whitespace.
    favorite = data.get('favorite', False)
    require(type(favorite) is bool, 'Favorite must be boolean.')
    tags = data.get('tags', [])
    require(isinstance(tags, list) and len(tags) <= 16, 'At most 16 tags per entry.')
    tags = [string(t, 48, True).strip() for t in tags]
    require(len({t.casefold() for t in tags}) == len(tags), 'Duplicate tags.')
    return dict(game=game, title=title, state=state, recipeId=recipe_id, code=code,
                edition=string(data.get('edition', ''), 100),
                originFormat=string(data.get('originFormat', ''), 100),
                originRevision=string(data.get('originRevision', ''), 100),
                category=string(data.get('category', ''), 100),
                rarity=string(data.get('rarity', ''), 100),
                provenance=string(data.get('provenance', ''), 400),
                notes=string(data.get('notes', ''), 1000), favorite=favorite, tags=tags)


def now():
    return datetime.now(timezone.utc).isoformat()


class Armory:
    def __init__(self, path: Path):
        self.path = path

    @contextmanager
    def connect(self):
        # Exclusive creation with private permissions; keep DB separate from read-only catalog.
        require(not self.path.is_symlink(), 'Armory database cannot be a symbolic link.')
        try:
            fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError:
            require(self.path.is_file() and not self.path.is_symlink(), 'Invalid Armory database.')
        else:
            os.close(fd)
        self.path.chmod(0o600)
        with closing(sqlite3.connect(self.path, timeout=5)) as db:
            db.execute('PRAGMA foreign_keys=ON')
            db.execute('BEGIN IMMEDIATE')
            try:
                version = db.execute('PRAGMA user_version').fetchone()[0]
                if version == 0:
                    require(not db.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall(),
                            'Unrecognized Armory database.')
                    db.execute('CREATE TABLE entries (id TEXT PRIMARY KEY, game TEXT NOT NULL, data TEXT NOT NULL, created TEXT NOT NULL, updated TEXT NOT NULL)')
                    db.execute('CREATE TABLE tags (entry_id TEXT NOT NULL REFERENCES entries(id) ON DELETE CASCADE, tag TEXT NOT NULL, PRIMARY KEY(entry_id, tag))')
                    db.execute('PRAGMA user_version=1')
                else:
                    require(version == VERSION, 'Unsupported Armory database version.')
                yield db
                db.commit()
            except BaseException:
                db.rollback()
                raise

    def _row(self, row):
        entry_id, game, raw, created, updated = row
        return normalize(json.loads(raw)) | {'id': entry_id, 'created': created, 'updated': updated}

    def _read(self, db, entry_id):
        require(isinstance(entry_id, str) and re.fullmatch(r'[0-9a-f]{32}', entry_id), 'Invalid Armory entry ID.')
        row = db.execute('SELECT * FROM entries WHERE id=?', (entry_id,)).fetchone()
        require(row is not None, 'Armory entry not found.')
        return self._row(row)

    def _capacity(self, db, count):
        require(db.execute('SELECT count(*) FROM entries').fetchone()[0] + count <= MAX_ENTRIES,
                'Armory collection limit reached.')

    def _write(self, db, entry_id, data, created, updated):
        db.execute('INSERT INTO entries VALUES (?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET data=excluded.data, updated=excluded.updated',
                   (entry_id, data['game'], json.dumps(data, ensure_ascii=False), created, updated))
        db.execute('DELETE FROM tags WHERE entry_id=?', (entry_id,))
        db.executemany('INSERT INTO tags VALUES (?,?)', [(entry_id,t) for t in data['tags']])
        return data | {'id': entry_id, 'created': created, 'updated': updated}

    def create(self, data):
        data = normalize(data)
        with self.connect() as db:
            self._capacity(db, 1)
            t = now()
            return self._write(db, uuid.uuid4().hex, data, t, t)

    def update(self, entry_id, changes):
        require(isinstance(changes, dict) and bool(changes) and not set(changes) - set(MUTABLE),
                'Only Armory display metadata can be edited.')
        with self.connect() as db:
            existing = self._read(db, entry_id)
            data = normalize({k: existing[k] for k in FIELDS} | changes)
            return self._write(db, entry_id, data, existing['created'], now())

    def delete(self, entry_id):
        with self.connect() as db:
            self._read(db, entry_id)
            db.execute('DELETE FROM entries WHERE id=?', (entry_id,))
        return {'deleted': True}

    def search(self, filters=None):
        filters = {} if filters is None else filters
        require(isinstance(filters, dict) and not set(filters) - {'game','query','category','rarity','tag','favorite','provenance'},
                'Unknown Armory filter.')
        game = filters.get('game', '')
        require(game == '' or game in GAMES, 'Unknown game.')
        favorite = filters.get('favorite', False)
        require(type(favorite) is bool, 'Invalid favorite filter.')
        terms = {k: string(filters.get(k, ''), 400).casefold() for k in ('query','category','rarity','tag','provenance')}
        with self.connect() as db:
            rows = db.execute('SELECT * FROM entries WHERE (? = \'\' OR game=?) ORDER BY updated DESC, id',
                              (game, game)).fetchall()
            entries = [self._row(row) for row in rows]
        return [e for e in entries if (not favorite or e['favorite'])
                and terms['query'] in ' '.join([e['title'],e['notes'],e['provenance'],*e['tags']]).casefold()
                and all(not terms[k] or terms[k] == e[k].casefold() for k in ('category','rarity','provenance'))
                and (not terms['tag'] or terms['tag'] in [t.casefold() for t in e['tags']])]

    def export(self):
        return {'schemaVersion': VERSION, 'entries': [{k:e[k] for k in FIELDS} for e in self.search()]}

    def import_bundle(self, bundle, confirm=False):
        require(type(confirm) is bool, 'Invalid import confirmation.')
        require(isinstance(bundle, dict) and set(bundle) == {'schemaVersion','entries'}
                and type(bundle['schemaVersion']) is int and bundle['schemaVersion'] == VERSION
                and isinstance(bundle['entries'], list) and len(bundle['entries']) <= MAX_ENTRIES,
                'Unsupported Armory collection schema or size.')
        entries = [normalize(entry) for entry in bundle['entries']]
        with self.connect() as db:
            self._capacity(db, len(entries))
            if confirm:
                for data in entries:
                    t = now()
                    self._write(db, uuid.uuid4().hex, data, t, t)
        return {'count': len(entries), 'imported': confirm, 'entries': [
            {k:e[k] for k in ('game','title','state')} for e in entries],
            'duplicatePolicy': 'keep-separate'}
