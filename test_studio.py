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

    def test_retry(self):
        from unittest.mock import patch
        def fetch(cmd,cwd,check):
            (Path(cwd)/'source.info.json').write_text('{"title":"Test"}')
            (Path(cwd)/'source.mp4').write_bytes(b'video')
        with tempfile.TemporaryDirectory() as tmp, patch.object(studio,'ROOT',Path(tmp)), patch.object(studio,'SYSTEM',Path(tmp)/'.system'), patch.object(studio.sys,'platform','test'), patch.object(studio.subprocess,'run',side_effect=fetch) as dl, patch.object(studio,'transcribe',side_effect=[RuntimeError(),([], 'sk')]), patch.object(studio,'frames',return_value=[]):
            url='https://youtu.be/abcdefghijk'
            with self.assertRaises(RuntimeError):
                studio.main(url)
            studio.main(url)
            self.assertEqual(dl.call_count,1)
            self.assertFalse(list((studio.SYSTEM/'cache/retry').iterdir()))

    def test_progress(self):
        import io
        from contextlib import redirect_stdout
        stream=io.StringIO()
        with redirect_stdout(stream):
            bar=studio.Progress('Prepis',120)
            bar.update(60)
            bar.update(120)
            self.assertNotIn('100%',stream.getvalue())
            bar.finish()
        output=stream.getvalue()
        self.assertIn('50%  00:01:00 / 00:02:00',output)
        self.assertIn('100%',output)
        self.assertEqual(output.count('\n'),1)

    def test_mlx(self):
        import sys, types
        from unittest.mock import patch, Mock
        core=Mock()
        mlx=types.ModuleType('mlx')
        mlx.core=core
        hub=Mock()
        hub.snapshot_download.return_value='/cache/large'
        whisper=Mock()
        whisper.transcribe.return_value={'language':'sk','segments':[dict(start=0,end=3,text=' Ahoj ')]}
        with patch.dict(sys.modules,{'mlx':mlx,'mlx.core':core,'huggingface_hub':hub,'mlx_whisper':whisper}), patch.object(studio.sys,'platform','darwin'), patch.object(studio.platform,'machine',return_value='arm64'):
            result=studio.transcribe('My video.webm')
            self.assertEqual(result,([dict(start=0,end=3,text='Ahoj')],'sk'))
            core.set_default_device.assert_called_once_with(core.gpu)
            self.assertEqual(hub.snapshot_download.call_args.kwargs['repo_id'],'mlx-community/whisper-large-v3-mlx')
            whisper.transcribe.assert_called_once_with('My video.webm',path_or_hf_repo='/cache/large',fp16=True,task='transcribe',verbose=False)

    def test_cleanup(self):
        from cleanup_cpu import remove_cpu
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            cache=root/'.system/models/whisper'
            old=cache/'models--Systran--faster-whisper-large-v3'
            old.mkdir(parents=True)
            other=cache/'models--Other'
            other.mkdir()
            mlx=cache.parent/'mlx'
            mlx.mkdir()
            (old/'link').symlink_to(mlx)
            self.assertTrue(remove_cpu(root))
            self.assertFalse(old.exists())
            self.assertTrue(mlx.exists() and other.exists())
            self.assertFalse(remove_cpu(root))
            old.symlink_to(mlx)
            with self.assertRaises(RuntimeError):
                remove_cpu(root)

    def test_resume_after_frame_error(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)/'Knowledge Studio'
            system=root/'.system'
            cache=system/'cache/retry'
            cache.mkdir(parents=True)
            video=cache/'2t8KKZ2pU4A.video'
            video.write_bytes(b'webm')
            video.with_suffix('.txt').write_text('Demo')
            url='https://youtu.be/2t8KKZ2pU4A'
            lines=[dict(start=0,end=2,text='Pôvodný prepis')]
            with patch.object(studio,'ROOT',root), patch.object(studio,'SYSTEM',system), patch.object(studio.sys,'platform','test'), patch.object(studio,'transcribe',return_value=(lines,'sk')) as model, patch.object(studio,'frames',side_effect=[RuntimeError('ffmpeg failed'),[]]):
                with self.assertRaises(RuntimeError):
                    studio.main(url)
                self.assertTrue(video.is_file())
                self.assertEqual(len(list((system/'cache/transcripts').glob('*.json'))),1)
                studio.main(url)
                model.assert_called_once_with(video)
                self.assertFalse(video.exists())
                self.assertFalse(list((system/'cache/transcripts').iterdir()))
                self.assertIn('Pôvodný prepis',next(root.rglob('transcript.txt')).read_text())
