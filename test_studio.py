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

    def test_pyav19(self):
        import sys, types, numpy as np
        from unittest.mock import Mock, patch
        model=Mock()
        model.transcribe.side_effect=[TypeError("open() got an unexpected keyword argument 'metadata_errors'"),
                                     ([],types.SimpleNamespace(language='sk'))]
        module=types.SimpleNamespace(WhisperModel=Mock(return_value=model))
        with tempfile.TemporaryDirectory() as tmp, patch.dict(sys.modules,{'faster_whisper':module}):
            audio=Path(tmp)/'test tone.wav'
            subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','sine=duration=1','-ac','2',str(audio)],check=True)
            self.assertEqual(studio.transcribe_cpu(audio),([], 'sk'))
            arr=model.transcribe.call_args.args[0]
            self.assertEqual(arr.shape,(16000,))
            self.assertEqual(arr.dtype,np.float32)
            self.assertGreater(abs(arr).max(),0)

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
        with patch.dict(sys.modules,{'mlx':mlx,'mlx.core':core,'huggingface_hub':hub,'mlx_whisper':whisper}), patch.object(studio.sys,'platform','darwin'), patch.object(studio.platform,'machine',return_value='arm64'), patch.dict(studio.os.environ,KS_BACKEND='mlx'):
            result=studio.transcribe('My video.webm')
            self.assertEqual(result,([dict(start=0,end=3,text='Ahoj')],'sk'))
            core.set_default_device.assert_called_once_with(core.gpu)
            self.assertEqual(hub.snapshot_download.call_args.kwargs['repo_id'],'mlx-community/whisper-large-v3-mlx')
            whisper.transcribe.assert_called_once_with('My video.webm',path_or_hf_repo='/cache/large',fp16=True,task='transcribe',verbose=False)

    def test_fallback(self):
        from unittest.mock import patch
        with patch.object(studio.sys,'platform','darwin'), patch.object(studio.platform,'machine',return_value='arm64'), patch.object(studio,'transcribe_mlx',side_effect=ImportError('mock')), patch.object(studio,'transcribe_cpu',return_value=([], 'en')) as cpu, patch.dict(studio.os.environ,KS_BACKEND='mlx'):
            self.assertEqual(studio.transcribe('sample'),([], 'en'))
            cpu.assert_called_once_with('sample')
