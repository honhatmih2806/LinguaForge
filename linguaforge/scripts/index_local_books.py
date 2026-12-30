import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.db import connect, init_db
from backend.documents import index_document, lesson_in, ocr_image, page_image, section_in
from backend.scheduler import utcnow


def job(message, status='running'):
    with connect() as conn:
        conn.execute('INSERT OR REPLACE INTO content_jobs VALUES(?,?,?,?)', ('local-books', status, message, utcnow().isoformat()))
    print(message, flush=True)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--folder', default=str(ROOT.parent/'dataset'))
    parser.add_argument('--ocr', action='store_true')
    parser.add_argument('--workers', type=int, default=4)
    args=parser.parse_args()
    init_db()
    paths=[p for p in Path(args.folder).iterdir() if p.suffix.casefold() in ('.pdf','.pptx','.ppt')]
    for path in paths:
        try:
            doc_id, added=index_document(path)
            job(f'Indexed document {doc_id}: {path.name.encode("ascii","backslashreplace").decode()} ({"new" if added else "cached"})')
        except Exception as exc:
            job(f'Index error: {path.name.encode("ascii","backslashreplace").decode()}: {exc}')
    if not args.ocr:
        job(f'{len(paths)} source files scanned. Run with --ocr to recognize image pages.', 'done')
        return
    with connect() as conn:
        todo=[(dict(doc),dict(page)) for doc in conn.execute("SELECT * FROM documents WHERE format!='ppt' OR metadata LIKE '%rendered_pdf%'").fetchall()
              for page in conn.execute("SELECT * FROM document_pages WHERE document_id=? AND origin='empty'",(doc['id'],)).fetchall()]
    job(f'OCR: {len(todo)} pages queued.')
    def process(pair):
        doc,page=pair
        result=ocr_image(page_image(doc,page))
        with connect() as conn:
            conn.execute('''UPDATE document_pages SET text=?,origin='ocr',confidence=?,lesson=?,section=?
                WHERE document_id=? AND page_number=?''', (result['text'],result['confidence'],lesson_in(result['text']) or page['lesson'],
                                                        section_in(result['text']),doc['id'],page['page_number']))
        return doc['id'],page['page_number']
    failed=0
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        for count,future in enumerate(as_completed([pool.submit(process,p) for p in todo]),1):
            try:
                future.result()
            except Exception as exc:
                failed+=1
                job(f'OCR page failed: {exc}')
            if count%20==0 or count==len(todo):
                job(f'OCR {count}/{len(todo)} pages processed; {failed} errors.')
    job(f'Books indexed. OCR processed {len(todo)} image pages; {failed} errors.', 'done' if not failed else 'partial')


if __name__=='__main__':
    main()
