# Kết quả kiểm tra LinguaForge 2 — 2026-12-29

## Giao diện tiếng Anh — 2026-12-30

- Chuyển menu, tiêu đề, nút, nhãn biểu mẫu và thông báo giao diện sang tiếng Anh. Giữ nội dung tiếng Nhật, nghĩa tiếng Việt và nút VI để tra dịch.
- Kiểm tra toàn bộ: backend **60 passed**, frontend **3 passed**, Chromium **24 passed**; TypeScript và Vite production build thành công.
- Kiểm thử trình duyệt dùng cơ sở dữ liệu riêng; không nộp bài hoặc đánh giá thẻ vào lịch sử học thật.

## Bản sửa theo fix/linguaforge-sua-loi.md — 2026-12-30

- Backend: **57 passed**. Sau bổ sung kiểm tra chuỗi trắng cho API lưu nghĩa tương thích, nhóm 29 ca liên quan tiếp tục qua.
- Frontend Vitest: **3 passed**, gồm đếm ngược/tạm dừng/đặt lại và chỉ gọi timeout một lần.
- Chromium: **23 passed**. TypeScript/Vite production build thành công.
- F01: từ trên Today và trong phiên mở cửa sổ tại chỗ, đóng lại giữ trang/thẻ.
- F02/F04: lưu `oneself` offline, tra `Oneself` thấy nghĩa riêng; thêm thẻ riêng, không đổi từ điển nguồn. Kiểm tra API dùng stub, gồm lỗi mạng và bỏ kết quả cũ sau khi sửa nghĩa.
- F03: 5 từ mới, 10 giây/thẻ, dừng 20 giây khi mở từ điển vẫn giữ thời gian còn lại, thẻ sau reset 10 giây. Hết giờ tổng kết thúc mà không tự đánh giá các thẻ chưa trả lời là sai.
- F05: đọc hiểu giữ bản dịch/giải thích tới khi nộp; ô 3 chấp nhận `に`, mẫu điền từ đạt 3/3.
- CSV nghĩa riêng, bảng user_entries, bộ flashcard riêng dùng FSRS và reading_attempts được kiểm tra qua API. Bản sao SQLite được đóng connection đích trước khi gửi/xóa file tạm trên Windows.

Production đã chạy lại, kiểm tra đọc không gửi câu trả lời hoặc tạo nghĩa: có cài đặt flashcard, từ điển cá nhân, trang đọc hiểu và API không lộ lời giải trước nộp; không lỗi JavaScript. Ảnh tại `docs/screenshots/lookup-in-place.png`, `flashcard-settings.png`, `personal-dictionary.png`, `reading-practice.png`. Báo cáo `data/LEARNING_FIXES_REPORT.json`.

Backend production hiện `provider=none`, chưa cấu hình khóa Claude. Chưa thực hiện lời gọi Claude thật hoặc xác nhận chất lượng kiểm nghĩa bằng dữ liệu thật. Chế độ không cấu hình vẫn lưu/tra offline. Hướng dẫn bật dịch vụ và giới hạn tại `docs/SUA-LOI-VA-HUONG-DAN-HOC.md`. Các hàng nội dung/lịch sử trước triển khai đã được đối chiếu còn nguyên; SQLite quick_check trả ok.

## Sửa phân bộ Minna và tên ngữ pháp — 2026-12-30

51 ca backend và 18 ca Chromium đã qua ở bản phân bộ. Sau chỉnh số đếm từ vựng/ngữ pháp trong curriculum, 11 ca backend liên quan tiếp tục qua. Dữ liệu thật: 139 liên kết bài 28–29 được gom vào Minna 2; bài 29 hiện 6 tên ngữ pháp dễ đọc, công thức trong chi tiết, không tràn ngang ở 375px và không có lỗi JavaScript. Nguồn chọn không hiện tên file Markdown. Courses có lối vào ngữ pháp theo bài. Các ID mục học, câu hỏi và lịch ôn không được đặt lại. Ảnh: `docs/screenshots/minna2-bai29-grammar.png` và `minna2-bai29-mobile.png`.

