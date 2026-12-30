# Báo cáo toàn bộ hệ thống LinguaForge

Ngày chốt: **30/12/2026**, múi giờ Asia/Bangkok. Số liệu đọc từ database cục bộ; đây là hiện trạng, không phải cam kết đã số hóa toàn bộ giáo trình.

## 1. Sản phẩm và phạm vi

LinguaForge 2 là ứng dụng web học tiếng Nhật chạy cục bộ trên Windows, dùng cho một người, lưu dữ liệu bằng SQLite. Không cần tài khoản. Địa chỉ đang sử dụng: `http://127.0.0.1:8001`.

- Giao diện tiếng Anh. Nội dung tiếng Nhật và nghĩa tiếng Việt được giữ; nút VI tra nghĩa tại chỗ.
- Minna 1: bài 1–25, N5. Minna 2: bài 26–50, N4. Bài 25 thuộc Minna 1.
- N3 theo JLPT; hệ thống còn có dữ liệu tham khảo N2/N1.
- Dữ liệu bài 28–29 đã ghép vào Minna 2; tên file nhập dùng truy vết, không tạo thêm bộ học để người dùng phải chọn.

## 2. Chức năng hiện có

| Màn hình | Chức năng |
|---|---|
| Today | Tổng quan, ôn đến hạn, luyện tập và tra từ ngay tại chỗ |
| Courses | Lộ trình theo cấp độ/bài, chuyển sang từ vựng, ngữ pháp, flashcard và sách liên quan |
| Web Resources | Tìm/lọc liên kết, bookmark, ghi chú, tiến độ, gắn tài liệu local |
| Reading & Cloze | Đọc hiểu, trắc nghiệm, điền từ, chấp nhận đáp án thay thế, chấm sau nộp |
| My Words | Lưu nghĩa Việt theo ngữ cảnh, xuất CSV, tạo bộ thẻ riêng và ôn FSRS |
| Library | Tìm và lọc từ vựng/hán tự/ngữ pháp theo cấp độ, nguồn và bài; xem ví dụ và chi tiết |
| Books & Workbooks | Đọc PDF/PowerPoint, tìm chữ, OCR, ghi bài làm và tự đánh giá theo trang |
| Listening | Nhập audio/ZIP, gắn bài/sách, tốc độ nghe, lặp A–B, transcript và chấm bản chép khi có dữ liệu |
| Practice Tests | Chọn đề, đồng hồ, lưu nháp, nộp/chấm, xem giải thích; nhập ngân hàng JSON rồi duyệt/phát hành |
| Create | Nhập CSV/Markdown, xem trước, sinh câu nháp, duyệt hoặc loại câu |
| Progress | Hoạt động, mục yếu, thời gian và lịch sử ôn/luyện |
| About & help | Hướng dẫn, nguồn và giấy phép; có sao lưu tiến độ |

Flashcard có số lượng 5/10/20/50 hoặc tùy chọn 1–500; chiều Nhật–Anh, Anh–Nhật hoặc trộn; tập đến hạn/mới/sai/chủ đề; tùy chọn không giới hạn giờ, giờ mỗi thẻ hoặc giờ cả phiên. Mở từ điển tạm dừng đồng hồ. Hết giờ thẻ chỉ hiện đáp án; người học tự đánh giá, không tự ghi sai cho thẻ chưa làm.

Tra nghĩa mở cửa sổ tại chỗ, đóng lại giữ màn hình. Nghĩa riêng được lưu trước khi kiểm tra tùy chọn. Cơ chế kiểm tra hỗ trợ Claude hoặc Free Dictionary; **hiện provider=none, chưa cấu hình khóa**, chưa kiểm chứng lời gọi Claude thật. Lưu/tra offline vẫn hoạt động.

Ngữ pháp trên thẻ hiển thị tiêu đề tiếng Anh dễ đọc; công thức nằm ở phần chi tiết. Ví dụ tiếng Nhật và bản dịch Việt tách riêng, đã bỏ romaji chen trong câu và mã nguồn kỹ thuật trong phần trình bày.

## 3. Số liệu đã nhập

