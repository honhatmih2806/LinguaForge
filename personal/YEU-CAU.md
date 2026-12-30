# Sổ yêu cầu phát triển

Ngày cập nhật: 30/12/2026. Trạng thái dùng: Mới nhận, Cần thông tin, Đang làm, Đã kiểm tra, Hoàn tất, Tạm hoãn.

| Mã | Yêu cầu | Trạng thái | Kết quả / đối chiếu |
|---|---|---|---|
| LF-001 | Tổ chức hệ học Minna N5/N4, JLPT N3 và thư viện | Hoàn tất trong phạm vi đã triển khai | Xem báo cáo chức năng; chưa phải đủ mọi sách/đề/audio |
| LF-002 | Luồng nhận Markdown từ AI scan | Hoàn tất | Template, kiểm schema, preview, nhập, câu nháp |
| LF-003 | Nhập bài 28–29, ghép vào Minna 2 | Hoàn tất | Một batch đã ghi nhận, 170 câu nháp; không tạo bộ chọn theo tên file |
| LF-004 | Sửa tra từ, nghĩa riêng, flashcard, đọc hiểu | Hoàn tất | Kiểm thử và hướng dẫn trong docs/SUA-LOI-VA-HUONG-DAN-HOC.md |
| LF-005 | Bỏ romaji chen câu và nguồn kỹ thuật trong phần học | Hoàn tất | Giữ câu Nhật và bản dịch Việt riêng |
| LF-006 | Giao diện toàn bộ tiếng Anh, giữ phần dịch Việt | Hoàn tất | Build, 60 backend + 3 unit + 24 E2E qua ở bản gần nhất |
| LF-007 | Báo cáo đầy đủ và thư mục personal tiếp nhận yêu cầu | Hoàn tất | Báo cáo, vai trò, mẫu, inbox và snapshot số liệu |
| LF-008 | Đưa mã nguồn và hồ sơ lên GitHub LinguaForge | Hoàn tất | Đã push nhánh main vào honhatmih2806/LinguaForge; commit đầu bccb0a1. Không đưa database, khóa API hoặc kho sách/audio cá nhân lên Git |

## Hạng mục có thể lên kế hoạch

Đây là danh sách nhu cầu còn lại, chưa được xem là đã triển khai hoặc đang tự chạy:

- Nhập audio đã có, đối chiếu bản sách và gắn track theo bài.
- Đối chiếu 170 câu nháp, duyệt sau khi xác nhận đáp án/nội dung.
- Kiểm kê độ phủ sách, bài và ngữ pháp theo giáo trình thực tế.
- Chuẩn hóa và đánh giá chất lượng từng nguồn raw trước khi nhập thêm.
- Cấu hình dịch vụ kiểm nghĩa nếu người dùng muốn dùng và cung cấp khóa qua môi trường.

Khi nhận việc mới, thêm hàng có mã tiếp theo và liên kết file inbox. Không đánh dấu Hoàn tất nếu chỉ mới viết kế hoạch hoặc bị chặn khi triển khai.
