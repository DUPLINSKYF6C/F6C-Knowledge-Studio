"""Local book preparation. Keep the file locator out of exported archives."""
import json
import re
import tempfile
import zipfile
from html import escape
from pathlib import Path

import pymupdf
from context_scan import digest


def write_json(path, obj):
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding='utf8')


def outline(doc):
    sections = [dict(level=level, title=str(name), page=page)
                for level, name, page in doc.get_toc() if 1 <= page <= len(doc)]
    if not sections and doc.is_reflowable:
        for i in range(len(doc)):
            ch, pos = doc.location_from_page_number(i)
            if pos == 0:
                sections.append(dict(level=1, title=f'Oddiel {ch+1}', page=i+1))
    if not sections:
        sections = [dict(level=1, title=f'Strany {i}–{min(i+9,len(doc))}', page=i)
                    for i in range(1,len(doc)+1,10)]
    elif sections[0]['page']>1:
        sections.insert(0,dict(level=1,title='Úvodné strany',page=1))
    for i, section in enumerate(sections):
        section['end']=next((max(section['page'],s['page']-1) for s in sections[i+1:]
                             if s['level']<=section['level']),len(doc))
    return sections


def inspect_page(page, text, warnings):
    reasons, rows = [], []
    if not text.strip():
        reasons.append('bez textovej vrstvy')
    try:
        for table in page.find_tables().tables:
            rows.append(dict(page=page.number+1,rows=table.extract()))
        if rows:
            reasons.append('tabuľka')
        if any(pymupdf.Rect(im['bbox']).get_area() > page.rect.get_area()*.035
               for im in page.get_image_info()):
            reasons.append('obrázok')
        if len(page.get_drawings()) >= 5:
            reasons.append('vektorová grafika')
    except (RuntimeError, ValueError, AttributeError, IndexError, TypeError) as exc:
        warnings.append(f'Strana {page.number+1}: {type(exc).__name__}')
        reasons.append('skontrolovať vizuálne')
    if re.search(r'(?im)^\s*(table|tabuľka|figure|diagram|obrázok|fig\.)\s*\d',text):
        reasons.append('popis tabuľky alebo diagramu')
    return reasons,rows


def render(doc, folder, meta):
    sections=outline(doc)
    write_json(folder/'chapters.json',sections)
    tables=[]
    pages=[]
    warnings=[]
    with (folder/'transcript.txt').open('w',encoding='utf8') as transcript, (folder/'index.html').open('w',encoding='utf8') as html:
        title=escape(meta['title'])
        html.write(f'''<!doctype html><html lang="sk"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title><style>
body{{margin:3em auto;max-width:980px;padding:0 5%;font:17px/1.6 system-ui;color:#162338;background:#f4f6fb}}
a,small{{color:#165ac3}}article,nav{{background:white;padding:1.6em;margin:1.3em 0;border-radius:16px}}
pre{{white-space:pre-wrap;overflow-wrap:anywhere;font:16px/1.65 ui-monospace,monospace}}
img{{width:100%}}h1{{line-height:1.15}}nav a{{display:block}}
</style><small>KNOWLEDGE STUDIO　 /　 {meta['mode'].upper()}</small>
<h1>{title}</h1><p>{len(doc)} strán · {escape(meta['author'])}</p><nav id="toc">''')
        for s in sections:
            html.write(f'<a href="#p{s["page"]}">{s["page"]}　{escape(s["title"])}</a>')
        html.write('</nav>')
        for i,page in enumerate(doc,1):
            print(f'\rKniha  {i}/{len(doc)}',end='',flush=True)
            text=page.get_text('text',sort=True)
            label=f's. {i}'
            if doc.is_reflowable:
                ch,pos=doc.location_from_page_number(i-1)
                label=f'EPUB oddiel {ch+1}, obrazovka {pos+1}'
            transcript.write(f'[{label}]\n{text}\n\n')
            item=dict(page=i,label=label,has_text=bool(text.strip()))
            pages.append(item)
            html.write(f'<article id="p{i}"><a href="#toc">↑ Obsah</a>　{label}')
            html.write('<pre>'+escape(text if text.strip() else 'Bez textu. Na prepis skenu treba OCR.')+'</pre>')
            if meta['mode']!='text':
                reasons,rows=inspect_page(page,text,warnings)
                tables.extend(rows)
                if reasons or meta['mode']=='visual':
                    name=f'illustrations/{i:05}.jpg'
                    (folder/'illustrations').mkdir(exist_ok=True)
                    longest=max(page.rect.width,page.rect.height,1)
                    scale=min(3, (2200 if meta['mode']=='visual' else 1500)/longest)
                    pix=page.get_pixmap(matrix=pymupdf.Matrix(scale,scale),alpha=False)
                    pix.save(str(folder/name),jpg_quality=87)
                    item.update(image=name,reasons=reasons)
                    html.write(f'<a href="{name}"><img loading="lazy" src="{name}" alt="{label}"></a>')
            html.write('</article>')
        html.write('</html>')
    print()
    if meta['mode']!='text':
        write_json(folder/'tables.json',tables)
    meta.update(pages=pages,table_count=len(tables),warnings=warnings)
    write_json(folder/'metadata.json',meta)


