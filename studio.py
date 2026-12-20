"""Knowledge Studio • local video notes."""
from collections import deque
import platform, time
import os, json, re, subprocess, tempfile, shutil, sys
from pathlib import Path
from html import escape
from urllib.parse import urlsplit, parse_qs

ROOT = Path(os.environ.get("KNOWLEDGE_ROOT", Path(__file__).resolve().parent))
SYSTEM = ROOT / ".system"

def youtube(value):
    u = urlsplit(value)
    parts = u.path.strip('/').split('/')
    key = ''
    if u.hostname == 'youtu.be':
        key = parts[0]
    elif u.hostname in ('youtube.com','www.youtube.com','m.youtube.com','music.youtube.com'):
        if parts[0] == 'watch':
            key = parse_qs(u.query).get('v',[''])[0]
        elif parts[0] in ('shorts','live','embed') and len(parts)>1:
            key = parts[1]
    if u.scheme not in ('http','https') or not re.fullmatch(r'[\w-]{11}',key,re.ASCII):
        raise ValueError('Vlož odkaz na konkrétne YouTube video.')
    return 'https://www.youtube.com/watch?v='+key

def stamp(t):
    n=int(t)
    return f'{n//3600:02}:{n//60%60:02}:{n%60:02}'

class Progress:
    """One terminal line. Percentages follow media timestamps."""
    def __init__(self, label, total):
        self.label = label
        self.total = total or 0
        self.current = 0
        self.width = min(30, max(5, shutil.get_terminal_size().columns - 42))
        self.update(0)

    def update(self, seconds, done=False):
        self.current = max(self.current, seconds)
        if self.total > 0:
            percent = 100 if done else min(99, int(100*self.current/self.total))
            clock = stamp(self.total if done else self.current)+' / '+stamp(self.total)
        else:
            percent = 100 if done else 0
            clock = stamp(self.current)
        n = self.width*percent//100
        bar = '█'*n + '░'*(self.width-n)
        value = f'{percent:3}%' if self.total or done else '  — '
        print(f'\r{self.label} {bar} {value}  {clock}', end='\n' if done else '', flush=True)

    def finish(self):
        self.update(self.current, done=True)


def frames(video,out):
    folder=out/'screenshots'
    folder.mkdir()
    # Limit cuts to one per four seconds, with a periodic fallback.
    filt="setpts=PTS-STARTPTS,select='isnan(prev_selected_t)+gte(t-prev_selected_t,25)+gt(scene,0.22)*gte(t-prev_selected_t,4)',showinfo"
    cmd=['ffmpeg','-nostdin','-hide_banner','-nostats','-i',str(video),'-map','0:v:0','-vf',filt,'-vsync','vfr','-q:v','3',str(folder/'%06d.jpg')]
    times, tail = [], deque(maxlen=12)
    total = 0
    progress = None
    with subprocess.Popen(cmd, stderr=subprocess.PIPE, text=True, errors='replace') as proc:
        for line in proc.stderr:
            tail.append(line)
            if not total and (m := re.search(r'Duration: (\d+):(\d+):([\d.]+)',line)):
                total = int(m[1])*3600 + int(m[2])*60 + float(m[3])
            if 'Parsed_showinfo' in line and (m := re.search(r'pts_time:\s*([0-9.eE+-]+)',line)):
                times.append(float(m[1]))
                if progress is None:
                    progress = Progress('Snímky', total)
                progress.update(times[-1])
    if proc.returncode:
        raise RuntimeError(''.join(tail)[-600:])
    files=sorted(folder.glob('*.jpg'))
    if not files or len(files)!=len(times):
        raise RuntimeError('Nepodarilo sa overiť časy snímok.')
    progress.finish()
    return [dict(time=t,file=p.relative_to(out).as_posix()) for t,p in zip(times,files)]

MLX_MODEL = 'mlx-community/whisper-large-v3-mlx'


