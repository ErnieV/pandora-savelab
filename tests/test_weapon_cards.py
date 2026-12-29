import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from pandora_savelab.editor_model import preview_model
from pandora_savelab.offline import ValidationError
from pandora_savelab.ui import Workspace
from pandora_savelab.weapon_cards import card_model, catalog, recipe_card


class CardTests(unittest.TestCase):
    def test_unknown_native_stats_are_not_guessed(self):
        card = card_model({'quality': 5, 'grade': 30}, 'weapons')
        self.assertIsNone(card['rarity'])
        self.assertTrue(all(v is None for v in card['stats'].values()))
        self.assertEqual(card['evidence'], 'native-fields-only')

    def test_preview_cards_are_synthetic(self):
        for game in ('bl1', 'bl2', 'tps', 'bl3'):
            card = preview_model(game)['containers']['weapons'][0]['card']
            self.assertEqual(card['evidence'], 'synthetic')
            self.assertGreater(card['stats']['damage'], 0)

    def test_references_have_no_invented_stats(self):
        for recipe in catalog()['entries']:
            card = recipe_card(recipe)
            self.assertEqual(card['evidence'], 'reference-only')
            self.assertTrue(all(v is None for v in card['stats'].values()))

    def test_recipe_plan_is_non_executable_and_preserves_original(self):
        with TemporaryDirectory() as temp:
            root = Path(temp)
            w = Workspace(root/'private', root/'engine.dll')
            data = b'WSG synthetic'
            key = w.import_save('sample.sav', data)
            view = {'game': {'id': 'bl1'}, 'documentKind': 'character',
                    'sourceSha256': hashlib.sha256(data).hexdigest(), 'preview': False}
            body = {'recipeId': 'nemesis-invader', 'level': 12}
            with patch.object(w, 'inspect', return_value={'view': view}):
                plan = w.recipe_plan(key, body)
                self.assertFalse(plan['executable'])
                self.assertEqual(plan['destination'], 'backpack')
                self.assertNotIn('partIds', plan)
                self.assertEqual(json.loads(next((w.root/'drafts').glob('*.json')).read_text()), plan)
                for bad in ({'recipeId': 'bl3-plasma-coil', 'level': 12}, {'recipeId': body['recipeId'], 'level': 0}):
                    with self.assertRaises(ValidationError):
                        w.recipe_plan(key, bad)
                view['documentKind'] = 'profile'
                with self.assertRaises(ValidationError):
                    w.recipe_plan(key, body)
                view['documentKind'] = 'character'
                view['sourceSha256'] = 'wrong'
                with self.assertRaises(ValidationError):
                    w.recipe_plan(key, body)
            self.assertEqual(w.entry(key)[0].read_bytes(), data)
            self.assertEqual(len(list((w.root/'drafts').glob('*.json'))), 1)
