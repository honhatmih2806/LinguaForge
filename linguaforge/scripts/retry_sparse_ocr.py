import sys
from concurrent.futures import ThreadPoolExecutor,as_completed
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from backend.db import connect
from backend.documents import ocr_image,page_image


if __name__=='__main__':
    with connect() as conn:
        todo=[(dict(d),dict(p)) for d in conn.execute('SELECT * FROM documents').fetchall()
              for p in conn.execute("SELECT * FROM document_pages WHERE document_id=? AND origin='ocr' AND text=''",(d['id'],)).fetchall()]
    def process(pair):
        doc,page=pair
        result=ocr_image(page_image(doc,page))
        with connect() as conn:
            conn.execute('UPDATE document_pages SET text=?,confidence=? WHERE document_id=? AND page_number=?',
                         (result['text'],result['confidence'],doc['id'],page['page_number']))
        return bool(result['text'])
    recovered=0
    with ThreadPoolExecutor(max_workers=4) as pool:
        for index,future in enumerate(as_completed([pool.submit(process,p) for p in todo]),1):
            recovered+=int(future.result())
            if index%40==0 or index==len(todo):
                print(f'Sparse OCR {index}/{len(todo)}; {recovered} pages recovered.',flush=True)
