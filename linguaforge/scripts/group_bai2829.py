"""Backfill presentation metadata; keep item IDs, formulas, files and study history unchanged."""
import json,sqlite3,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from backend.db import connect
from backend.scheduler import utcnow
TITLES={72:'Vừa làm việc này vừa làm việc khác',73:'Diễn tả thói quen',74:'Liệt kê đặc điểm và nêu nhiều lý do',75:'Diễn tả kết quả: vì thế, cho nên',76:'Kết hợp trợ từ với “khi”',
134:'Diễn tả trạng thái sau hành động',135:'Hoàn thành hành động và sự tiếc nuối',136:'Chỉ điểm đến với trợ từ に',137:'Dẫn chiếu bằng “đó”, “cái đó”, “như vậy”',138:'Thông báo đã tìm thấy',139:'Phân biệt “ở đâu đó” và “đến đâu đó”'}
if __name__=='__main__':
    source=json.loads((ROOT/'data/IMPORT_BAI2829_REPORT.json').read_text(encoding='utf-8'))['result']['source_id']
    backup=ROOT/'data/backups'/('before-minna-group-'+utcnow().strftime('%Y%m%d-%H%M%S')+'.db')
    with connect() as conn,sqlite3.connect(backup) as out:conn.backup(out)
    with connect() as conn:
        rows=conn.execute('SELECT * FROM item_sources WHERE source_id=?',(source,)).fetchall()
        assert len(rows)==139
        for row in rows:
            metadata=json.loads(row['metadata']);metadata['course']='minna-2'
            if metadata['type']=='grammar':metadata['display_title']=TITLES[int(row['external_id'].rsplit('-',1)[1])]
            conn.execute('UPDATE item_sources SET metadata=? WHERE source_id=? AND external_id=?',(json.dumps(metadata,ensure_ascii=False),source,row['external_id']))
        conn.execute('UPDATE data_sources SET title=? WHERE id=?',('Minna 2',source))
    print('139 source links grouped under Minna 2; 11 grammar titles updated; item IDs and formulas unchanged.')
