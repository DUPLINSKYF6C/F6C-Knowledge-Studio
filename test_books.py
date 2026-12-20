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
                with patch.object(studio,'ROOT',root),patch('builtins.input',return_value=''),patch('books.open_viewer'):
                    studio.dispatch(str(file).replace(' ',r'\ '))
                self.assertEqual(before,file.read_bytes())
                folder=next((root/'Library/Books').iterdir())
                self.assertIn('Discarded',(folder/'transcript.txt').read_text())
                self.assertTrue((folder/'index.html').exists())
                self.assertEqual(json.loads((folder/'metadata.json').read_text())['mode'],'smart')
                self.assertFalse(list(root.rglob('*.'+suffix)))
                self.assertFalse((root/'Knowledge').exists())
                with zipfile.ZipFile(next((root/'Exports').glob('*.zip'))) as z:
                    self.assertIn('chapters.json',z.namelist())
                    self.assertNotIn('source.local',z.namelist())
                    self.assertNotIn(str(file).encode(),z.read('metadata.json'))
                    self.assertIsNone(z.testzip())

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
            with patch('builtins.input',return_value='q'):
                books.run(p,Path(tmp))
            self.assertEqual(list(Path(tmp).iterdir()),[p])

    def test_modes(self):
        import book_import as bi
        import context_scan
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'Knowledge Studio'
            path=Path(tmp)/'Demo book.pdf'
            with pymupdf.open() as doc:
                page=doc.new_page()
                page.insert_text((40,60),'First <script>alert(1)</script>')
                page=doc.new_page()
                for x in (50,200,350):
                    page.draw_line((x,40),(x,160))
                for y in (40,100,160):
                    page.draw_line((50,y),(350,y))
                for x in (70,220):
                    for y in (70,130):
                        page.insert_text((x,y),'Demo')
                doc.set_toc([[1,'Intro',1],[1,'Table',2]])
                doc.save(path)
            before=path.read_bytes()
            for mode,count in [('text',0),('smart',1),('visual',2)]:
                folder=bi.prepare(path,root,mode)
                self.assertEqual(len(list(folder.rglob('*.jpg'))),count)
                self.assertEqual(len(json.loads((folder/'chapters.json').read_text())),2)
                self.assertNotIn('<script>',(folder/'index.html').read_text())
                if mode=='smart':
                    self.assertTrue(json.loads((folder/'tables.json').read_text()))
            self.assertEqual(bi.prepare(path,root,'visual'),folder)
            self.assertEqual(len(list((root/'Library/Books').iterdir())),3)
            sources=context_scan.scan(root)['sources']
            self.assertEqual(len(sources),1)
            self.assertEqual(sources[0]['state'],'new')
            self.assertEqual(before,path.read_bytes())
            books.store(root,dict(title='Demo',category='General',tags=[],source_id=sources[0]['source_id'],notes=[dict(text='Demo',location='2')]))
            self.assertEqual(context_scan.scan(root)['sources'][0]['state'],'processed')

    def test_scans_and_epub(self):
        import book_import as bi
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'Knowledge Studio'
            path=Path(tmp)/'scan.pdf'
            with pymupdf.open() as doc:
                doc.new_page()
                doc.save(path)
            folder=bi.prepare(path,root,'smart')
            self.assertFalse(json.loads((folder/'metadata.json').read_text())['pages'][0]['has_text'])
            self.assertTrue((folder/'illustrations/00001.jpg').exists())
            path=Path(tmp)/'example.epub'
            epub(path)
            folder=bi.prepare(path,root,'visual')
            self.assertTrue((folder/'illustrations/00001.jpg').exists())
            self.assertIn('EPUB oddiel',(folder/'transcript.txt').read_text())