def prepare(path,root,mode):
    if mode not in ('text','smart','visual'):
        raise ValueError('Neplatný režim.')
    path=path.resolve(strict=True)
    key=digest(path)
    base=root/'Library/Books'
    exports=root/'Exports'
    base.mkdir(parents=True,exist_ok=True)
    exports.mkdir(parents=True,exist_ok=True)
    with pymupdf.open(path) as doc:
        if doc.needs_pass or not len(doc):
            raise ValueError('Zamknutý alebo prázdny dokument.')
        title=(doc.metadata or {}).get('title') or path.stem
        slug=re.sub(r'[^\w-]+','_',title).strip('_')[:44] or 'Book'
        dest=base/f'{slug}-{key[:16]}-{mode}'
        if dest.exists():
            if dest.is_symlink() or not (dest/'metadata.json').is_file():
                raise ValueError('Cieľ už existuje. Skontroluj priečinok knihy.')
            old=json.loads((dest/'metadata.json').read_text(encoding='utf8'))
            if old.get('source_id')!=key or old.get('mode')!=mode:
                raise ValueError('Konflikt existujúceho importu.')
        else:
            meta=dict(kind='knowledge-book',source_id=key,mode=mode,title=title,
                      author=(doc.metadata or {}).get('author') or '',format=path.suffix.lower())
            with tempfile.TemporaryDirectory(dir=base,prefix='.import-') as tmp:
                stage=Path(tmp)/'book'
                stage.mkdir()
                render(doc,stage,meta)
                if digest(path)!=key:
                    raise ValueError('Dokument sa počas spracovania zmenil.')
                stage.rename(dest)
    # Store only a local pointer, never the source bytes.
    from books import save
    save(dest/'source.local',str(path))
    archive=exports/(dest.name+'.zip')
    if not archive.exists():
        with tempfile.TemporaryDirectory(dir=exports) as tmp:
            package=Path(tmp)/'out.zip'
            with zipfile.ZipFile(package,'w',zipfile.ZIP_DEFLATED) as z:
                for name in ['metadata.json','chapters.json','transcript.txt','index.html','tables.json']:
                    f=dest/name
                    if f.is_file() and not f.is_symlink():
                        z.write(f,name)
                if not (dest/'illustrations').is_symlink():
                    for f in sorted((dest/'illustrations').glob('*.jpg')):
                        if not f.is_symlink() and f.stem.isdigit():
                            z.write(f,f.relative_to(dest))
            package.rename(archive)
    print('Kniha:',dest)
    print('ZIP:',archive)
    info=json.loads((dest/'metadata.json').read_text(encoding='utf8'))
    blank=sum(not p['has_text'] for p in info['pages'])
    if blank:
        print(f'Strán bez textu: {blank}. Skeny potrebujú OCR.')
    if info['warnings']:
        print('Niektoré stránky treba vizuálne overiť. Pozri metadata.json.')
    return dest
