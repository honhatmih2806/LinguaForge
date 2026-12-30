# Cập nhật theo linguaforge-sua-loi.md

## 1. Bấm từ khi học

Từ ở khung xem trước Today mở cửa sổ nghĩa ngay tại Today. Trong phiên học và bài đọc, bấm từng từ để tra ngay tại chỗ. Đóng cửa sổ vẫn ở đúng thẻ/bài; nút **Xem trong Thư viện** là thao tác chuyển trang riêng khi có mục tương ứng. Nút VI cũng mở cùng cửa sổ và không làm bấm nhầm vào thẻ cha.

## 2. Nghĩa riêng và bộ thẻ riêng

Trong cửa sổ nghĩa, mở **Lưu nghĩa tiếng Việt của riêng bạn**. Nhập nghĩa và ngữ cảnh rồi lưu. Nút lưu bị khóa nếu ô nghĩa trống. Tra lại ưu tiên nghĩa của bạn trước từ điển offline; từ Anh không phân biệt hoa/thường, từ Nhật giữ nguyên chữ Nhật sau chuẩn hóa NFKC.

Nghĩa nằm trong bảng `user_entries`, không thay thế nội dung nguồn `dictionary_entries`. Các nghĩa cũ trong `translation_overrides` được nối vào luồng này. Sau khi lưu, nghĩa hiện ngay với nhãn **Nghĩa của bạn**.

Bấm **Đưa vào flashcard** để thêm vào bộ riêng. Trang **Từ của bạn** có tìm/lưu từ Anh hoặc Nhật, xuất CSV, ôn thẻ đến hạn hoặc luyện cả bộ. Bộ này dùng FSRS với bảng trạng thái/lượt ôn riêng, không biến từ Anh hay nghĩa Việt thành mục tiếng Nhật giả trong thư viện chính.

CSV xuất chỉ chứa nghĩa riêng, ngôn ngữ, ngữ cảnh, trạng thái và thời điểm sửa; không trộn tự động các bản ghi từ điển gốc. Một số chuỗi mở đầu bằng ký tự công thức được thêm dấu nháy đơn để mở an toàn trong bảng tính. Sao lưu SQLite bao gồm các bảng mới.

## 3. Phiên flashcard chính

Chọn Flashcard rồi bắt đầu: hệ thống hiện bảng cài đặt trước khi tạo phiên.

- Số từ: nút 5/10/20/50 hoặc tự nhập 1–500; mặc định 10.
- Thời gian: không giới hạn; 5/10/20 giây mỗi thẻ; tổng 5 hoặc 10 phút.
- Chiều: Nhật → Anh, Anh → Nhật hoặc trộn; mỗi từ được chọn một chiều trong phiên trộn.
- Nguồn phiên: đến hạn, từ mới chưa có lịch ôn, từ sai ở lần đánh giá gần nhất hoặc chủ đề. Vẫn giữ bộ lọc cấp độ, bộ sách/bài từ nơi bắt đầu.

Nếu không đủ từ được duyệt, báo số đang có; không tự bổ sung từ ngoài lựa chọn. Nguồn “Đến hạn” có thể không có thẻ; chọn “Từ mới” để học mới. Phiên cấu hình theo số từ không dùng hạn mức 10 mục/ngày của chế độ luyện hỗn hợp cũ.

Hết giờ một thẻ chỉ mở đáp án, không tự đánh giá. Đồng hồ thẻ dừng khi đã mở đáp án; thẻ sau đặt lại thời gian. Hết giờ tổng kết thúc phiên và đếm số thẻ đã tự đánh giá, số nhớ/cần ôn; thẻ chưa làm không bị tính sai. Phiên cố định không tự thêm lượt lặp khiến vượt số từ đã chọn. Cửa sổ từ điển tạm dừng đồng hồ và loại thời gian tra khỏi thời gian trả lời.

## 4. Kiểm tra qua API — tùy chọn

Lưu nghĩa luôn thực hiện trên máy trước. Backend có tác vụ kiểm tra sau khi lưu. Không cấu hình dịch vụ thì không gửi request kiểm tra ra ngoài và nghĩa vẫn dùng được.

### Claude

Khởi động từ PowerShell trong thư mục `linguaforge`, cấu hình biến môi trường **chỉ cho backend**:

