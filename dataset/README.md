# Kho dữ liệu LinguaForge

Thư mục vật lý dùng chung: **C:\HK1_3th\NihonGo\dataset**.

Sách PDF/PowerPoint bạn đã đặt ở đây giữ nguyên tên và nội dung. Nguồn tải về, hình Kanji và file nạp tiếp theo cũng được lưu trong thư mục này. Các đường dẫn cũ trong app được nối bằng junction của Windows; không xóa các junction khi app đang dùng.

## Bố cục

| Vị trí | Nội dung | Phạm vi / quyền sử dụng |
|---|---|---|
| Các PDF/PPT/PPTX ngay trong dataset | 26 tài liệu bạn cung cấp, tương ứng 1.464 trang/slide đã lập chỉ mục | Tài liệu cá nhân; không coi là dataset mở |
| sources/openjlpt | JSON từ vựng, hán tự, ngữ pháp N5–N1; README, nguồn và giấy phép | CC BY-SA 4.0; revision và hash trong manifest của nguồn |
| sources/minna-n5 | Danh sách cộng đồng Minna I theo bài và giấy phép | CC BY-NC 4.0, dùng phi thương mại; không phải toàn bộ sách Minna |
| sources/thichhoc | Nguồn từ điển Anh–Việt và thông tin xuất xứ | CC BY-SA 4.0; giữ giấy phép dữ liệu đi kèm |
| kanjivg | 2.383 SVG thứ tự nét và các file hỗ trợ | KanjiVG, CC BY-SA 3.0; xem COPYING |
| uploads/documents | File nạp bằng giao diện app | Giữ quyền của tài liệu gốc; có một số file PDF thử nghiệm tự tạo |
| uploads/audio | File audio nạp bằng app | Hiện có WAV kiểm thử im lặng; chưa có audio giáo trình trong kho học thật |
| inbox/N5…N1/audio | Nơi bạn đặt audio trước khi bấm Quét thư mục audio | MP3/WAV/M4A/OGG/FLAC/AAC/OPUS; dùng file bạn được phép sử dụng |
| web-index/latest-audit.json | Nhật ký quét 42 trang danh mục công khai | Chỉ URL metadata; không có nội dung đề, bài viết, sách hoặc audio tải từ website |
| exports | Bản xuất UTF-8 JSONL của nội dung đã chuẩn hóa trong app | Là dữ liệu phái sinh, không gọi là bản gốc; giữ giấy phép từng nguồn |
| seeds | CSV mẫu do dự án cung cấp | Dùng làm mẫu định dạng nhập |
| mappings | Bản đồ trang Minna theo đúng mã băm sách đang có | Cấu hình lập chỉ mục, không áp cho ấn bản khác |
| demo-fixtures | PDF và WAV im lặng tự tạo để kiểm tra giao diện | Dữ liệu minh họa; không phải bài nghe/đề thật |
| manifest.json | Danh mục file, kích thước và SHA-256 | Dùng kiểm tra toàn vẹn, không chứa chính hash của manifest |

`linguaforge-huong-dan.md` là yêu cầu gốc của dự án do bạn cung cấp; giữ nguyên file này.

## Đang có trong hệ thống

### Nguồn thô mới đã tải, chưa nhập vào hệ thống học

Trong `sources/` đã bổ sung `jlpt-vocabulary` (25 file), `hanabira-content` (1.535 file), `bunchaway-nhat-viet` (3 file), `yomitan-jlpt` (14 file), `smart-quiz-data` (184 file được chọn) và `tatoeba-japanese` (249.030 câu chi tiết). Bốn nguồn đầu là snapshot toàn bộ repository tại commit đã chốt. Smart Quiz và Tatoeba có phạm vi giới hạn được ghi trong manifest. Xem [NGUON-MOI.md](sources/NGUON-MOI.md).

Ảnh giấy phép do người dùng gửi trong hội thoại được ghi nhận riêng tại [trạng thái quyền và phạm vi](../linguaforge/docs/QUYEN-VA-PHAM-VI.md); chưa dùng để thay thế giấy phép từng nguồn hoặc xác nhận quyền sao chép toàn bộ website/sách/đề/audio. Các số liệu sau vẫn là số liệu **đã nhập vào app**, không cộng dồn kho raw.

