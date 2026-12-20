"""Read-only inventory for local agents. Never follow symlinks."""
import hashlib
import json
import os
from pathlib import Path


def files(base):
    if base.is_symlink() or not base.is_dir():
        return
    for parent, dirs, names in os.walk(base):
        dirs[:] = sorted(d for d in dirs if not d.startswith('.') and not (Path(parent)/d).is_symlink())
        for name in sorted(names):
            p = Path(parent)/name
            if not name.startswith('.') and not p.is_symlink() and p.is_file():
                yield p


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def scan(root):
    done, seen, sizes = set(), {}, {}
    result = dict(sources=[], incomplete=[], duplicate_exports=[], invalid_records=[])
    for p in files(root/'Knowledge'):
        if p.match('book-*.json'):
            try:
                item = json.loads(p.read_text(encoding='utf8'))
                if not isinstance(item,dict) or not isinstance(item.get('notes'),list):
                    raise ValueError()
                if item.get('source_id') and p.name == f"book-{item['source_id']}.json":
                    done.add(item['source_id'])
            except (ValueError,TypeError):
                result['invalid_records'].append(str(p.relative_to(root)))
    library = root/'Library'
    if library.is_dir() and not library.is_symlink():
        for area in ('YouTube','Videos'):
            base=library/area
            if not base.is_dir() or base.is_symlink():
                continue
            for folder in sorted(base.iterdir()):
                if folder.is_symlink() or not folder.is_dir() or folder.name.startswith('.'):
                    continue
                if any((folder/f).is_symlink() or not (folder/f).is_file()
                       for f in ('timeline.json','transcript.txt','index.html')):
                    result['incomplete'].append(str(folder.relative_to(root)))
    for p in files(library):
        area=p.relative_to(library).parts[0]
        if area in ('YouTube','Videos'):
            if p.name!='timeline.json' or str(p.parent.relative_to(root)) in result['incomplete']:
                continue
        elif p.suffix.lower() not in ('.pdf','.epub','.txt','.md','.html','.docx','.json'):
            continue
        key=digest(p)
        path=str(p.relative_to(root))
        state='processed' if key in done else 'duplicate' if key in seen else 'new'
        result['sources'].append(dict(path=path,source_id=key,state=state))
        seen[key]=path
    for p in files(root/'Exports'):
        if p.suffix.lower()=='.zip':
            sizes.setdefault(p.stat().st_size,[]).append(p)
    for size, paths in sizes.items():
        if len(paths)<2:
            continue
        by_hash={}
        for p in paths:
            first=by_hash.setdefault(digest(p),p)
            if first!=p and not first.samefile(p):
                result['duplicate_exports'].append(dict(keep=str(first.relative_to(root)),
                    candidate=str(p.relative_to(root)),bytes=size))
    return result


if __name__=='__main__':
    print(json.dumps(scan(Path(os.getenv('KNOWLEDGE_ROOT',os.getcwd()))),ensure_ascii=False,indent=2))
