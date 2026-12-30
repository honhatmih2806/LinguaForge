"""Centralize raw assets without changing their bytes or breaking existing app paths."""
import argparse
import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
DATASET=ROOT.parent/'dataset'
sys.path.insert(0,str(ROOT))
from backend.db import connect
from backend.scheduler import utcnow

FOLDERS=[
    ('data/sources','sources'),
    ('frontend/public/kanji','kanjivg'),
    ('data/imports','uploads/documents'),
    ('data/media','uploads/audio'),
    ('data/inbox','inbox'),
    ('data/resource-index','web-index'),
]
EXPORT_TABLES=['items','questions','data_sources','item_sources','exam_sets','exam_set_questions',
               'documents','document_pages','web_resources']


def digest(path):
    with path.open('rb') as file:
        return hashlib.file_digest(file,'sha256').hexdigest()


def centralize(source,target):
    # Resolve and check both endpoints before a directory rename. Never replace a target.
    assert source.parent.resolve().is_relative_to(ROOT),source
    assert target.resolve().is_relative_to(DATASET.resolve()),target
    if source.exists() and source.resolve()==target.resolve():
        return 'already linked'
    if target.exists():
        raise RuntimeError(f'Target already exists; no files replaced: {target}')
    if not source.is_dir():
        raise RuntimeError(f'Missing source folder: {source}')
    target.parent.mkdir(parents=True,exist_ok=True)
    before={p.relative_to(source).as_posix():digest(p) for p in source.rglob('*') if p.is_file()}
    source.rename(target)
    try:
        if os.name=='nt':
            quote=lambda value:"'"+str(value).replace("'","''")+"'"
            command=f'New-Item -ItemType Junction -Path {quote(source)} -Target {quote(target)} | Out-Null'
            subprocess.run(['powershell','-NoProfile','-Command',command],check=True,capture_output=True)
        else:
            source.symlink_to(target,target_is_directory=True)
    except Exception:
        if not source.exists():target.rename(source)
        raise
    after={p.relative_to(target).as_posix():digest(p) for p in target.rglob('*') if p.is_file()}
    if before!=after:raise RuntimeError(f'Checksum mismatch: {target}')
    return f'{len(after)} files verified'


def relocate_books():
    changed=0
    with connect() as conn:
        for row in conn.execute('SELECT id,path,filename,sha256 FROM documents').fetchall():
            original=DATASET/row['filename']
            if not original.is_file():
                if not Path(row['path']).is_file():raise RuntimeError(f'Missing original document {row["id"]}')
                continue
            if digest(original)!=row['sha256']:raise RuntimeError(f'Book checksum mismatch: {original.name}')
            if row['path']!=str(original.resolve()):
                conn.execute('UPDATE documents SET path=? WHERE id=?',(str(original.resolve()),row['id']))
                changed+=1
    return changed


def export_content():
    folder=DATASET/'exports';folder.mkdir(exist_ok=True)
    counts={}
    with connect() as conn:
        for table in EXPORT_TABLES:
            count=0
            target=folder/(table+'.jsonl')
            temporary=target.with_suffix('.jsonl.tmp')
            with temporary.open('w',encoding='utf-8',newline='\n') as output:
                for row in conn.execute('SELECT * FROM '+table+' ORDER BY 1'):
                    output.write(json.dumps(dict(row),ensure_ascii=False)+'\n');count+=1
            temporary.replace(target);counts[table]=count
    (folder/'schema-and-rights.json').write_text(json.dumps({
        'created_at':utcnow().isoformat(),'format':'UTF-8 JSON Lines; one SQLite row per line',
        'tables':counts,'relations':'item_sources.item_id -> items.id; item_sources.source_id -> data_sources.id; exam_set_questions.question_id -> questions.id',
        'rights':'Each source retains its license. See data_sources.jsonl and ../sources for license files. Local books remain user-provided material.',
        'generated':'questions and exam sets contain template exercises, not official JLPT exams.',
        'web_resources':'URL metadata only; no remote article bodies, exams, ebooks or audio.',
        'history':'Review history, answers, personal notes and resource progress are excluded from these content exports; the live SQLite database remains in linguaforge/data.'
    },ensure_ascii=False,indent=2),encoding='utf-8')
    return counts


def write_manifest():
    entries=[]
    for path in sorted(DATASET.rglob('*')):
        if not path.is_file() or path==DATASET/'manifest.json':continue
        relative=path.relative_to(DATASET).as_posix()
        kind=('user-original' if '/' not in relative and path.suffix.lower() in ('.pdf','.ppt','.pptx')
              else 'licensed-source' if relative.startswith(('sources/','kanjivg/'))
              else 'derived-export' if relative.startswith('exports/')
              else 'demo-fixture' if relative.startswith('demo-fixtures/')
              else 'upload-or-support-file')
        entries.append({'path':relative,'bytes':path.stat().st_size,'sha256':digest(path),'kind':kind})
    report={'created_at':utcnow().isoformat(),'root':str(DATASET),'files':len(entries),
            'total_bytes':sum(p['bytes'] for p in entries),'entries':entries,
            'storage_links':[{'app_path':a,'dataset_path':b} for a,b in FOLDERS],
            'note':'Folder junctions preserve application paths; the physical raw files live in dataset. Build artifacts and OCR caches are derived files in the app folder.'}
    (DATASET/'manifest.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    return {'files':report['files'],'bytes':report['total_bytes']}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--apply',action='store_true',help='Move raw folders, create compatibility links, fix verified document paths and export content.')
    parser.add_argument('--refresh-exports',action='store_true',help='Rebuild content exports and checksum manifest without moving anything.')
    args=parser.parse_args()
    if not (args.apply or args.refresh_exports):
        print(json.dumps({'dataset':str(DATASET),'folders':FOLDERS,'action':'Use --apply to centralize, or --refresh-exports to update snapshots.'}));return
    DATASET.mkdir(exist_ok=True)
    if args.apply:
        backup=ROOT/'data/backups'/('before-dataset-'+utcnow().strftime('%Y%m%d-%H%M%S')+'.db')
        backup.parent.mkdir(exist_ok=True)
        with connect() as current,sqlite3.connect(backup) as target:current.backup(target)
        for app_path,dataset_path in FOLDERS:
            print(app_path+': '+centralize(ROOT/app_path,DATASET/dataset_path),flush=True)
        print('Verified book paths updated: '+str(relocate_books()),flush=True)
        for app_path,dataset_path in [('data/seed.csv','seeds/seed.csv'),('data/minna-page-map.json','mappings/minna-page-map.json')]:
            target=DATASET/dataset_path;target.parent.mkdir(exist_ok=True)
            shutil.copy2(ROOT/app_path,target)
        fixtures=DATASET/'demo-fixtures';fixtures.mkdir(exist_ok=True)
        for source in (ROOT/'frontend/e2e/fixtures').iterdir():
            if source.is_file():shutil.copy2(source,fixtures/source.name)
    print(json.dumps({'exports':export_content(),'manifest':write_manifest()}),flush=True)


if __name__=='__main__':main()
