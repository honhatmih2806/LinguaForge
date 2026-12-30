"""Import the community N5 vocabulary list under its noncommercial license, not a book scan."""
import json
import re
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from backend.db import connect,init_db
from backend.generator import generate


def main():
    base=ROOT/'data/sources/minna-n5'
    source=(base/'vocab.js').read_text(encoding='utf-8')
    # Parse only the JSON literal. Never execute downloaded JavaScript.
    data=json.loads(source.partition('=')[2].strip().removesuffix(';'))
    manifest=json.loads((base/'manifest.json').read_text(encoding='utf-8'))
    added,linked=0,0
    with connect() as conn:
        conn.execute('INSERT OR REPLACE INTO data_sources VALUES(?,?,?,?,?,?,?)',
            ('minna-n5','Minna I · danh sách từ cộng đồng (bài 1–25)','https://github.com/5ifty6ix/minna-no-nihongo-game',
             'CC BY-NC 4.0 · noncommercial only','Community study vocabulary by chapter; not the complete textbook or its exercises.',
             'Copyright 2026 Abdullah Gazi (5ifty6ix). Adapted to the LinguaForge item/source schema; Bengali fields omitted. For personal noncommercial study.',manifest['revision']))
        for lesson,entries in data.items():
            for index,row in enumerate(entries):
                external=f'lesson/{lesson}/{index}'
                if conn.execute('SELECT 1 FROM item_sources WHERE source_id=? AND external_id=?',('minna-n5',external)).fetchone():
                    continue
                ja=row['ja']
                reading=row.get('kana') or (ja if not re.search(r'[\u4e00-\u9fff]',ja) else '')
                old=conn.execute('SELECT id FROM items WHERE type=? AND japanese=? AND reading=?',('vocab',ja,reading)).fetchone()
                if old:
                    item_id=old['id']
                else:
                    item_id=conn.execute('INSERT INTO items(type,japanese,reading,english,level,tags) VALUES(?,?,?,?,?,?)',
                        ('vocab',ja,reading,row['en'],'N5',row.get('category',''))).lastrowid
                    added+=1
                conn.execute('INSERT INTO item_sources VALUES(?,?,?,?,?,?)',(item_id,'minna-n5',external,'N5',lesson,
                    json.dumps({'ja':ja,'reading':reading,'english':row['en'],'category':row.get('category','')},ensure_ascii=False)))
                linked+=1
                for direction in ('ja_en','en_ja')+(('reading',) if reading else ()):
                    if conn.execute("SELECT 1 FROM questions WHERE item_id=? AND kind='flashcard' AND direction=?",(item_id,direction)).fetchone():
                        continue
                    q=generate(conn,item_id,'flashcard',direction)
                    conn.execute("UPDATE questions SET status='approved' WHERE id=?",(q['id'],))
    print(f'Minna community vocabulary: {linked} lesson entries linked; {added} new items.',flush=True)


if __name__=='__main__':
    init_db();main()
