"""Local book notes. Raw page text stays in memory."""
import techniques
import hashlib
import json
import os
import re
import sqlite3
import tempfile
from collections import Counter
from pathlib import Path

GROUPS = ('General', 'Photoshop', 'Blender')


def extract(path):
    import pymupdf
    entries = []
    skipped = 0
    with pymupdf.open(path) as doc:
        if doc.needs_pass:
            raise ValueError('Kniha je zamknutá. Použi prístupnú kópiu.')
        title = (doc.metadata or {}).get('title') or path.stem
        for i, page in enumerate(doc):
            where = f's. {i+1}'
            if path.suffix.lower() == '.epub':
                ch, pos = doc.location_from_page_number(i)
                where = f'EPUB oddiel {ch+1}, obrazovka {pos+1}'
            text = page.get_text(sort=True).strip()
            if not text:
                skipped += 1
            for line in re.split(r'(?<=[.!?])\s+|\n\s*\n', text):
                line = ' '.join(line.split())
                if 30 <= len(line) <= 460 and sum(c.isalpha() for c in line) > len(line)*.55:
                    entries.append((where, line))
    if skipped:
        print(f'Strán bez textu: {skipped}. Skeny vyžadujú OCR.')
    if not entries:
        raise ValueError('Žiadne vhodné vety. Pri skene najskôr použi OCR.')
    return title, entries


def select(entries, limit=12):
    # Rank by repeated terms, then spread the budget across the book.
    vocab = [set(re.findall(r'[^\W\d_]{5,}', s.casefold())) for _, s in entries]
    freq = Counter(w for words in vocab for w in words)
    scores = [sum(min(freq[w], 30) for w in words) / max(1,len(words))**.6
              for words in vocab]
    chosen = []
    n = len(entries)
    blocks = min(n, limit)
    for k in range(blocks):
        indices = range(k*n//blocks, (k+1)*n//blocks)
        for i in sorted(indices, key=scores.__getitem__, reverse=True):
            if any(entries[i][1].casefold() == entries[j][1].casefold() or
                   (vocab[i] and len(vocab[i]&vocab[j]) > .75*len(vocab[i]|vocab[j]))
                   for j in chosen):
                continue
            chosen.append(i)
            break
    return [dict(location=entries[i][0], text=entries[i][1]) for i in chosen]


def save(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf8', dir=path.parent, delete=False) as f:
        f.write(text)
    os.replace(f.name, path)


def rebuild(root):
    db = root/'.system/database/books.sqlite'
    db.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(db)
    try:
        with con:
            con.execute('CREATE TABLE IF NOT EXISTS notes (category, title, tags, location, body)')
            con.execute('DELETE FROM notes')
            techniques.prepare(con)
            for group in GROUPS:
                manual = ['# '+group+' · poznámky']
                for file in sorted((root/'Knowledge'/group).glob('book-*.json')):
                    data = json.loads(file.read_text(encoding='utf8'))
                    if not data['notes']:
                        continue
                    title, tags = data['title'], ', '.join(data['tags'])
                    manual.append(f'## {title}\n\n{tags}')
                    for note in data['notes']:
                        loc, body = note['location'], note['text']
                        details = techniques.index(con,root,file,note,title)
                        manual.append(f'- **{details}** — {body} ({loc})')
                        con.execute('INSERT INTO notes VALUES (?,?,?,?,?)',(group,title,tags,loc,body))
                if len(manual)>1 or (root/'Manuals'/f'{group}.generated.md').exists():
                    save(root/'Manuals'/f'{group}.generated.md', '\n\n'.join(manual)+'\n')
    finally:
        con.close()


def store(root, data):
    group = data['category']
    if group not in GROUPS or not isinstance(data['title'],str) or not data['title'].strip():
        raise ValueError('Skontroluj kategóriu a názov.')
    if not isinstance(data['tags'],list) or not all(isinstance(t,str) for t in data['tags']):
        raise ValueError('Tagy musia byť zoznam textov.')
    clean = []
    for note in data['notes']:
        if not all(isinstance(note[k],str) and note[k].strip() for k in ('location','text')):
            raise ValueError('Chýba zdroj alebo text poznámky.')
        item = {k:note[k].strip() for k in ('location','text')}
        if item not in clean:
            clean.append(item)
    if not clean:
        return
    record = dict(title=data['title'], category=group, tags=data['tags'], notes=clean,
                  status='selected-unverified')
    content = json.dumps(record, ensure_ascii=False, indent=2)
    key = hashlib.sha256(content.encode()).hexdigest()[:24]
    dest = root/'Knowledge'/group/f'book-{key}.json'
    source_id = data.get('source_id')
    if source_id is not None:
        if not isinstance(source_id,str) or not re.fullmatch('[a-f0-9]{64}',source_id):
            raise ValueError('Neplatný odtlačok zdroja.')
        dest = root/'Knowledge'/group/f'book-{source_id}.json'
        content = json.dumps(dict(data,status='selected-unverified'),ensure_ascii=False,indent=2)
        if dest.exists() and json.loads(dest.read_text(encoding='utf8')) != json.loads(content):
            raise ValueError(f'Zdroj už má iné poznámky. Pôvodný súbor zostal zachovaný: {dest}')
    if not dest.exists():
        save(dest,content)
    rebuild(root)
    print('Poznámky:',dest)
    print('Manuál:',root/'Manuals'/f'{group}.generated.md')


def run(path, root):
    if path.suffix.lower()=='.json':
        data = json.loads(path.read_text(encoding='utf8'))
        print(data['title'], data['category'], len(data['notes']), 'poznámok')
        if input('Importovať poznámky? [a/N] ').strip().lower()=='a':
            store(root,data)
        return
    title, entries = extract(path)
    options = select(entries)
    print(title, '· návrhy viet zo zdroja, bez overenia')
    for i, note in enumerate(options,1):
        print(f"{i}. [{note['location']}] {note['text']}")
    choice = input('Uložiť čísla oddelené čiarkou, * pre všetky, Enter zruší: ').strip()
    if not choice:
        return
    ids = list(range(1,len(options)+1)) if choice=='*' else [int(x) for x in choice.split(',')]
    if not all(1<=i<=len(options) for i in ids):
        raise ValueError('Neplatné číslo poznámky.')
    group = input('General [Enter], Photoshop [p], Blender [b]: ').strip().lower()
    tags = input('Tagy oddelené čiarkou, napr. lifestyle, prompting: ')
    store(root,dict(title=title, category={'':'General','p':'Photoshop','b':'Blender'}[group],
                    tags=[x.strip() for x in tags.split(',') if x.strip()],
                    notes=[options[i-1] for i in ids]))
