# Quy cách gửi dữ liệu SGK cho LinguaForge

**Bản đặc tả bàn giao đầy đủ để gửi bên scan:** [YEU-CAU-BAN-GIAO-CHO-BEN-SCAN.md](YEU-CAU-BAN-GIAO-CHO-BEN-SCAN.md). File này là hướng dẫn nhanh; dùng bản đặc tả đầy đủ và schema đi kèm khi nghiệm thu.

Bạn là AI đọc ảnh bảng SGK do người dùng cung cấp, gồm từ vựng và ngữ pháp. Hãy gửi **một file Markdown UTF-8**, không gửi mã chương trình cần thực thi.

## Tên file

**Phân bộ sách:** gửi `course: "minna-1"` cho bài 1–25 (N5), `course: "minna-2"` cho bài 26–50 (N4). Gói được gom vào bộ sách, không hiện tên file như nguồn học riêng. Mục ngữ pháp gửi thêm `display_title` là tên tiếng Việt dễ hiểu; giữ công thức trong `japanese` và `formation`. Không đổi công thức thành tiêu đề trong dữ liệu gốc.

`data_YYYY-MM-DD_bai26-27_v1.md`

- Ngày ISO, ví dụ `2026-12-30`.
- Một bài: `data_2026-12-30_bai26_v1.md`.
- Nhiều bài: sắp tăng dần, nối bằng dấu `-`, ví dụ `bai26-27`.
- Lần sửa tiếp theo tăng `v2`, `v3`… Không đổi nội dung nhưng giữ nguyên ngày/bài/version.

## Nội dung

File có thể có tiêu đề, ghi chú và bảng dễ đọc. Máy **chỉ đọc đúng một khối fenced `json`**, theo file mẫu `data_2026-12-30_bai26-27_v1.md` đi kèm. Không đặt hai khối JSON. Không thêm trường ngoài schema. Schema máy đọc: `schema.json`.

Thông tin cấp gói bắt buộc: `schema_version: "linguaforge-md/1"`, `sent_date`, `version`, `level`, `lessons`, `source`, `items`. `images` là danh sách tên ảnh tham chiếu tùy chọn.

Mỗi mục bắt buộc có:

| Trường | Nội dung |
|---|---|
| id | ID ổn định trong gói, ASCII chữ/số/`-`/`_`, ví dụ `b26-v001`, `b26-g001` |
| type | `vocab` hoặc `grammar` |
| lesson | Số bài 1–50, thuộc `lessons` của gói |
| japanese | Từ/cấu trúc tiếng Nhật |
| english | Nghĩa Anh, không để trống; đánh dấu cần xem lại nếu là bản dịch AI |
| vietnamese | Nghĩa Việt, không để trống |

Trường tùy chọn: `reading`, `formation`, `notes`, `example_ja`, `example_en`, `example_vi`, `page`, `needs_review`. `page` là chuỗi như `"12"` hoặc `"12–13"`. `needs_review` mặc định true. Dù AI gửi false, thẻ mới vẫn phải được duyệt trong app.

## Khi đọc ảnh

- Ghi đúng sách, bài, số trang và tên ảnh đã dùng vào `source`, `page`, `images`. Tên file ảnh tương đối như `images/bai26-trang1.jpg`; không dùng URL, đường dẫn ổ đĩa hoặc `../`.
- Giữ nguyên Kanji/Kana, dấu dài, tiểu tự và cấu trúc ngữ pháp. Không tự gán bài dựa vào phỏng đoán JLPT.
- Tách mỗi từ/cấu trúc thành một mục. Không lặp cùng type + japanese + reading trong một gói.
- Phân biệt nội dung trích từ ảnh và giải thích do AI soạn trong `notes`. Không tự tạo lời giải bị thiếu và gọi đó là đáp án sách.
- Nếu chữ/ý nghĩa chưa đọc rõ đến mức không điền được trường bắt buộc: **không đưa mục đó vào items**; liệt kê ở phần “Cần xác nhận” ngoài khối JSON. Ghi chú này chỉ để người đọc xem, không được tự nhập.
- Tối đa 500 mục/gói, 5 MB/file. File mẫu là ví dụ tự soạn để thử định dạng, không xác nhận đó là nội dung thật của bài 26/27.

## Người nhận dùng thế nào?

1. Web → **Create → Nhận dữ liệu Markdown từ AI → Chọn .md & xem trước**.
2. Đối chiếu bảng xem trước và thông báo. Bấm **Nhập dữ liệu & tạo thẻ nháp**.
3. Chọn đúng cấp độ ở góc trên, duyệt các thẻ trong **Question review** trước khi học.

Hoặc đặt file vào `dataset/incoming/markdown`, từ thư mục `linguaforge` chạy:

```powershell
# Chỉ kiểm tra, chưa thêm mục học
.\.venv\Scripts\python.exe scripts\import_markdown.py

# Nhập các gói hợp lệ, tạo nháp
.\.venv\Scripts\python.exe scripts\import_markdown.py --apply
```

CLI kiểm tra từng gói độc lập: gói sai không nhập dở, gói hợp lệ khác vẫn có thể nhập. Không có dịch vụ tự theo dõi thư mục; cần chạy lệnh hoặc dùng nút web.

## Trùng lặp, phiên bản và ảnh

- Gửi lại cùng gói: không nhân đôi mục/thẻ.
- Cùng ngày/bài/version nhưng khác nội dung: báo xung đột, cần tăng version.
- Version mới tham chiếu từ đã có: giữ nội dung cũ, lưu đề xuất/nghĩa Việt/ví dụ/nguồn ảnh trong metadata nguồn; không tự sửa thẻ đã duyệt hoặc lịch FSRS.
- Mục mới có nghĩa Anh để tương thích thư viện hiện tại; nghĩa Việt được giữ trong metadata nguồn và thẻ nháp. Không tự ghi đè từ điển nghĩa Việt toàn cục.
- Ảnh mới chỉ là **tham chiếu**, không được tự tải, OCR hoặc gắn thành tài liệu từ đường dẫn trong Markdown. Giữ ảnh gốc riêng để đối chiếu; các trường bắt buộc đã được AI đọc và điền trong JSON.
- Bản `.md` nhập thành công được giữ tại `dataset/uploads/markdown`, có tiền tố SHA-256; xuất xứ và các trường gốc được lưu trong `item_sources` của SQLite.
