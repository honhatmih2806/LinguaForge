import json
import subprocess
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import pymupdf
from backend.db import connect
from backend.documents import CACHE,guess_info


if __name__=='__main__':
    plan=[]
    with connect() as conn:
        for row in conn.execute("SELECT * FROM documents WHERE format IN ('ppt','pptx')"):
            directory=CACHE/row['sha256'][:20]
            directory.mkdir(parents=True,exist_ok=True)
            plan.append({'id':row['id'],'path':row['path'],'output':str(directory/'original-render.pdf')})
    plan_path=ROOT/'data/powerpoint-render-plan.json'
    plan_path.write_text(json.dumps(plan,ensure_ascii=False),encoding='utf-8')
    subprocess.run(['powershell','-NoProfile','-ExecutionPolicy','Bypass','-File',str(ROOT/'scripts/render_powerpoint.ps1'),'-Plan',str(plan_path)],check=True)
    with connect() as conn:
        for entry in plan:
            if not Path(entry['output']).exists():
                continue
            doc=conn.execute('SELECT * FROM documents WHERE id=?',(entry['id'],)).fetchone()
            metadata=json.loads(doc['metadata'])
            if metadata.get('rendered_pdf')==entry['output']:
                continue
            metadata['rendered_pdf']=entry['output']
            with pymupdf.open(entry['output']) as pdf:
                for index,page in enumerate(pdf):
                    text=page.get_text(sort=True).strip()
                    conn.execute('''INSERT INTO document_pages(document_id,page_number,text,origin,section,image_path)
                        VALUES(?,?,?,?,?,?) ON CONFLICT(document_id,page_number) DO UPDATE SET
                        text=excluded.text,origin=excluded.origin,image_path=excluded.image_path''',
                        (doc['id'],index+1,text,'embedded' if len(text)>=60 else 'empty','reference',''))
                conn.execute('UPDATE documents SET metadata=?,page_count=? WHERE id=?',(json.dumps(metadata),len(pdf),doc['id']))
        # Correct the beginner chapter labels of the two provided lessons 24–25.
        for doc in conn.execute('SELECT id,filename FROM documents').fetchall():
            level,_,_=guess_info(doc['filename'])
            conn.execute('UPDATE documents SET level=? WHERE id=?',(level,doc['id']))
    print('Native PowerPoint PDF previews installed; originals unchanged.',flush=True)