def transcribe_mlx(video):
    import mlx.core as mx
    import mlx_whisper
    from huggingface_hub import snapshot_download
    mx.set_default_device(mx.gpu)
    model = snapshot_download(repo_id=MLX_MODEL,
                              cache_dir=str(SYSTEM/'models'/'mlx'),
                              allow_patterns=['config.json', 'weights.npz'])
    started = time.monotonic()
    # verbose=False enables the native frame progress bar without splitting audio.
    raw = mlx_whisper.transcribe(str(video), path_or_hf_repo=str(model),
                                 fp16=True, task='transcribe', verbose=False)
    segments = [dict(start=s['start'], end=s['end'], text=s['text'].strip())
                for s in raw['segments']]
    print('MLX vrátane načítania modelu bez sťahovania:', stamp(time.monotonic()-started))
    return segments, raw['language']


def transcribe(video):
    apple = sys.platform == 'darwin' and platform.machine() == 'arm64'
    use_mlx = apple and os.getenv('KS_BACKEND', 'mlx') != 'cpu'
    started = time.monotonic()
    if use_mlx:
        print('MLX Whisper Large v3 · GPU · FP16')
        try:
            result = transcribe_mlx(video)
        except Exception as exc:
            print(f'MLX zlyhalo ({type(exc).__name__}): {exc}')
            print('Skúšam záložný Faster Whisper Large v3 · CPU')
            result = transcribe_cpu(video)
    else:
        print('Faster Whisper Large v3 · CPU')
        result = transcribe_cpu(video)
    elapsed = time.monotonic()-started
    print('Čas prepisu vrátane prípravy:',stamp(elapsed))
    return result


def transcribe_cpu(video):
    from faster_whisper import WhisperModel
    model=WhisperModel('large-v3',download_root=str(SYSTEM/'models'/'whisper'),device='cpu',compute_type='int8')
    try:
        segments,info=model.transcribe(str(video),vad_filter=True,task="transcribe")
    except TypeError as exc:
        if 'metadata_errors' not in str(exc):
            raise
        print('Načítavam zvuk cez FFmpeg…')
        import numpy as np
        pcm=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',str(video),
                                     '-map','0:a:0','-ac','1','-ar','16000','-f','f32le','pipe:1'])
        audio=np.frombuffer(pcm,dtype='<f4').copy()
        del pcm
        if not audio.size:
            raise ValueError('Prázdna zvuková stopa.')
        segments,info=model.transcribe(audio,vad_filter=True,task="transcribe")
    progress = Progress('Prepis', getattr(info,'duration',0))
    result = []
    for segment in segments:
        result.append(dict(start=segment.start,end=segment.end,text=segment.text.strip()))
        progress.update(segment.end)
    progress.finish()
    return result,info.language

def export(out,title,url,shots,segments,lang):
    data=dict(title=title,url=url,language=lang,frames=shots,segments=segments)
    (out/'timeline.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf8')
    (out/'transcript.txt').write_text(''.join(f"[{stamp(s['start'])}] {s['text']}\n" for s in segments),encoding='utf8')
    html=['''<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width">
    <title>Knowledge Studio</title><style>body{margin:5vw auto;padding:0 5%;max-width:1180px;background:#10151d;color:#eef3ff;font:18px/1.6 system-ui}small,a,b{color:#82dfce}article{display:grid;grid-template-columns:55% 1fr;gap:4%;border-top:1px solid #354050;padding:2em 0}img{width:100%;border-radius:8px}p{margin:0 0 .7em} @media(max-width:760px){article{display:block}}</style><small>KNOWLEDGE STUDIO</small>''',f'<h1>{escape(title)}</h1>']
    i=0
    for j,shot in enumerate(shots):
        t=shot['time']
        stop=shots[j+1]['time'] if j+1<len(shots) else float('inf')
        src=shot['file']
        link=f'{url}&amp;t={int(t)}s' if url else src
        html.append(f'<article><div><a href="{src}"><img loading="lazy" src="{src}"></a><br><a href="{link}">{stamp(t)}</a></div><div>')
        while i<len(segments) and segments[i]['start']<stop:
            s=segments[i]
            html.append(f"<p><small>{stamp(s['start'])}</small> {escape(s['text'])}</p>")
            i+=1
        html.append('</div></article>')
    (out/'index.html').write_text(''.join(html),encoding='utf8')
    return shutil.make_archive(str(out),'zip',out)

