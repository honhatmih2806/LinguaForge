# LinguaForge 2 — Minna N5/N4 & JLPT N3–N1

Ứng dụng học tiếng Nhật cục bộ, một người dùng, không cần đăng nhập. Bản nâng cấp giữ nguyên lịch FSRS và có nút **VI** cạnh nghĩa tiếng Anh để tra Việt offline.

Nguồn dữ liệu thô được lưu tập trung ở **C:\HK1_3th\NihonGo\dataset**; xem [hướng dẫn dataset](../dataset/README.md). Các thư mục sources, media, imports, inbox, resource-index và Kanji của app nối tới đây bằng junction Windows. Sách gốc giữ nguyên tên trong dataset; đường dẫn của 26 sách đã được sửa theo mã băm. Ảnh render/cache OCR vẫn ở thư mục app. File giới thiệu có ảnh và demo tương tác độc lập: [LINGUAFORGE_DEMO.html](../LINGUAFORGE_DEMO.html).

## Mở ứng dụng

Nhấp đúp **start.cmd**. Mặc định mở **http://127.0.0.1:8001**, tự chọn cổng trống khác khi cần; nếu LinguaForge 2 đã chạy thì mở lại phiên đó. Console hiển thị địa chỉ web; giữ console mở khi học, Ctrl+C để dừng. Có thể chọn cổng cụ thể:

```powershell
.\.venv\Scripts\python.exe run.py --port 8001
```

Môi trường, dữ liệu và frontend production trên máy này đã được chuẩn bị. Không cần cài lại để học. **setup.cmd** để cài/build lại, cần Internet khi tải thư viện/dataset. Đã kiểm tra trên Windows, Python 3.12.10 và Node.js 26.

Giao diện dùng tiếng Anh. Nội dung học tiếng Nhật và bản dịch tiếng Việt được giữ nguyên; nút VI mở phần tra nghĩa.

## Đã nạp

**Cập nhật nguồn mới:** đã lưu thêm bốn snapshot đầy đủ (JLPT Vocabulary, Hanabira Content, Bunchaway Nhật–Việt, Yomitan JLPT), 184 file dữ liệu/pipeline Smart Quiz và 249.030 câu Nhật Tatoeba. Tổng 1.761 file GitHub đã kiểm tra hash. Đây là kho **raw**, chưa cộng vào số mục/câu trong bảng dưới và chưa nhập vào SQLite. Xem [báo cáo nguồn mới](../dataset/sources/NGUON-MOI.md) và [trạng thái phạm vi giấy phép](docs/QUYEN-VA-PHAM-VI.md).

| Nội dung | Hiện tại |
|---|---|
| Mục học | **11.290**: 8.363 từ vựng, 2.393 bản ghi hán tự, 534 ngữ pháp |
| OpenJLPT N5–N1 | 7.808 từ, 2.383 hán tự, 526 ngữ pháp; dữ liệu tham khảo có giấy phép, chất lượng và trường ví dụ tùy bản ghi |
| Minna I bài 1–25 | **1.050 lượt từ theo bài** từ bộ danh sách cộng đồng được cấp phép |
| Minna II bài 26–50 | **810 liên kết từ/bài** nhận diện trong trang từ vựng/slide được cung cấp; cần đối chiếu, không phải kiểm kê từ mới đầy đủ |
| File của bạn | **26 PDF/PowerPoint, toàn bộ 1.464 trang/slide** |
| OCR | 1.306 trang ảnh đã xử lý, 1.290 trang trả chữ, không còn hàng chờ; 16 trang còn lại không nhận được chữ. Mọi ảnh gốc vẫn xem được |
| Ngân hàng | **55.976 câu**, gồm thẻ theo chiều và bài luyện theo mẫu |
| Đề luyện | **15 đề**, ba đề/cấp N5–N1, 30 câu/đề và 40 phút luyện tập; không phải đề JLPT chính thức |
| Anh–Việt | **155.139 mục từ** offline, có dạng biến đổi và nghĩa riêng |
| KanjiVG | **2.383 SVG** local |
| Tài nguyên web | **1.168 liên kết** từ 42 trang danh mục Tiếng Nhật Đơn Giản; chỉ lưu metadata |
| Audio sách thực tế | **Chưa có file**; player, ZIP import, transcript và inbox đã sẵn sàng |

