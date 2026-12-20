import unittest, tempfile, subprocess, zipfile
from pathlib import Path
import studio

class Studio(unittest.TestCase):
    def test_links(self):
        self.assertEqual(studio.youtube('https://youtu.be/abcdefghijk?t=42'),'https://www.youtube.com/watch?v=abcdefghijk')
        with self.assertRaises(ValueError):
            studio.youtube('https://youtube.com.example.org/watch?v=abcdefghijk')

    def test_timeline(self):
        with tempfile.TemporaryDirectory() as tmp:
            video=Path(tmp)/'demo.mp4'
            subprocess.run(['ffmpeg','-loglevel','error','-f','lavfi','-i','color=black:s=320x180:d=5','-f','lavfi','-i','color=white:s=320x180:d=27','-filter_complex','concat=n=2:v=1:a=0',str(video)],check=True)
            out=Path(tmp)/'notes'
            out.mkdir()
            shots=studio.frames(video,out)
            self.assertEqual([s['time'] for s in shots],[0,5,30])
            studio.export(out,'Demo',None,shots,[dict(start=5,end=7,text='<test>')],'sk')
            html=(out/'index.html').read_text()
            self.assertIn('&lt;test&gt;',html.split('<article>')[2])
            with zipfile.ZipFile(str(out)+'.zip') as z:
                self.assertIsNone(z.testzip())
                self.assertNotIn('demo.mp4',z.namelist())
                self.assertIn('screenshots/000002.jpg',z.namelist())

    def test_desktop(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'Knowledge Studio'
            video=Path(tmp)/'local clip.mp4'
            video.touch()
            with patch.object(studio,'ROOT',root), patch.object(studio,'SYSTEM',root/'.system'), patch.object(studio,'transcribe',return_value=([], 'sk')), patch.object(studio,'frames',return_value=[]), patch.object(studio.sys,'platform','test'):
                studio.main(str(video))
            self.assertEqual(len(list((root/'Exports').glob('*.zip'))),1)
            self.assertEqual(len(list((root/'Library/Videos').glob('*/index.html'))),1)
            self.assertFalse(list((root/'.system/temp').iterdir()))
            self.assertTrue(video.exists())