| Hạng mục | Số lượng |
|---|---:|
| Tổng mục học | 16.256 |
| Từ vựng | 12.253 |
| Hán tự | 2.395 |
| Ngữ pháp | 1.608 |
| Ví dụ/câu lưu trong bảng sentences | 21.516 |
| Thẻ/câu luyện | 56.146 |
| Câu đã duyệt | 55.976 |
| Câu nháp | 170 |
| Tài liệu đã lập chỉ mục | 26 |
| Trang/slide | 1.464 |
| Đề luyện | 15 |
| Lượt câu gắn vào đề | 450 |
| Mục từ Anh–Việt offline | 155.139 |
| Dạng biến đổi từ điển | 144.043 |
| Liên kết tài nguyên | 1.168 |
| Audio đã nhập vào thư viện nghe | 0 |
| Gói Markdown ghi nhận trong bảng nhập | 1 |

| Cấp độ | Từ vựng | Hán tự | Ngữ pháp | Tổng |
|---|---:|---:|---:|---:|
| N5 | 1.856 | 94 | 334 | 2.284 |
| N4 | 2.740 | 169 | 329 | 3.238 |
| N3 | 1.878 | 387 | 230 | 2.495 |
| N2 | 1.979 | 398 | 290 | 2.667 |
| N1 | 3.800 | 1.347 | 425 | 5.572 |

Số lượng bản ghi không đồng nghĩa đã được chuyên gia duyệt toàn bộ. Tổng từ nhiều nguồn không cộng trực tiếp vì có hợp nhất mục trùng. Các báo cáo cũ ghi 11.290 mục/55.976 câu phản ánh thời điểm trước; dùng bảng này và snapshot đính kèm cho lần chốt hiện tại.

## 4. Kho dữ liệu và nhập liệu

`dataset` lưu sách gốc, audio được cung cấp, các snapshot nguồn, template, file incoming, exports và metadata liên kết. Một số thư mục app trỏ tới đây bằng junction Windows. Không xóa junction khi ứng dụng đang sử dụng.

Kho raw đã có các snapshot JLPT Vocabulary, Hanabira Content, Bunchaway Nhật–Việt, Yomitan JLPT, phần dữ liệu Smart Quiz được chọn và 249.030 câu Nhật Tatoeba. Có manifest, hash và thông tin nguồn tại kho dataset. Kho raw và database học là hai lớp riêng; không cộng toàn bộ raw vào số liệu học đã nhập.

Quy trình dữ liệu scan: nhận ảnh và file Markdown UTF-8 → kiểm tra schema/tên file/ngày/bài/version → xem trước → nhập có nguồn → ghép đúng Minna → sinh câu nháp → đối chiếu nội dung → duyệt. Markdown chỉ chứa dữ liệu; không chạy mã do bên gửi cung cấp. Gói ảnh không được tự OCR bởi luồng nhập Markdown.

Đặc tả giao nhận hiện tại: `dataset/templates/ai-markdown/YEU-CAU-BAN-GIAO-CHO-BEN-SCAN.md`. Schema `linguaforge-md/1`; tên `data_YYYY-MM-DD_bai28-29_v1.md`. Khai báo `course`, `lessons`, cấp độ và cả nghĩa Anh/Việt. Dữ liệu trùng không được tự ghi đè lịch sử hoặc nội dung cũ.

## 5. Kiến trúc và lưu trữ

```mermaid
flowchart LR
  Browser[React / TypeScript / Vite] --> API[FastAPI]
  API --> DB[(SQLite: nội dung và lịch học)]
  API --> Files[dataset: sách, audio, JSON, Markdown]
  API --> FSRS[FSRS: lịch ôn]
  API --> OCR[OCR và lớp chữ tài liệu]
  API -. cấu hình tùy chọn .-> Meaning[Claude / Free Dictionary]
```