[data/CONTENT_REPORT.json](data/CONTENT_REPORT.json) ghi số liệu, nguồn/snapshot và từng file. Tổng từng nguồn không cộng trực tiếp thành tổng mục do tái sử dụng mục trùng và giữ bộ mẫu cũ. Nhãn JLPT là tham khảo, không phải danh sách chính thức.

**Phạm vi sách:** app đã nạp toàn bộ trang của file bạn cung cấp. Chưa có bản quét sách chính Minna I hoặc toàn bộ sách bài tập bổ trợ; những quyển/đề còn thiếu không được tải từ nguồn không cho phép. Bài tập PDF/slide dùng bài làm theo trang và tự đánh giá, không tự đoán đáp án bị thiếu. Đề luyện tạo từ dữ liệu mở không phải đề JLPT chính thức hoặc bản chép đề Minna.

## Cách học

**Cập nhật theo yêu cầu sửa lỗi:** bấm từ mở nghĩa ngay tại chỗ; nghĩa tự lưu và bộ thẻ riêng ở **Từ của bạn**, có xuất CSV; flashcard chính có bảng chọn số từ/thời gian/chiều/nguồn; thêm **Đọc hiểu & điền từ** với mẫu N5 và đáp án thay thế. Kiểm tra nghĩa qua Claude/Free Dictionary là tùy chọn backend, không cản lưu offline. Xem [hướng dẫn và cấu hình](docs/SUA-LOI-VA-HUONG-DAN-HOC.md).

**Phân bộ Minna:** Minna 1 gồm bài 1–25; Minna 2 gồm bài 26–50. Dữ liệu bài 28–29 vừa nhập đã được gom vào Minna 2, chọn bài ngay trong bộ. File Markdown là thông tin truy vết, không phải một nguồn cần chọn riêng. Thẻ ngữ pháp hiển thị tên dễ hiểu; công thức nằm trong chi tiết. Gói nhập mới có trường `course` và ngữ pháp có `display_title` để tiếp tục cách tổ chức này.

**Nhận dữ liệu từ AI đọc ảnh SGK:** vào Create → Nhận dữ liệu Markdown từ AI, tải mẫu và xem trước file `.md` trước khi nhập. Quy cách tên `data_YYYY-MM-DD_bai26-27_v1.md`, một khối JSON đã kiểm tra schema, từ vựng/ngữ pháp có bài và nghĩa Anh/Việt. Câu mới là nháp; mục trùng không bị ghi đè. Bộ mẫu và hướng dẫn gửi AI ở [dataset/templates/ai-markdown](../dataset/templates/ai-markdown/GUI-CHO-AI.md). Có CLI `scripts/import_markdown.py` để kiểm tra inbox hoặc nhập bằng `--apply`; không tự chạy mã gửi trong Markdown.

Chọn **N5 / N4 / N3 / N2 / N1** ở góc trên, tùy chọn được lưu trên trình duyệt.

