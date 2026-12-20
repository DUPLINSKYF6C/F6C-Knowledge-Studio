"""Per-technique review state. Never write into source documents."""
from datetime import date
import hashlib
import json
import re
import sqlite3

NEXT = {
    'Extracted': ('Reviewed','Rejected','Deprecated'),
    'Reviewed': ('Tested','Rejected','Deprecated'),
    'Tested': ('Approved','Reviewed','Rejected','Deprecated'),
    'Approved': ('Reviewed','Deprecated'),
    'Rejected': ('Reviewed',),
    'Deprecated': ('Reviewed',),
}


def key(file, note):
    parts = [file.parent.name, file.name, note['location'], note['text']]
    return hashlib.sha256(json.dumps(parts,ensure_ascii=False).encode()).hexdigest()


def path(root, uid):
    if not re.fullmatch('[a-f0-9]{64}',uid):
        raise ValueError('Neplatné ID techniky.')
    return root/'Knowledge'/'Reviews'/(uid+'.json')


def read(root, uid):
    p = path(root,uid)
    if p.exists():
        record=json.loads(p.read_text(encoding='utf8'))
        if record['status'] not in NEXT or record['id'] != uid:
            raise ValueError(f'Chybné hodnotenie {p}')
        return record
    return dict(id=uid,status='Extracted',difficulty=None,software_version=None,
                automation_possible=None,test_results=[],related_techniques=[],
                last_verified=None,history=[])


def change(root,uid,target,*,result='',reason='',confirm=False,**fields):
    from books import save
    data=read(root,uid)
    prev=data['status']
    if target not in NEXT[prev]:
        raise ValueError(f'Nepovolená zmena {prev} → {target}')
    if target=='Approved' and confirm is not True:
        raise ValueError('Schválenie vyžaduje výslovné potvrdenie.')
    if target in ('Rejected','Deprecated') and not reason.strip():
        raise ValueError('Doplň dôvod.')
    if set(fields)-{'difficulty','software_version','automation_possible','related_techniques'}:
        raise ValueError('Neznámy údaj.')
    if fields.get('software_version',data['software_version']) != data['software_version']:
        data['last_verified']=None
    data.update(fields)
    if data['difficulty'] not in (None,'easy','medium','hard'):
        raise ValueError('Zvoľ easy, medium alebo hard.')
    if data['automation_possible'] is not None and type(data['automation_possible']) is not bool:
        raise ValueError('Neplatná automatizácia.')
    today=date.today().isoformat()
    if target=='Tested':
        if not result.strip():
            raise ValueError('Doplň konkrétny výsledok testu.')
        data['test_results'].append(dict(date=today,result=result.strip(),version=data['software_version']))
        data['last_verified']=today
    elif result.strip():
        data['test_results'].append(dict(date=today,result=result.strip(),version=data['software_version']))
    data['status']=target
    data['history'].append(dict(date=today,previous=prev,status=target,reason=reason.strip()))
    save(path(root,uid),json.dumps(data,ensure_ascii=False,indent=2))


def prepare(db):
    db.execute("""CREATE TABLE IF NOT EXISTS techniques (
        id TEXT PRIMARY KEY, category TEXT, title TEXT, location TEXT, body TEXT,
        status TEXT, difficulty TEXT, software_version TEXT, automation_possible INTEGER,
        test_results TEXT, related_techniques TEXT, last_verified TEXT)""")
    db.execute('DELETE FROM techniques')


def index(db,root,file,note,title):
    uid=key(file,note)
    d=read(root,uid)
    db.execute('INSERT OR IGNORE INTO techniques VALUES (?,?,?,?,?,?,?,?,?,?,?,?)',
               (uid,file.parent.name,title,note['location'],note['text'],d['status'],
                d['difficulty'],d['software_version'],d['automation_possible'],
                json.dumps(d['test_results'],ensure_ascii=False),
                json.dumps(d['related_techniques'],ensure_ascii=False),d['last_verified']))
    details=[d['status'],d['difficulty'],d['software_version'],d['last_verified']]
    if d['automation_possible'] is not None:
        details.append('Automatizácia: '+('áno' if d['automation_possible'] else 'nie'))
    if d['related_techniques']:
        details.append('Súvisí: '+', '.join(d['related_techniques']))
    if d['test_results']:
        last=d['test_results'][-1]
        details.append('Posledný test ('+(last['version'] or 'verzia neurčená')+'): '+last['result'])
    if d['history']:
        details.append(d['history'][-1]['reason'])
    return ' · '.join(filter(None,details))


def review(root):
    from books import rebuild
    rebuild(root)
    db=sqlite3.connect(root/'.system/database/books.sqlite')
    try:
        rows=db.execute('SELECT id,category,title,location,body,status FROM techniques ORDER BY category,title,location,id').fetchall()
    finally:
        db.close()
    if not rows:
        print('Zatiaľ nemáš žiadne poznámky.')
        return
    for i,(_,group,title,loc,body,status) in enumerate(rows,1):
        print(f'{i}. [{status}] {group} · {title[:35]} · {loc[:12]} · {body[:65]}')
    choice=input('Číslo techniky (Enter ukončí): ').strip()
    if not choice:
        return
    n=int(choice)
    if not 1<=n<=len(rows):
        raise ValueError('Neplatné číslo.')
    uid,_,_,loc,body,status=rows[n-1]
    d=read(root,uid)
    print(loc,body,json.dumps(d,ensure_ascii=False,indent=2),sep='\n')
    options=NEXT[status]
    target=input('Nový stav ('+', '.join(options)+', Enter zruší): ').strip().capitalize()
    if not target:
        return
    if target not in options:
        raise ValueError('Neplatný stav.')
    fields={}
    if target in ('Reviewed','Tested'):
        print('Enter zachová pôvodnú hodnotu.')
        level=input('Náročnosť (easy/medium/hard): ').strip().lower()
        version=input('Softvér a verzia: ').strip()
        auto=input('Dá sa automatizovať? (a/n/?): ').strip().lower()
        related=input('Súvisiace názvy alebo ID oddelené čiarkou: ').strip()
        if level:
            fields['difficulty']=level
        if version:
            fields['software_version']=version
        if auto:
            if auto not in ('a','n','?'):
                raise ValueError('Zvoľ a, n alebo ?.')
            fields['automation_possible']={'a':True,'n':False,'?':None}[auto]
        if related:
            fields['related_techniques']=[s.strip() for s in related.split(',') if s.strip()]
    if target=='Tested':
        fields['result']=input('Čo bolo otestované a s akým výsledkom? ')
    elif target=='Approved':
        fields['confirm']=input('Pre schválenie napíš SCHVALUJEM: ').strip()=='SCHVALUJEM'
    elif target in ('Rejected','Deprecated'):
        fields['reason']=input('Dôvod: ')
        if target=='Rejected':
            fields['result']=input('Výsledok testu, ak prebehol: ')
    change(root,uid,target,**fields)
    rebuild(root)
    print('Uložené:',target)