## Bổ sung luồng Markdown AI — 2026-12-30

Backend: **49 passed** (thêm 6 ca Markdown); Chromium: **17 passed** (thêm luồng xem trước → nhập → duyệt nháp → gửi lại không trùng); TypeScript/Vite build thành công. Các ca mới kiểm tra schema/ngày/bài/version, dữ liệu sai không nhập dở, xung đột version, nguồn và nghĩa Việt được giữ, mục cũ không bị ghi đè. Đã chạy CLI ở chế độ kiểm tra trên file mẫu; không nhập nội dung mẫu vào DB học thật. Giao diện Create có tải mẫu và xem trước, dữ liệu không được thực thi như mã. API: `/markdown/template`, `/markdown/schema`, POST `/markdown/preview`, POST `/markdown/import`.

Các kết quả dưới đây là báo cáo của bản trước khi bổ sung luồng này.

**Phạm vi số liệu:** các ca kiểm thử và thống kê ngân hàng dưới đây áp dụng dữ liệu đã nhập trong app. Bốn snapshot nguồn đầy đủ, 184 file Smart Quiz và 249.030 câu Tatoeba mới nằm ở kho raw; không mặc nhiên được coi là nội dung học đã duyệt. Kiểm tra hash/JSON đã thực hiện ở lượt thu thập nguồn; chưa có đánh giá chuyên môn toàn bộ nội dung. Xem [báo cáo nguồn mới](../dataset/sources/NGUON-MOI.md).

| Kiểm tra | Kết quả |
|---|---|
| Backend pytest | **43 passed** |
| Frontend Vitest | **2 passed** |
| Chromium Playwright | **16 passed** |
| TypeScript + Vite production build | **Thành công** |
| Python dependency consistency (`pip check`) | **No broken requirements found** |
| npm audit sau cập nhật dependency | **0 vulnerabilities** |
| Trang production `http://127.0.0.1:8001/` | **HTTP 200**, LinguaForge 2 |
| Health production | **ok**, app=linguaforge, version=2.0 |
| Dữ liệu production | **11.290 mục**, 55.976 câu, 15 đề luyện, 26 tài liệu, 1.464 trang, 155.139 mục từ Anh–Việt, 2.383 SVG |
| Tài nguyên web | **1.168 liên kết metadata**, quét 42 trang danh mục, lượt cuối không lỗi; không sao chép nội dung/đề/audio |

Tổng cộng **61 ca kiểm thử tự động đã qua**. Các bài test dùng SQLite riêng, không ghi vào dữ liệu học thật. Các ca mới kiểm tra bộ lọc tài nguyên, bookmark/ghi chú/tiến độ, nạp/gắn/mở file local, N2/N1, ngăn lấy asset và chỉ duyệt URL trong danh mục. Kiểm thử trình duyệt xác nhận ghi chú đang soạn không bị xóa khi gắn file, lưu sau tải lại trang và không tràn ngang ở 375px. Ca bổ sung sau khi gom dataset xác nhận di chuyển sách rồi lập chỉ mục lại sẽ sửa đường dẫn theo SHA-256, không tạo sách trùng và không mất trang/bài làm.

Phạm vi trình duyệt: flashcard/phím tắt/FSRS, chặn request ngoài loopback, KanjiVG local, màn hình 375px, CSV lỗi/nháp, các dạng bài, theme/furigana, lộ trình, audio thay thế, hoàn tất đánh giá. Các luồng mới: chọn N5/N4/N3; nút VI không mở nhầm card; nhập sách đủ trang, ảnh hiển thị và đáp án theo trang; upload WAV, transcript và chấm bản chép; ngân hàng JSON → duyệt → phát hành → đề có đồng hồ → lưu nháp → nộp/chấm; các trang mới không tràn ngang ở 375px.