- **Courses**: từ vựng, flashcards, ngữ pháp, hán tự, nghe, bài tập sách, đề luyện. Có bài Minna 1–25 và 26–50 với Xem từ / Ôn thẻ / Bài tập khi có dữ liệu. N3–N1 theo dữ liệu mở JLPT.
- **Tài nguyên web**: tìm/lọc liên kết theo cấp độ, giáo trình, năm đề thi và loại nội dung; lưu mục yêu thích, ghi chú và tiến độ. Mở **Ghi chú & file** để gắn PDF/PPT/audio đã có hoặc nạp từ máy, rồi mở trong trình đọc/player của app. File trùng nội dung dùng lại bản đã có và giữ cấp độ của bản đó. Nút **Cập nhật liên kết** chỉ đọc URL trong các trang danh mục cho phép, không sao chép nội dung bài, đề, lời giải, sách hoặc audio. Báo cáo lượt quét tại `data/resource-index/latest-audit.json`. Danh mục không bảo đảm mọi trang đích còn hoạt động.
- **Library**: tìm Nhật/cách đọc/Anh; lọc loại, nguồn, bài; có phân trang. Chi tiết có ví dụ, cách kết hợp, on/kun, nét và lịch ôn.
- **Nút VI**: ưu tiên nghĩa nguyên cụm, dạng từ, sau đó bảng nghĩa từng từ. Cụm chưa có được ghi rõ là bảng từ vựng, không giả làm bản dịch câu. Có thể lưu nghĩa riêng theo ngữ cảnh. Nguồn từ điển có mục tự động, chưa được duyệt hết.
- **Today**: thẻ đến hạn trước, sau đó 0/5/10 mục mới mỗi ngày UTC. Câu sai/Again trở lại một lần cuối phiên. FSRS riêng Nhật→Anh, Anh→Nhật và chữ→cách đọc, retention mục tiêu 0.9.
- **Sách & bài tập**: mở mọi trang, lọc bài/phần, tìm chữ; làm bài, tự đánh giá và lưu theo trang. Có thể chỉnh chữ OCR/phân loại đã kiểm tra. Bản ảnh là nơi đối chiếu, file gốc không bị sửa.
- **Listening**: nạp nhiều file/ZIP, gắn bài/sách, điều chỉnh tốc độ, lặp A–B. Có transcript thì chấm bản chép, chưa có thì chỉ lưu bài nghe.
- **Đề luyện**: đồng hồ, chọn lại câu, lưu nháp, nộp và xem giải thích cuối bài. Thời gian tiếp tục chạy khi rời trang; nháp ở trình duyệt này. Điểm không quy đổi thành thang JLPT.
- **Create**: CSV → sinh nháp → sửa → Approve/Reject; hàng câu có phân trang.
- **Progress**: hoạt động, câu yếu, chủ đề, thời gian, lịch sử kiểm tra. Không trộn tự đánh giá flashcard vào độ chính xác bài tập được chấm.

Phím tắt: Space lật thẻ; 1 Again, 2 Hard, 3 Good, 4 Easy. Tạm dừng khi nhập; Enter tôn trọng IME. Furigana và sáng/tối ở góc trên.

## Nạp thêm

**Sách:** Sách & bài tập → chọn loại → nạp PDF/PPTX/PPT tối đa 150 MB. PDF/PPTX ảnh có OCR nền khi engine đã cài; có nút OCR trang ảnh và cập nhật kết quả. PowerPoint trên máy này đã được xuất thành PDF để giữ hình/bố cục. PPT cũ trên máy khác chưa có PowerPoint nên chuyển sang PDF trước để xem đủ đồ họa.

**Quét thư mục:** chạy **import-books.cmd** để quét các file ở thư mục NihonGo, chuẩn bị OCR trong tools/, xuất PowerPoint nếu có và nhận dạng. Bản đồ trang của hai scan hiện tại chốt bằng SHA-256 ở `data/minna-page-map.json`, không áp cho sách khác phiên bản.

**CSV:** UTF-8/BOM, tối đa 5 MB, bắt buộc `type,japanese,english`. Type: vocab/kanji/grammar. Tùy chọn reading, example_ja, example_en, level, tags, onyomi, kunyomi, han_viet, strokes, radical. Nhiều cách đọc cách bằng `|`; ô chứa dấu phẩy cần ngoặc kép. Trùng type+japanese+reading thì báo dòng, không ghi đè. Sau nhập cần sinh và duyệt câu.

**Ngân hàng đề:** Đề luyện → Tải file mẫu → điền JSON → Nạp ngân hàng JSON. Mỗi câu dùng item_id hoặc japanese+english+reading; có kind, prompt, answers, choices, explanation, direction, metadata. Tối đa 5 MB/500 câu. Duyệt câu trong Create, rồi chọn Đề nháp chờ duyệt → Phát hành. Đề chưa duyệt đủ không được làm. File nạp lặp không nhân bản.

**Audio:** xem [AUDIO_GUIDE.md](AUDIO_GUIDE.md) để lấy liên kết 3A/JLPT và cách nạp. Có thể đặt file vào `data/inbox/N5/audio`, N4/audio hoặc N3/audio rồi Quét thư mục audio. Tên `L26_01.mp3` giúp nhận bài; file trùng nội dung bị bỏ qua. Giọng Nhật Web Speech local vẫn dùng được cho bài nghe mẫu nếu hệ điều hành có giọng, không gọi cloud ngầm.

