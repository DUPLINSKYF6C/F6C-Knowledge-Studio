import json
import tempfile
import unittest
from pathlib import Path
from context_scan import scan
import books


class Inventory(unittest.TestCase):
    def test_inventory(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'Knowledge Studio'
            for folder in ['Knowledge/General','Library/Books','Library/YouTube/partial','Exports']:
                (root/folder).mkdir(parents=True)
            source=root/'Library/Books/a.pdf'
            source.write_bytes(b'book')
            (source.parent/'alias.pdf').symlink_to(source)
            for name,data in [('a',b'zip'),('b',b'zip'),('c',b'123')]:
                (root/'Exports'/f'{name}.zip').write_bytes(data)
            info=scan(root)
            self.assertEqual(len(info['sources']),1)
            self.assertEqual(len(info['duplicate_exports']),1)
            self.assertEqual(len(info['incomplete']),1)
            key=info['sources'][0]['source_id']
            entry=dict(title='Demo',source_id=key,category='General',tags=['ai'],
                       notes=[dict(location='str. 2',text='Test')])
            (root/'Knowledge/General'/f'book-{key}.json').write_text(json.dumps(entry))
            books.rebuild(root)
            self.assertIn('Test',(root/'Manuals/General.generated.md').read_text())
            self.assertEqual(scan(root)['sources'][0]['state'],'processed')
            source.write_bytes(b'changed')
            self.assertEqual(scan(root)['sources'][0]['state'],'new')
            self.assertEqual(len(list((root/'Exports').iterdir())),3)