- 11.290 mục: 8.363 từ vựng, 2.393 bản ghi hán tự và 534 ngữ pháp, gồm cả bộ mẫu và nguồn đã hợp nhất.
- 55.976 thẻ/câu luyện; 15 đề luyện theo mẫu, 30 câu/đề. Đây không phải đề JLPT chính thức.
- 155.139 mục từ Anh–Việt để tra offline.
- 26 tài liệu người dùng, toàn bộ 1.464 trang/slide. Bản xuất document_pages chứa lớp chữ OCR/embedded, không thay thế ảnh gốc.
- 1.168 liên kết tài nguyên; các trang đích có thể thay đổi. Nội dung có bản quyền từ Tiếng Nhật Đơn Giản chưa được sao chép vào kho.

Số mục theo nguồn không cộng trực tiếp thành tổng vì app tái sử dụng các mục trùng. Minna II có liên kết từ/bài nhận diện từ sách của bạn, chưa phải kiểm kê từ mới hoàn chỉnh đã duyệt.

## Cách thêm dữ liệu

**Giao nhận từ AI đọc ảnh:** dùng bộ [mẫu Markdown + hướng dẫn gửi AI](templates/ai-markdown/GUI-CHO-AI.md). Tên gói `data_YYYY-MM-DD_bai26-27_v1.md`. Nạp ở **Create → Nhận dữ liệu Markdown từ AI**, xem trước rồi nhập; mục mới được thêm vào thư viện, thẻ mới ở nháp chờ duyệt. Có thể đặt file vào `incoming/markdown` rồi chạy CLI `scripts/import_markdown.py` (kiểm tra) hoặc thêm `--apply` (nhập). Ảnh chỉ được tham chiếu tên trong JSON, không tự OCR/tải ảnh; version mới không tự ghi đè mục cũ.

1. Sách mới: đặt PDF/PPT/PPTX ngay trong `dataset`, chạy `linguaforge/import-books.cmd`; hoặc nạp trong **Sách & bài tập**, file sẽ nằm trong `uploads/documents`.
2. Audio: nạp trong **Listening**, hoặc đặt vào `inbox/<cấp>/audio` rồi bấm **Quét thư mục audio**. Kiểm tra đúng bài và ấn bản.
3. Từ/ngữ pháp riêng: nhập CSV ở **Create**, sinh nháp và duyệt câu.
4. Đề có đáp án cấu trúc: **Đề luyện → Tải file mẫu → Nạp ngân hàng JSON → duyệt → phát hành**.
5. Tài nguyên website: **Tài nguyên web → Ghi chú & file** để gắn tài liệu local; nút cập nhật chỉ lấy metadata liên kết.

Không cần sửa các file nguồn đã chốt revision. Thêm nội dung cá nhân qua luồng nhập để giữ xuất xứ và lịch học.

## Bản xuất và sao lưu

`exports/schema-and-rights.json` liệt kê bảng và quan hệ. Mỗi dòng trong JSONL là một bản ghi. Các bảng items/questions/item_sources/data_sources giữ liên kết xuất xứ; exam_sets/exam_set_questions giữ cấu trúc đề. Lịch ôn, bài làm cá nhân và ghi chú không được đưa vào bản xuất nội dung này.

Lịch sử học thật nằm ở `linguaforge/data/app.db`. Ảnh render, cache OCR và bản build là dữ liệu dẫn xuất trong thư mục app, không nằm trong kho dữ liệu thô. Muốn sao lưu đầy đủ, sao lưu **dataset** và dùng **Back up progress** để lấy SQLite nhất quán; giữ thêm cache nếu muốn tránh OCR lại.

Sau khi nạp thêm dữ liệu, cập nhật bản xuất và manifest từ thư mục `linguaforge`:

```powershell
.\.venv\Scripts\python.exe scripts\organize_dataset.py --refresh-exports
```

File giới thiệu sản phẩm độc lập nằm ở `C:\HK1_3th\NihonGo\LINGUAFORGE_DEMO.html`. Ảnh được nhúng trong file, không cần mạng hoặc thư mục ảnh kèm theo.