## Nguồn và giấy phép

| Nguồn | Quyền sử dụng |
|---|---|
| [OpenJLPT](https://github.com/evanclan/OpenJLPT) | CC BY-SA 4.0; giữ nguồn JMdict/KANJIDIC2, Jonathan Waller và các liên kết Tatoeba |
| [Minna I community list](https://github.com/5ifty6ix/minna-no-nihongo-game) | Abdullah Gazi, CC BY-NC 4.0: **chỉ phi thương mại**; đổi cấu trúc, bỏ trường Bengali, không chạy JS tải về |
| [thichhoc-dict](https://github.com/thichhoc-org/thichhoc-dict) | CC BY-SA 4.0; nguồn WordNet 3.1, CMUdict, Wiktionary. Đổi cấu trúc SQLite, giữ nội dung nghĩa; dữ liệu phái sinh giữ cùng giấy phép |
| [KanjiVG](https://kanjivg.tagaini.net/) | Ulrich Apel và cộng tác viên, CC BY-SA 3.0; SVG nguyên bản, hoạt ảnh thay cách hiển thị |
| File sách/audio cá nhân | Giữ bản quyền gốc; không gắn giấy phép mở cho sách |

Giấy phép/snapshot gốc nằm ở `data/sources/*/manifest.json`, LICENSE/README đi kèm, `frontend/public/kanji/COPYING`; ghi nguồn đọc được trong About & help. Các nguồn khác giấy phép có dấu nguồn riêng, không tuyên bố toàn database dùng chung một giấy phép mở.

## Sao lưu

SQLite dùng WAL và migration cộng thêm bảng/cột, giữ lịch cũ. **Back up progress** dùng SQLite backup API khi app đang mở. Audio/sách/cache nằm ngoài DB: sao lưu thêm `data/media`, `data/imports`, tài liệu ở thư mục cha và snapshot nguồn. Khi khôi phục, dừng app, giữ bản dự phòng rồi thay data/app.db. Không chép riêng app.db đang chạy WAL để backup. Bản trước mở rộng ở data/backups/.

Ngày quota/biểu đồ theo UTC; hạn ôn chi tiết theo múi giờ trình duyệt. Từ 30 thẻ đến hạn trong lựa chọn thì tạm ngưng thêm mới. Một phiên tối đa 100 thẻ đến hạn. Tập viết là khung luyện, không nhận diện/chấm chữ viết tay.

## Phát triển và kiểm thử

Từ gốc: `.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --host 127.0.0.1 --port 8001`.
Từ frontend: `npm.cmd run dev`, mở http://127.0.0.1:5173, Vite proxy về backend cổng 8001; có thể đặt biến LINGUAFORGE_API để đổi địa chỉ backend dev. Sau sửa frontend: `npm.cmd run build`, khởi động lại server.

```powershell
# Gốc
.\.venv\Scripts\python.exe -m pytest -q
# frontend
npm.cmd test
npm.cmd run build
npx.cmd playwright install chromium
npm.cmd run test:e2e
```

Test dùng DB riêng; Playwright cổng 8011, data/e2e-<pid>.db, ảnh/trace trong frontend/test-results. Xem [TEST_REPORT.md](TEST_REPORT.md).

Script dữ liệu theo thứ tự: fetch_open_data.py → import_open_data.py → import_minna_vocab.py → build_practice.py trong scripts/, rồi `download_kanji.py --all`, `scripts/write_content_report.py`. Nạp lại có khóa/hash chống trùng. OCR có kiểm tra TSV, cache và nhận dạng bổ sung cho slide ít chữ; có lớp chữ thiếu thì vẫn xem ảnh.

API docs ở `/docs`: items/library, catalog/curriculum, questions, session/answers/reviews, documents/pages, media, translate/translations, question-bank/exam-sets, stats/export. Server chỉ nghe loopback, một người dùng, không có xác thực để đưa lên mạng công cộng.

Linux dùng `.venv/bin/python`, `npm` và Tesseract có jpn/eng/vie; bước xuất PowerPoint gốc dùng Office trên Windows, PDF sẵn có vẫn chạy trên Linux.