```powershell
$env:ANTHROPIC_API_KEY = 'THAY_BANG_KHOA_CUA_BAN'
$env:ANTHROPIC_MODEL = 'claude-haiku-5-5'
$env:LINGUAFORGE_MEANING_CHECK = 'claude'
.\.venv\Scripts\python.exe run.py --port 8001
```

Nếu server đang chạy, dừng đúng phiên đó trước rồi khởi động với biến môi trường mới; launcher có thể tái sử dụng server cũ. Không ghi khóa vào React, Git, file dữ liệu hoặc ảnh chụp. Mã hiện tại gọi HTTPS Messages API trực tiếp, không bắt buộc cài thêm SDK `anthropic`. Model có thể đổi bằng biến `ANTHROPIC_MODEL`.

Từ, nghĩa và ngữ cảnh được gửi tới Claude khi đã cấu hình. Kết quả đúng → `verified`, chưa phù hợp → `needs_review` với gợi ý; không tự sửa nghĩa của bạn. “Verified” chỉ có nghĩa đã qua kiểm tra tự động, không phải chứng nhận chắc chắn. Lỗi mạng/kết quả sai định dạng giữ `user` và cho thử lại. Kết quả về muộn bị bỏ qua nếu người dùng đã sửa nghĩa trong lúc chờ.

Tham chiếu API/model: https://platform.claude.com/docs/en/api/messages và https://platform.claude.com/docs/en/models/overview.

### Free Dictionary API

```powershell
$env:LINGUAFORGE_MEANING_CHECK = 'dictionary'
```

Chỉ tra từ Anh qua `api.dictionaryapi.dev`, xác nhận tìm được từ chứ **không xác minh nghĩa Việt**, nên không nâng trạng thái thành verified. Nguồn này không áp dụng cho từ Nhật.

Để tắt kiểm tra ngoài mạng: `LINGUAFORGE_MEANING_CHECK=none`. Khóa/model không trả về frontend; API cấu hình chỉ cho biết provider, trạng thái cấu hình và tên model.

## 5. Đọc hiểu / điền từ

Trang **Đọc hiểu & điền từ** lọc theo cấp độ hiện tại. Có bài mẫu N5 `わたしの一日` trong `dataset/reading/001.json`, lấy từ ví dụ người dùng cung cấp trong file yêu cầu. Chưa tự tuyên bố có đủ bài đọc mọi cấp.

Đọc bài, tra từ tại chỗ, chọn phương án và nộp. API công khai của bài không trả đáp án, giải thích hoặc bản dịch trước khi nộp. Kết quả hiển thị điểm, giải thích và bản dịch. Phần điền từ cho gõ hoặc chọn từ sau khi chọn ô; một từ có thể dùng nhiều lần. Ô 3 của mẫu chấp nhận cả `へ` và `に`.

Bài được thêm bằng JSON trong `dataset/reading`, giữ cấu trúc của file mẫu. `id` không trùng, level hợp lệ, đáp án trắc nghiệm là chỉ số bắt đầu từ 0. Các khóa `cloze.answers` phải khớp đúng các vị trí `{1}`, `{2}`… trong văn bản. Không tự chạy JavaScript/HTML từ file bài đọc. Kết quả làm bài lưu ở `reading_attempts`; nếu file bài đổi sau khi mở, phải mở lại trước khi nộp.

## API đã thêm

| API | Mục đích |
|---|---|
| PUT `/dictionary/user` | Lưu nghĩa/ngữ cảnh trước, kiểm tra nền sau |
| GET `/dictionary/en/{word}` hoặc `/dictionary/ja/{word}` | Ưu tiên nghĩa riêng rồi dữ liệu offline |
| GET `/dictionary/user`, GET `/dictionary/export` | Danh sách nghĩa riêng / CSV |
| POST `/dictionary/user/check`, GET `/dictionary/config` | Thử kiểm tra lại / trạng thái cấu hình |
| POST/GET `/dictionary/cards`, POST `/dictionary/cards/review` | Bộ flashcard riêng và lịch FSRS |
| GET `/study-session`, GET `/study-session/topics` | Phiên flashcard cấu hình theo số từ/nguồn/chiều |
| GET `/reading`, GET `/reading/{id}`, POST `/reading/{id}/answer` | Bài đọc, nội dung chưa lộ lời giải và chấm bài |

Các luồng này dành cho web local một người dùng như bản hiện tại; không phải API công khai đã có tài khoản/phân quyền nhiều người.
