"""Local book notes. Source packages and reviewed notes are separate."""
import techniques
import hashlib
import json
import os
import re
import sqlite3
import tempfile
import subprocess
import sys
from pathlib import Path

GROUPS = ('General', 'Photoshop', 'Blender')


def open_viewer(folder):
    if sys.platform == 'darwin':
        subprocess.run(['open',str(folder/'index.html')],check=False)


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
    from book_import import prepare
    modes={'1':'text','2':'smart','3':'visual','':'smart'}
    print('1  Text only · text a kapitoly')
    print('2  Smart · text, tabuľky a vybrané náhľady (Enter)')
    print('3  Visual · text a náhľad každej strany')
    while True:
        choice=input('Režim 1/2/3, q zruší: ').strip().lower()
        if choice=='q':
            return
        if choice in modes:
            folder=prepare(path,root,modes[choice])
            open_viewer(folder)
            return folder
        print('Zadaj číslo 1, 2 alebo 3.')
