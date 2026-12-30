"""Read-only checks for centralized raw files, exports, original books and preserved history."""
import hashlib
import json
import sqlite3
import sys
from pathlib import Path
from urllib.request import urlopen

ROOT=Path(__file__).resolve().parents[1]
DATASET=ROOT.parent/'dataset'
sys.path.insert(0,str(ROOT))
from backend.db import connect
from backend.scheduler import utcnow


def digest(path):
    with path.open('rb') as source:return hashlib.file_digest(source,'sha256').hexdigest()


if __name__=='__main__':
    manifest=json.loads((DATASET/'manifest.json').read_text(encoding='utf-8'))
    for entry in manifest['entries']:
        path=DATASET/entry['path']
        assert path.is_file(),path
        assert path.stat().st_size==entry['bytes'] and digest(path)==entry['sha256'],path
    for link in manifest['storage_links']:
        assert (ROOT/link['app_path']).resolve()==(DATASET/link['dataset_path']).resolve(),link
    export_counts={}
    for file in sorted((DATASET/'exports').glob('*.jsonl')):
        count=0
        with file.open(encoding='utf-8') as lines:
            for line in lines:json.loads(line);count+=1
        export_counts[file.stem]=count
    with connect() as current:
        documents=current.execute('SELECT * FROM documents ORDER BY id').fetchall()
        for doc in documents:
            path=Path(doc['path'])
            assert path.is_file() and path.resolve().is_relative_to(DATASET.resolve()),doc['id']
            assert digest(path)==doc['sha256'],doc['id']
        for table,count in export_counts.items():assert current.execute('SELECT count(*) FROM '+table).fetchone()[0]==count,table
        assert current.execute('PRAGMA quick_check').fetchone()[0]=='ok'
        backup=sorted((ROOT/'data/backups').glob('before-dataset-*.db'))[-1]
        history={}
        with sqlite3.connect(backup) as before:
            for table in ('review_states','review_logs','exam_results','document_answers','resource_progress'):
                expected={tuple(r) for r in before.execute('SELECT * FROM '+table)}
                actual={tuple(r) for r in current.execute('SELECT * FROM '+table)}
                history[table]=expected==actual
                assert history[table],table
        original=documents[0]
    with urlopen('http://127.0.0.1:8001/documents/'+str(original['id'])+'/file',timeout=30) as response:
        assert hashlib.file_digest(response,'sha256').hexdigest()==original['sha256']
    result={'created_at':utcnow().isoformat(),'dataset':str(DATASET),'manifest_files_verified':manifest['files'],
            'original_books_verified':len(documents),'compatibility_links_verified':len(manifest['storage_links']),
            'export_counts':export_counts,'history_and_answers_unchanged':history,'sqlite_quick_check':'ok',
            'original_download_api':'hash matches original'}
    (ROOT/'data/DATASET_REPORT.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(result,ensure_ascii=True))
