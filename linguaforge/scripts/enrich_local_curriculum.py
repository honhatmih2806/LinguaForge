"""Link recognized local-book words to dictionary entries. Never invent missing textbook text."""
import json
import re
import sys
import unicodedata
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from backend.db import connect,init_db
from backend.documents import section_in
from backend.generator import tokenizer
from backend.scheduler import utcnow


def kana(text):
    return ''.join(chr(ord(c)-0x60) if 'ァ'<=c<='ヶ' else c for c in text)


def compact(text):
    return re.sub(r'(?<=[\u3040-\u30ff\u4e00-\u9fff])\s+(?=[\u3040-\u30ff\u4e00-\u9fff])','',unicodedata.normalize('NFKC',text))


def main():
    init_db()
    linked=set()
    map_file=ROOT/'data/minna-page-map.json'
    page_maps={m['sha256']:m['chapters'] for m in json.loads(map_file.read_text(encoding='utf-8'))} if map_file.exists() else {}
    with connect() as conn:
        conn.execute('INSERT OR REPLACE INTO data_sources VALUES(?,?,?,?,?,?,?)',
            ('local-minna','Từ tìm thấy trong tài liệu Minna của bạn','','User-provided documents; source dictionary licenses retained',
             'Automatic links from local OCR/native text to known dictionary words. These are recognized words in a lesson, not a verified complete new-vocabulary list.',
             'Your supplied local books and slides. Definitions are retained from the linked dictionary entries; chapter links are automatic and can be checked against source pages.','local-ocr-v2'))
        # Rebuild only these derived automatic links. Item IDs and review history stay intact.
        conn.execute("DELETE FROM item_sources WHERE source_id='local-minna'")
        by_word={}
        for item in conn.execute("SELECT id,japanese,reading FROM items WHERE type='vocab'"):
            by_word.setdefault(item['japanese'],[]).append(dict(item))
        for doc in conn.execute("SELECT * FROM documents WHERE level='N4'").fetchall():
            current=doc['lesson']
            main_book='honsatsu' in doc['filename'].casefold() or 'minna' in doc['filename'].casefold()
            for page in conn.execute('SELECT * FROM document_pages WHERE document_id=? ORDER BY page_number',(doc['id'],)).fetchall():
                text=compact(page['text'])
                headers=set(re.findall(r'第\s*([2-5][0-9])\s*課',text[:900]))
                if len(headers)==1 and (not main_book or page['page_number']>=15):
                    detected=next(iter(headers))
                    if 26<=int(detected)<=50:
                        current=detected
                if doc['sha256'] in page_maps:
                    chapter=next((m['lesson'] for m in page_maps[doc['sha256']] if m['start']<=page['page_number']<=m['end']),'')
                else:
                    chapter=doc['lesson'] or current
                if not page['reviewed']:
                    conn.execute('UPDATE document_pages SET lesson=? WHERE document_id=? AND page_number=?',
                                 (chapter,doc['id'],page['page_number']))
                if not chapter or not chapter.isdigit() or not 26<=int(chapter)<=50:
                    continue
                section=section_in(text)
                if doc['category']=='workbook' and section=='reference':
                    section='exercise'
                if not page['reviewed']:
                    conn.execute('UPDATE document_pages SET lesson=?,section=? WHERE document_id=? AND page_number=?',
                        (chapter,section,doc['id'],page['page_number']))
                vocabulary_page=doc['category']=='vocabulary'
                if doc['sha256'] in page_maps and doc['category']=='grammar':
                    vocabulary_page=any(m['start']<=page['page_number']<=m['start']+1 for m in page_maps[doc['sha256']])
                if not vocabulary_page:
                    continue
                if len(text)<3:
                    continue
                for token in tokenizer().tokenize(text):
                    alternatives=set([token.surface(),token.dictionary_form()])
                    for word in alternatives:
                        matches=by_word.get(word,[])
                        if not matches:
                            continue
                        exact=[i for i in matches if kana(token.reading_form()) in [kana(r) for r in i['reading'].split('|')]]
                        matched=exact or (matches if len(matches)==1 else [])
                        for item in matched:
                            external=f'lesson/{chapter}/item/{item["id"]}'
                            if external in linked:
                                continue
                            linked.add(external)
                            meta={'document_id':doc['id'],'page':page['page_number'],'method':'Sudachi exact surface/dictionary form',
                                  'quality':'Automatically linked; inspect the source page.'}
                            conn.execute('INSERT OR IGNORE INTO item_sources VALUES(?,?,?,?,?,?)',
                                (item['id'],'local-minna',external,'N4',chapter,json.dumps(meta,ensure_ascii=False)))
        report={r['lesson']:r['n'] for r in conn.execute("SELECT lesson,count(DISTINCT item_id) n FROM item_sources WHERE source_id='local-minna' GROUP BY lesson")}
        conn.execute('INSERT OR REPLACE INTO content_jobs VALUES(?,?,?,?)',('minna-chapters','done',f'{len(linked)} word/chapter links from user-provided content; not an official vocabulary inventory.',utcnow().isoformat()))
    (ROOT/'data/local_curriculum_report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'Local Minna: {len(linked)} recognized word/chapter links; {len(report)} chapters.',flush=True)


if __name__=='__main__':
    main()
