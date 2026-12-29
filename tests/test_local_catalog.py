import json
import lzma
from pathlib import Path
import tempfile
import unittest

from pandora_savelab.local_catalog import build, records, search, part_texts, open_catalog, DB_NAME
from pandora_savelab.weapon_cards import attach_part_texts
from pandora_savelab.editor_model import preview_model


class LocalCatalogTests(unittest.TestCase):
    def test_willow_duplicates_and_exact_ref(self):
        result = list(records('willow-titles','[Synthetic.Part.A]\nPartName="Demo"\nNoConstraintText="First example"\nNoConstraintText="Second example"\nDescription="Effect example"\n'))
        self.assertEqual(result[0][1:6], ('Synthetic.Part.A',1,'Demo','First example\nSecond example','Effect example'))
        self.assertEqual(len(json.loads(result[0][6])),4)
        self.assertEqual(list(records('willow-partnames','[NameTable]\nSynthetic.Part.A="Demo"\n'))[0][3],'Demo')
        comp=list(records('willow-components','[UniqueParts.Example]\nDamage=2\n'))[0]
        self.assertEqual(comp[1:3],('UniqueParts.Example',0))
        self.assertEqual(json.loads(comp[-1]),[['Damage','2']])

    def test_gear_keeps_sections_and_symbolic_parts(self):
        data={'types':{'demo':{'slots':{'Title':{'parts':{'Sample':{'pn':'Demo','desc':'Example','src':'Synthetic.Package','st':{'damage':2}}}}}}},'sharedTitles':{}}
        result=list(records('gear-calculator',json.dumps(data)))
        self.assertEqual(len(result),3)
        self.assertEqual(result[-1][1:6],('demo/Title/Sample',0,'Demo',None,'Example'))
        self.assertEqual(json.loads(result[0][6]),data['types'])

    def test_csv_and_json_formats(self):
        self.assertEqual(list(records('bl3-part-effects','Part,Positives,Negatives,Effects\nDemo,+2,-1,Example\n'))[0][2],0)
        self.assertEqual(list(records('bl3-balance-csv','Demo,Sample name\n'))[0][3],'Sample name')
        self.assertEqual(list(records('bl3-item-links','Item - Name,Item - Code,Item - Link\nDemo,synthetic,https://example.invalid\n'))[0][0],'item-reference')
        self.assertEqual(list(records('name-map','{"Synthetic.Part":"Demo"}'))[0][3],'Demo')
        self.assertEqual(list(records('json-resource','{"Synthetic":{"asset":1}}'))[0][6],'{"asset": 1}')
        self.assertEqual(list(records('localized-csv','reference,name,flavor,description\nSynthetic.Part.A,Demo,Sample,Ability\n'))[0][2],1)

    def test_build_search_display_and_preserve_existing(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp); workspace=root/'private'
            path=root/'text.ini'
            path.write_text('[Synthetic.Part.A]\nPartName="Demo"\nNoConstraintText="Synthetic red line"\nDescription="Synthetic ability"\n')
            zipped=root/'mapping.json.xz';zipped.write_bytes(lzma.compress(b'{"Synthetic.Part.A":"Demo"}'))
            src={'format':'willow-titles','game':'bl1','edition':'Synthetic','locale':'en','label':'Test source','path':path.name}
            manifest=root/'manifest.json'
            manifest.write_text(json.dumps({'schemaVersion':1,'sources':[src,{**src,'path':zipped.name,'format':'name-map'}]}))
            self.assertEqual([x['records'] for x in build(manifest,workspace)],[1,1])
            target=workspace/DB_NAME; original=target.read_bytes()
            self.assertEqual(target.stat().st_mode & 0o777,0o600)
            self.assertEqual(len(search(workspace,'bl1','Demo')),2)
            v=preview_model('bl1'); attach_part_texts(v,part_texts(workspace,v))
            self.assertEqual(len(v['containers']['weapons'][0]['card']['nativeRedTexts'][0]['lines']),2)
            self.assertEqual(part_texts(workspace,preview_model('bl2')),{})
            with self.assertRaises(ValueError):build(manifest,workspace)
            self.assertEqual(target.read_bytes(),original)
            path.write_text('broken input')
            with self.assertRaises(ValueError):build(manifest,workspace,replace=True)
            self.assertEqual(target.read_bytes(),original)
            db=open_catalog(workspace)
            try:
                with self.assertRaises(Exception):db.execute('DELETE FROM sources')
            finally:db.close()

    def test_conflicting_edition_text_not_used(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp); workspace=root/'private'
            path=root/'data.csv';path.write_text('reference,name,flavor,description\nSynthetic.Part.A,Demo,Example,Ability\n')
            entry={'format':'localized-csv','game':'bl1','edition':'First','locale':'en','label':'Test','path':path.name}
            manifest=root/'m.json';manifest.write_text(json.dumps({'schemaVersion':1,'sources':[entry,{**entry,'edition':'Second'}]}))
            build(manifest,workspace)
            self.assertEqual(part_texts(workspace,preview_model('bl1')),{})
