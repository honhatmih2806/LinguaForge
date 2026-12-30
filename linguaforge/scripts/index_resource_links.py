"""Index public navigation metadata, not the protected study content of the source site."""
import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from backend.db import init_db,connect
from backend.resource_index import refresh_index
from backend.scheduler import utcnow

if __name__=='__main__':
    init_db()
    report=refresh_index()
    with connect() as conn:
        message=f"Đã kiểm tra {len(report['visited'])} trang danh mục; thêm {report['new_links']} liên kết; {len(report['errors'])} trang lỗi."
        conn.execute('INSERT OR REPLACE INTO content_jobs VALUES(?,?,?,?)',('resource-index','partial' if report['errors'] else 'done',message,utcnow().isoformat()))
    print(json.dumps({'collection_pages':len(report['visited']),'new_links':report['new_links'],'errors':report['errors']},ensure_ascii=True),flush=True)
