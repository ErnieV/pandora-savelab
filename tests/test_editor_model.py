import unittest
from pathlib import Path
from pandora_savelab.editor_model import normalize_bl1, preview_model, editor_catalog
from pandora_savelab.editor_engine import select_adapter
from pandora_savelab.offline import ValidationError, signature


class EditorModelTests(unittest.TestCase):
    def test_bl1_projection_preserves_native_index_and_unknown(self):
        native = {'schemaVersion': 1, 'parser': 'WillowTreeBLDEnhanced-headless-research',
                  'character': {'name': 'Sample'}, 'weapons': [
                      {'parts': ['Synthetic.A'], 'level': 12, 'quality': 3},
                      {'parts': ['None', 'Synthetic.B'], 'level': None}],
                  'items': [], 'bank': [], 'sourceSha256': 'test'}
        view = normalize_bl1(native)
        second = view['containers']['weapons'][1]
        self.assertEqual(second['ref']['nativeIndex'], 1)
        self.assertEqual(second['name'], 'Synthetic.B')
        self.assertIsNone(second['attributes']['quality'])
        self.assertEqual(view['sourceSha256'], 'test')
        self.assertTrue(view['game']['capabilities']['draft'])
        self.assertFalse(view['game']['capabilities']['writeLocal'])
        self.assertEqual(native['weapons'][1]['parts'][0], 'None')

    def test_unknown_native_schema(self):
        with self.assertRaises(ValidationError):
            normalize_bl1({'schemaVersion': 2})

    def test_four_previews_have_no_write_capabilities(self):
        games = editor_catalog()['games']
        self.assertEqual([g['id'] for g in games], ['bl1', 'bl2', 'tps', 'bl3'])
        for game in games:
            model = preview_model(game['id'])
            self.assertTrue(model['preview'])
            self.assertFalse(any(model['game']['capabilities'].values()))
            self.assertTrue(all(f['mode'] == 'display' for f in model['game']['itemFields']))
            self.assertEqual(set(model['containers']), set(game['containers']))

    def test_distinct_game_fields_and_document_ownership(self):
        bl2, tps, bl3 = (preview_model(g) for g in ('bl2', 'tps', 'bl3'))
        def fields(m): return {f['key'] for f in m['game']['itemFields']}
        self.assertIn('opLevel', fields(bl2))
        self.assertNotIn('opLevel', fields(tps))
        self.assertNotIn('quality', fields(bl3))
        self.assertIn('mayhemLevel', fields(bl3))
        self.assertEqual(bl3['containers']['sharedBank'][0]['ref']['document'], 'profile')
        self.assertEqual(bl3['containers']['weapons'][0]['ref']['document'], 'character')

    def test_unknown_formats_fail_closed(self):
        for head in (b'GVAS', b'CON ', b'unknown'):
            self.assertIsNone(select_adapter(signature(head), Path('unused.dll')))
        self.assertIsNotNone(select_adapter(signature(b'WSG'), Path('unused.dll')))
        with self.assertRaises(ValidationError):
            preview_model('unknown')