| Thành phần | Vị trí / trách nhiệm |
|---|---|
| Frontend | `linguaforge/frontend/src`: các màn hình và tương tác |
| API chính | `backend/main.py`, `library.py`, `content_api.py`: nội dung, luyện tập, sách, nghe, đề |
| Học tập | `learning_api.py`, `scheduler.py`: phiên thẻ, đọc hiểu, lịch ôn |
| Từ điển | `dictionary_api.py`, `translation.py`: nghĩa cá nhân, tra dịch, thẻ riêng |
| Nhập dữ liệu | `markdown_import.py`, `importer.py`, `generator.py`, `scripts/` |
| Phân bộ | `course_groups.py`: Minna và liên kết nguồn/bài |
| Tài nguyên | `resources_api.py`, `resource_index.py`: URL, ghi chú và file đính kèm |
| Database thật | `linguaforge/data/app.db`, SQLite WAL |
| Dữ liệu thô | `dataset/` |
| Hồ sơ phát triển | `personal/` |

Các bảng nội dung chính: items, sentences, kanji_info, grammar_details, questions, data_sources, item_sources. Bảng vận hành: review_states/review_logs, user_entries/user_card_states/user_card_logs, document_answers, listening_attempts, reading_attempts, exam_results, resource_progress. Bảng tài sản: documents/document_pages, audio_tracks, exam_sets/exam_set_questions, web_resources/resource_assets, markdown_batches.

## 6. Kiểm thử và vận hành

Lần kiểm thử gần nhất của bản giao diện tiếng Anh: **60 backend**, **3 frontend unit**, **24 Chromium E2E** đều qua; TypeScript/Vite production build thành công. Đây là kết quả ghi nhận trong TEST_REPORT, không phải lượt chạy lại khi viết báo cáo này.

Đã kiểm tra đọc trên bản production: tra nghĩa tại chỗ, bảng cài đặt flashcard, trang từ cá nhân và đọc hiểu; không lỗi JavaScript, không lộ đáp án đọc hiểu trước nộp. Lượt kiểm tra đọc không ghi câu trả lời/đánh giá vào lịch sử thật. API health hiện trả `ok`, version `2.0`.

Mở app bằng `linguaforge/start.cmd`. Cài/build lại bằng `setup.cmd`. Sao lưu bằng **Back up progress** và sao lưu thêm dataset; database backup không chứa toàn bộ sách/audio. Khóa dịch vụ đặt ở môi trường backend, không đưa vào frontend hoặc Git.

Ảnh minh họa có sẵn tại `linguaforge/docs/screenshots/`; các ảnh flashcard-settings, lookup-in-place, personal-dictionary, reading-practice được chụp lại sau đổi giao diện tiếng Anh. File demo độc lập: `LINGUAFORGE_DEMO.html`; một số ảnh demo cũ có thể phản ánh giao diện trước lần đổi ngôn ngữ.

## 7. Phần còn thiếu và giới hạn thực tế

- Chưa đưa audio giáo trình vào thư viện nghe. Các RAR Minna II đã được đối chiếu là bản trùng; có tài sản thô không đồng nghĩa đã nhập/gắn đúng bài.
- Chưa bảo đảm đủ mọi trang của mọi sách Minna, sách bổ trợ hoặc đề thi các năm. 26 tài liệu chỉ là bộ file thực tế đã nhập.
- 15 đề hiện tại là đề luyện theo dữ liệu, không phải tuyên bố có toàn bộ đề JLPT chính thức; điểm không quy đổi thành điểm JLPT.
- Liên kết web là metadata, không phải bản sao đầy đủ bài viết/sách/đề/audio.
- OCR và dữ liệu do AI tạo cần đối chiếu; 170 câu hiện vẫn là nháp. Nguồn raw mới cần kiểm tra phạm vi nhập và chất lượng từng phần.
- Hiện là ứng dụng một người dùng cục bộ; chưa có tài khoản, phân quyền nhiều người, đồng bộ cloud hoặc dịch vụ tự tiếp nhận yêu cầu từ inbox.
- Quyền dùng tài liệu giữ theo nguồn; hồ sơ giấy phép được ghi nhận riêng, không tự thay giấy phép của từng tác phẩm.

## 8. Tiếp tục phát triển

Gửi yêu cầu theo mẫu trong `personal/templates`, đặt file vào `personal/inbox`, rồi gửi đường dẫn trong hội thoại. AI ghi vào sổ yêu cầu, thực hiện theo phạm vi đã giao, kiểm tra và cập nhật kết quả. Các việc trong phần còn thiếu là thông tin lập kế hoạch; chưa mặc nhiên bắt đầu chỉ vì được liệt kê ở đây.
