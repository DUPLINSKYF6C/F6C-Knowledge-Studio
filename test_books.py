import json
import sqlite3
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch
import pymupdf
import books
import studio

TEXT = 'Plan the next experiment before changing the settings. Discarded material contains irrelevant examples for readers.'


def epub(path):
    with zipfile.ZipFile(path,'w') as z:
        z.writestr('mimetype','application/epub+zip')
        z.writestr('META-INF/container.xml','''<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="package.opf" media-type="application/oebps-package+xml"/></rootfiles></container>''')
        z.writestr('package.opf','''<package version="3.0" xmlns="http://www.idpf.org/2007/opf"><metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>Demo</dc:title></metadata><manifest><item id="a" href="page.xhtml" media-type="application/xhtml+xml"/></manifest><spine><itemref idref="a"/></spine></package>''')
        z.writestr('page.xhtml',f'<html xmlns="http://www.w3.org/1999/xhtml"><head><title>Demo</title></head><body><p>{TEXT}</p></body></html>')


class BookTest(unittest.TestCase):
    def test_import(self):
        for suffix in ('pdf','epub'):
            with self.subTest(suffix=suffix), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)/'Knowledge Studio'
                file = Path(tmp)/('My book.'+suffix)
                if suffix=='pdf':
                    with pymupdf.open() as doc:
                        doc.new_page().insert_textbox((30,30,500,700),TEXT)
                        doc.save(file)
                else:
                    epub(file)
                before = file.read_bytes()
                with patch.object(studio,'ROOT',root),patch('builtins.input',side_effect=['1','','ai, agents']):
                    studio.dispatch(str(file).replace(' ',r'\ '))
                self.assertEqual(before,file.read_bytes())
                for f in root.rglob('*'):
                    if f.is_file():
                        self.assertNotIn(b'Discarded',f.read_bytes())
                manual=(root/'Manuals/General.generated.md').read_text()
                self.assertIn('experiment',manual)
                self.assertIn('EPUB' if suffix=='epub' else 's. 1',manual)
                with sqlite3.connect(root/'.system/database/books.sqlite') as db:
                    self.assertEqual(db.execute('SELECT count(*) FROM notes').fetchone()[0],1)

    def test_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            data=dict(category='Blender',title='Lighting',tags=['light'],notes=[dict(location='p. 7',text='Test')])
            f=root/'notes.json'
            f.write_text(json.dumps(data))
            with patch('builtins.input',return_value='a'):
                books.run(f,root)
                books.run(f,root)
            self.assertEqual(len(list((root/'Knowledge/Blender').glob('*.json'))),1)
            with self.assertRaises(ValueError):
                books.store(root,dict(data,category='../outside'))

    def test_cancel(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'test.epub'
            epub(p)
            with patch('builtins.input',return_value=''):
                books.run(p,Path(tmp))
            self.assertEqual(list(Path(tmp).iterdir()),[p])