Kiểm tra đọc trên dữ liệu thật qua `frontend/verify-installed.mjs`: 25 bài Minna I, bài 1 lọc ra 40 mục; đủ 25 bài Minna II có từ/trang đã liên kết; nút water trả nghĩa nước từ từ điển đã cài; mở trang 26 sách chính; có ba đề N3; không có lỗi JavaScript. Ảnh tại `docs/screenshots/`. Script này không nộp câu trả lời hoặc tạo lịch học vào DB thật.

Lần kiểm tra sau mở rộng cũng xác nhận số liệu N2 trên Courses, ba đề luyện N1, 1.168 liên kết, bộ lọc tài nguyên đồng bộ khi đổi cấp độ và không có lỗi JavaScript. Ảnh mới: `resources-desktop.png`, `resources-mobile.png`, `n2-courses-desktop.png`. OpenJLPT N2/N1 dùng cùng revision đã chốt với N5–N3; manifest có đủ 19 file, gồm giấy phép và dữ liệu cả năm cấp.

OCR thực: 1.306 trang ảnh đã xử lý; 1.290 có chữ, 16 chưa nhận dạng được; mọi ảnh gốc đều có thể mở. Đầu ra TSV được kiểm tra trước khi lưu, có ca regression không cho plain text bị hiểu nhầm thành OCR rỗng. Slide ít chữ được thử thêm chế độ sparse/block; snapshot cache lưu riêng. Có tổng 445.064 ký tự trong lớp chữ. OCR và liên kết từ vẫn cần đối chiếu ảnh, không dùng để đoán đáp án sách.

Đã đối chiếu số lượng lịch sử/FSRS với bản backup trước mở rộng; lịch cũ được giữ. Dataset được chốt revision trong `data/sources`; báo cáo nội dung tại `data/CONTENT_REPORT.json`. Launcher tái sử dụng phiên LinguaForge 2 đang chạy thay vì mở trùng, và không chiếm cổng 8000 của dự án web khác.

Giới hạn: chưa đo hiệu quả học dài hạn, chưa thử mọi trình duyệt/hệ điều hành hoặc chất lượng giọng Nhật của máy. Offline được mô phỏng bằng chặn request ngoài loopback. Audio thật của sách chưa được nạp; bài test dùng bản ghi im lặng tự tạo. Chưa có đủ tất cả tập sách/đề ngoài các file đã cung cấp. Bài tập bản quét lưu lời giải/tự đánh giá; đề luyện cấu trúc mới chấm tự động. Khung viết chưa nhận diện chữ viết tay.

Pytest hiện có một cảnh báo deprecation từ Starlette TestClient đối với thư viện httpx; các ca kiểm thử vẫn qua và runtime của app không dùng TestClient.

Sau khi gom dữ liệu về `NihonGo/dataset`, production build và đủ 16 ca Playwright tiếp tục qua. `scripts/verify_dataset.py` đối chiếu hash của tất cả file trong manifest, 26 tài liệu gốc, sáu junction, số bản ghi JSONL và API tải file gốc. Các bảng lịch ôn, lịch sử, bài làm và tiến độ tài nguyên khớp nguyên vẹn bản backup trước chuyển; SQLite quick_check trả ok. Kết quả tại `data/DATASET_REPORT.json`.

Tài liệu độc lập `NihonGo/LINGUAFORGE_DEMO.html` có 17 ảnh nhúng. `frontend/verify-product-demo.mjs` mở trực tiếp file khi offline, thử lật thẻ/tra VI, trắc nghiệm, tìm chức năng, lọc ảnh, phóng to/đổi ảnh/Escape, bố cục 375px và chế độ in; không có request ngoài hoặc lỗi JavaScript. Kết quả tại `docs/product-demo/verification.json`. Ảnh sản phẩm được chụp ở DB demo riêng, WAV minh họa là file im lặng tự tạo; không ghi lịch học thật.
