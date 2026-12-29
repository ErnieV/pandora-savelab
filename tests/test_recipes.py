import json
from importlib.resources import files
import unittest
from urllib.parse import urlparse


class RecipeTests(unittest.TestCase):
    def test_curated_reference_schema(self):
        catalog = json.loads(files('pandora_savelab').joinpath('web', 'recipes.json').read_text())
        self.assertEqual(catalog['schemaVersion'], 1)
        entries = catalog['entries']
        self.assertEqual(len(entries), 24)
        self.assertEqual(len({r['id'] for r in entries}), len(entries))
        self.assertEqual({game: sum(r['game'] == game for r in entries) for game in ('bl1','bl2','tps','bl3')}, {'bl1':18,'bl2':2,'tps':2,'bl3':2})
        self.assertEqual(sum(r['status'] == 'documented' for r in entries), 5)
        for recipe in entries:
            self.assertFalse(recipe['seriesSVerified'])
            self.assertNotIn('partIds', recipe)
            self.assertNotIn('code', recipe)
            self.assertIn(recipe['status'], {'documented', 'reference', 'edition-warning', 'mod-only'})
            self.assertTrue(recipe['sources'])
            for source in recipe['sources']:
                self.assertEqual(urlparse(source).scheme, 'https')
                self.assertIn(urlparse(source).netloc, {'www.lootlemon.com','bl-sdk.github.io'})
            if recipe['status'] == 'documented':
                self.assertIn(recipe['slot'], {'Accessory', 'Sight', 'Barrel'})
            else:
                self.assertEqual(recipe['slot'], 'Unmapped')