def main(value):
    job_started = time.monotonic()
    root=ROOT/'Library'/('YouTube' if value.startswith(('https://','http://')) else 'Videos')
    (ROOT/'Exports').mkdir(parents=True,exist_ok=True)
    (SYSTEM/'temp').mkdir(parents=True,exist_ok=True)
    root.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=SYSTEM/"temp") as tmp:
        url=None
        if value.startswith(('https://','http://')):
            url=youtube(value)
            key=url.split('=')[-1]
            cache=SYSTEM/'cache'/'retry'
            cache.mkdir(parents=True,exist_ok=True)
            saved=cache/(key+'.video')
            if saved.is_file():
                print('1/3  Používam video z predchádzajúceho pokusu…')
                video=saved
                title=(cache/(key+'.txt')).read_text(encoding='utf8')
            else:
                print('1/3  Sťahujem video…')
                subprocess.run(['yt-dlp','--ignore-config','--no-playlist','--match-filter','!is_live','--write-info-json','-f','bv*[height<=1080]+ba/b[height<=1080]/b','-o','source.%(ext)s',url],cwd=tmp,check=True)
                meta=json.loads((Path(tmp)/'source.info.json').read_text())
                title=meta['title']
                video=next(p for p in Path(tmp).glob('source.*') if p.suffix!='.json' and p.is_file())
                (cache/(key+'.txt')).write_text(title,encoding='utf8')
                video=video.replace(saved)
        else:
            video=Path(value).expanduser().resolve(strict=True)
            title=video.stem
        print('2/3  Prepisujem zvuk lokálne cez Whisper…')
        segments,lang=transcribe(video)
        if not segments:
            print('Nenašla sa reč. Prepis bude prázdny.')
        print('3/3  Vyberám snímky a vytváram časovú os…')
        out=Path(tempfile.mkdtemp(prefix=re.sub(r'[^\w-]+','_',title)[:55]+'-',dir=root))
        archive=export(out,title,url,frames(video,out),segments,lang)
        print('ZIP:', shutil.move(archive,ROOT/'Exports'/Path(archive).name))
        if url:
            saved.unlink(missing_ok=True)
            (cache/(key+'.txt')).unlink(missing_ok=True)
        print('Výstup:',out)
        print('Celkový čas spracovania:',stamp(time.monotonic()-job_started))
        if sys.platform=='darwin':
            subprocess.run(['open',str(out/'index.html')])

def dispatch(value):
    import shlex
    import books
    if value == ':rebuild':
        return books.rebuild(ROOT)
    if value.startswith(('https://','http://')):
        return main(value)
    if not value:
        return
    path = Path(value).expanduser()
    if not path.exists():
        parts = shlex.split(value)
        if len(parts)!=1:
            raise ValueError('Vlož jeden súbor.')
        path = Path(parts[0]).expanduser()
    path = path.resolve(strict=True)
    if path.suffix.lower() in ('.pdf','.epub','.json'):
        return books.run(path, ROOT)
    return main(str(path))


if __name__=='__main__':
    try:
        dispatch(sys.argv[1] if len(sys.argv)>1 else input('YouTube odkaz alebo pretiahni video, PDF, EPUB či JSON: ').strip())
    except (ValueError, KeyError, TypeError, OSError, RuntimeError) as exc:
        sys.exit(f'Spracovanie zlyhalo: {exc}')
