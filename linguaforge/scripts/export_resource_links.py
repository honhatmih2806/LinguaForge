"""Export every currently indexed URL, without downloading remote learning content."""
import csv
import json
import sys
from collections import Counter
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from backend.db import connect
from backend.scheduler import utcnow


if __name__=='__main__':
    folder=ROOT.parent/'dataset/web-index'
    folder.mkdir(parents=True,exist_ok=True)
    with connect() as conn:
        rows=[dict(r) for r in conn.execute('''SELECT url,title,category,level,series,unit,lesson,year,month,
            discovered_from,checked_at AS last_seen_in_collection,note FROM web_resources ORDER BY category,level,year DESC,month DESC,url''')]
    assert len(rows)==len({row['url'] for row in rows})
    target=folder/'tat-ca-lien-ket.csv'
    fields=['url','title','category','level','series','unit','lesson','year','month','discovered_from','last_seen_in_collection','note']
    with target.open('w',encoding='utf-8-sig',newline='') as output:
        writer=csv.DictWriter(output,fieldnames=fields);writer.writeheader();writer.writerows(rows)
    audit_path=folder/'latest-audit.json'
    audit=json.loads(audit_path.read_text(encoding='utf-8')) if audit_path.exists() else {}
    coverage={'exported_at':utcnow().isoformat(),'indexed_links_exported':len(rows),
        'by_category':dict(Counter(row['category'] for row in rows)),
        'by_level':dict(Counter(row['level'] or 'unspecified' for row in rows)),
        'collection_pages_checked':len(audit.get('visited',[])),
        'last_collection_scan':audit.get('finished_at'),'scan_errors':audit.get('errors',[]),
        'scope':'All URLs currently in the local index; collection and pagination anchors only.',
        'complete_site_copy':False,'destination_pages_individually_verified':False,
        'remote_lesson_exam_book_audio_content_copied':False,
        'limits':['Not a guarantee that every URL or item on the source website was discovered.',
                  'Some supplied URLs contain literal ellipses; resolved collection URLs are recorded in latest-audit.json.',
                  'last_seen_in_collection records an indexed link observation, not a successful destination download.']}
    (folder/'pham-vi-du-lieu.json').write_text(json.dumps(coverage,ensure_ascii=False,indent=2),encoding='utf-8')
    (folder/'DOC-TRUOC.md').write_text('''# Danh sách liên kết đã lập chỉ mục

`tat-ca-lien-ket.csv` chứa toàn bộ URL hiện có trong chỉ mục local, xuất UTF-8 BOM để mở bằng Excel. Có cấp độ, loại, giáo trình, bài, năm/tháng nếu nhận diện được từ URL. Tiêu đề là mô tả do app tạo từ thông tin đường dẫn.

Đây là **danh mục liên kết**, không phải bản tải toàn bộ website. Không có nội dung công cụ flashcard, bài học, lời giải, đề, sách hoặc audio sao chép từ website. Không cam kết không bỏ sót URL trên nguồn hoặc mọi trang đích còn hoạt động.

`pham-vi-du-lieu.json` ghi số liên kết và phạm vi. `latest-audit.json` ghi các trang danh mục đã kiểm tra. Cột `last_seen_in_collection` là lần ghi nhận liên kết, không phải bằng chứng đã tải trang đích.

Trong app, mở **Tài nguyên web** để lọc, lưu, ghi chú và gắn file PDF/audio từ máy. Kho học offline dùng dữ liệu mở có giấy phép và các tài liệu bạn đã cung cấp. Sách/đề/audio bổ sung có thể nhập từ file bạn được phép sử dụng.
''',encoding='utf-8')
    with target.open(encoding='utf-8-sig',newline='') as source:
        assert len(list(csv.DictReader(source)))==len(rows)
    print(json.dumps({'csv':str(target),'links':len(rows),'collection_pages_checked':coverage['collection_pages_checked'],
                      'mode':'URL metadata only; no new remote content downloaded.'}))
