import json
import sqlite3
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from backend.db import connect
from backend.scheduler import utcnow


if __name__=='__main__':
    with connect() as conn:
        report={'created_at':utcnow().isoformat()}
        report['totals']={name:conn.execute(f'SELECT count(*) FROM {table}').fetchone()[0] for name,table in
            [('items','items'),('questions','questions'),('books','documents'),('pages','document_pages'),
             ('dictionary_entries','dictionary_entries'),('audio_tracks','audio_tracks'),('practice_sets','exam_sets'),
             ('web_resource_links','web_resources')]}
        report['resources_by_category']={r['category']:r['n'] for r in conn.execute('SELECT category,count(*) n FROM web_resources GROUP BY category')}
        report['items_by_level']={r['level']:r['n'] for r in conn.execute('SELECT level,count(*) n FROM items GROUP BY level')}
        report['items_by_type']={r['type']:r['n'] for r in conn.execute('SELECT type,count(*) n FROM items GROUP BY type')}
        report['sources']=[{**dict(row),'linked_entries':conn.execute('SELECT count(*) FROM item_sources WHERE source_id=?',(row['id'],)).fetchone()[0]}
                           for row in conn.execute('SELECT * FROM data_sources')]
        report['ocr']={'processed_pages':conn.execute("SELECT count(*) FROM document_pages WHERE origin='ocr'").fetchone()[0],
                       'nonempty_ocr_pages':conn.execute("SELECT count(*) FROM document_pages WHERE origin='ocr' AND length(text)>0").fetchone()[0],
                       'pending_pages':conn.execute("SELECT count(*) FROM document_pages WHERE origin='empty'").fetchone()[0],
                       'recognized_characters':conn.execute('SELECT sum(length(text)) FROM document_pages').fetchone()[0]}
        report['documents']=[dict(r) for r in conn.execute('SELECT id,title,filename,format,level,lesson,category,page_count,sha256 FROM documents ORDER BY id')]
        report['history']={name:conn.execute(f'SELECT count(*) FROM {name}').fetchone()[0] for name in ['review_states','review_logs','exam_results']}
        report['kanjivg_files']=len(list((ROOT/'frontend/public/kanji').glob('*.svg')))
    backups=sorted((ROOT/'data/backups').glob('before-expansion-*.db'))
    if backups:
        with sqlite3.connect(backups[-1]) as backup:
            original={name:backup.execute(f'SELECT count(*) FROM {name}').fetchone()[0] for name in ['review_states','review_logs','exam_results']}
        report['before_expansion_history']=original
        report['history_counts_preserved']=all(report['history'][name]>=count for name,count in original.items())
    report['limits']=['Audio files must be uploaded by the user; none fetched from textbook sites.',
        'Local book exercise pages use saved answers and self-rating; missing answer keys are not invented.',
        'Generated practice sets are not official JLPT exams.',
        'Minna I community vocabulary is CC BY-NC 4.0, for noncommercial use.',
        'Minna II word/chapter links are automatically recognized from supplied vocabulary pages, not a verified complete inventory.',
        'Every page of the supplied files is indexed; unavailable books/exercise volumes were not downloaded.',
        'Tieng Nhat Don Gian index contains public link metadata only; no protected exam/lesson bodies, books or audio were copied.']
    audit=ROOT/'data/resource-index/latest-audit.json'
    if audit.exists():
        resource_audit=json.loads(audit.read_text(encoding='utf-8'))
        report['resource_index']={'collection_pages_checked':len(resource_audit['visited']),
            'errors':resource_audit['errors'],'finished_at':resource_audit['finished_at'],'mode':'links only'}
    output=ROOT/'data/CONTENT_REPORT.json'
    output.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'totals':report['totals'],'ocr':report['ocr'],'items_by_type':report['items_by_type'],
                      'history_counts_preserved':report.get('history_counts_preserved')},ensure_ascii=True),flush=True)
