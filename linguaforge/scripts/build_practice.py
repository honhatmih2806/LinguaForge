"""Build clearly labeled original practice from the licensed reference dataset."""
import json
import random
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from backend.db import connect,init_db
from backend.generator import generate
from backend.scheduler import utcnow


def main():
    init_db()
    random.seed(20261229)
    added=0
    with connect() as conn:
        rows=conn.execute('SELECT DISTINCT i.* FROM items i JOIN item_sources s ON s.item_id=i.id WHERE s.source_id=? ORDER BY i.id',('openjlpt',)).fetchall()
        for index,item in enumerate(rows):
            kinds=['mcq']
            if item['reading']:
                kinds.append('typing')
            if item['type']=='grammar':
                kinds.extend(['cloze','ordering'])
            for kind in kinds:
                direction='reading' if kind=='typing' else 'en_ja' if kind in ('cloze','ordering') else 'ja_en'
                existing=conn.execute('SELECT id FROM questions WHERE item_id=? AND kind=? AND direction=?',(item['id'],kind,direction)).fetchone()
                if existing:
                    continue
                try:
                    q=generate(conn,item['id'],kind,direction)
                    meta=q['metadata']
                    meta.update({'generated_by':'LinguaForge templates','quality':'Template practice; source facts from OpenJLPT; not official JLPT questions.'})
                    conn.execute("UPDATE questions SET status='approved',metadata=? WHERE id=?",(json.dumps(meta,ensure_ascii=False),q['id']))
                    added+=1
                except ValueError:
                    pass
            if index%300==0:
                conn.commit()
                print(f'Practice: {index}/{len(rows)} items processed.',flush=True)
        for level in ('N5','N4','N3','N2','N1'):
            for variant in range(1,4):
                title=f'{level} · Đề luyện {variant:02d}'
                if conn.execute('SELECT 1 FROM exam_sets WHERE title=?',(title,)).fetchone():
                    continue
                pools={}
                for item_type in ('vocab','kanji','grammar'):
                    pool=conn.execute('''SELECT q.* FROM questions q JOIN items i ON i.id=q.item_id
                        WHERE i.level=? AND i.type=? AND q.kind='mcq' AND q.status='approved' ORDER BY q.id''',(level,item_type)).fetchall()
                    pool=list(pool);random.shuffle(pool);pools[item_type]=pool
                exam_id=conn.execute('INSERT INTO exam_sets(title,level,description,minutes,source) VALUES(?,?,?,?,?)',
                    (title,level,'30 câu luyện: 12 từ vựng, 6 hán tự, 12 ngữ pháp. Câu tạo từ dữ liệu mở; không phải đề chính thức hay bản chép của sách.',40,
                     'LinguaForge template practice from OpenJLPT · CC BY-SA 4.0')).lastrowid
                selected=pools['vocab'][:12]+pools['kanji'][:6]+pools['grammar'][:12]
                for position,q in enumerate(selected,1):
                    section='vocabulary' if position<=12 else 'kanji' if position<=18 else 'grammar'
                    conn.execute('INSERT INTO exam_set_questions VALUES(?,?,?,?)',(exam_id,q['id'],position,section))
        conn.execute('INSERT OR REPLACE INTO content_jobs VALUES(?,?,?,?)',('practice-bank','done',f'{added} new exercises; 15 practice sets ready.',utcnow().isoformat()))
    print(f'{added} new exercises; N5–N1 practice sets built.',flush=True)


if __name__=='__main__':
    main()
