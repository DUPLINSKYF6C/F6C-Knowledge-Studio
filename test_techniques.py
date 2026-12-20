import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
import books
import techniques as tech


class Lifecycle(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.source = self.root/'Knowledge/Photoshop/book-test.json'
        self.source.parent.mkdir(parents=True)
        self.notes = [dict(location='01:30', text='Maska'), dict(location='02:00', text='Tieň')]
        self.source.write_text(json.dumps(dict(title='Test',tags=[],status='selected-unverified',notes=self.notes)))
        self.orig = self.source.read_bytes()
        self.key = tech.key(self.source,self.notes[0])

    def test_existing(self):
        books.rebuild(self.root)
        self.assertEqual(self.orig,self.source.read_bytes())
        self.assertEqual(self.rows(),['Extracted','Extracted'])
        self.assertNotEqual(self.key,tech.key(self.source,dict(self.notes[0],text='Iný postup')))

    def rows(self):
        with sqlite3.connect(self.root/'.system/database/books.sqlite') as db:
            return [r[0] for r in db.execute('select status from techniques order by location')]

    def test_review(self):
        tech.change(self.root,self.key,'Reviewed',difficulty='medium',software_version='PS Beta',
                    automation_possible=True,related_techniques=['shadow'])
        with self.assertRaises(ValueError):
            tech.change(self.root,self.key,'Tested')
        tech.change(self.root,self.key,'Tested',result='Overené na vzorke')
        books.rebuild(self.root)
        self.assertEqual(self.rows(),['Tested','Extracted'])
        with self.assertRaises(ValueError):
            tech.change(self.root,self.key,'Approved')
        tech.change(self.root,self.key,'Approved',confirm=True)
        tech.change(self.root,self.key,'Deprecated',reason='Nová verzia')
        books.rebuild(self.root)
        self.assertEqual(self.rows(),['Deprecated','Extracted'])
        record=tech.read(self.root,self.key)
        self.assertTrue(record['last_verified'])
        self.assertEqual(len(record['test_results']),1)
        self.assertEqual(record['difficulty'],'medium')
        self.assertEqual(self.source.read_bytes(),self.orig)
        self.assertIn('Deprecated',(self.root/'Manuals/Photoshop.generated.md').read_text())

    def test_reject(self):
        with self.assertRaises(ValueError):
            tech.change(self.root,self.key,'Approved',confirm=True)
        tech.change(self.root,self.key,'Rejected',reason='Nevhodné')
        self.assertEqual(tech.read(self.root,self.key)['status'],'Rejected')
        with self.assertRaises(ValueError):
            tech.change(self.root,'../bad','Reviewed')

    def test_interactive(self):
        from unittest.mock import patch
        for fields in (['1','Reviewed','easy','PS','a','Mask'],
                       ['1','Tested','','','','','Test ok'],
                       ['1','Approved','SCHVALUJEM']):
            with patch('builtins.input',side_effect=fields):
                tech.review(self.root)
        self.assertEqual(self.rows(),['Approved','Extracted'])
        self.assertEqual(tech.read(self.root,self.key)['related_techniques'],['Mask'])
        tech.change(self.root,self.key,'Reviewed')
        with self.assertRaises(ValueError):
            tech.change(self.root,self.key,'Approved',confirm=True)

    def test_version_change(self):
        tech.change(self.root,self.key,'Reviewed',software_version='v1')
        tech.change(self.root,self.key,'Tested',result='ok')
        tech.change(self.root,self.key,'Reviewed',software_version='v2')
        state = tech.read(self.root,self.key)
        self.assertIsNone(state['last_verified'])
        self.assertEqual(state['test_results'][0]['version'],'v1')
