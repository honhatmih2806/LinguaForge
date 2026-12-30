# Hồ sơ làm việc LinguaForge

Đây là nơi tổng hợp hiện trạng, vai trò, quy tắc và yêu cầu phát triển hệ thống giữa chủ dự án và AI. Cập nhật ngày 30/12/2026.

| Tài liệu | Mục đích |
|---|---|
| [Báo cáo toàn bộ hệ thống](BAO-CAO-HE-THONG.md) | Chức năng, kiến trúc, số liệu, kiểm thử và phần còn thiếu |
| [Vai trò và quy tắc](VAI-TRO-VA-QUY-TAC.md) | Ai làm gì, nguyên tắc phát triển và bảo toàn dữ liệu |
| [Sổ yêu cầu](YEU-CAU.md) | Danh sách yêu cầu và trạng thái thực tế |
| [Mẫu yêu cầu](templates/YEU-CAU-MOI.md) | Sao chép vào inbox để đề xuất thay đổi |
| [Hướng dẫn tiếp nhận](inbox/README.md) | Cách gửi, đọc và xử lý yêu cầu mới |
| [Snapshot số liệu](snapshots/system-latest.json) | Số liệu kỹ thuật được đọc từ hệ thống, không chứa câu trả lời cá nhân |

Mã nguồn nằm ở `../linguaforge`. Tài liệu thô nằm ở `../dataset`. `personal` chứa hồ sơ phát triển; dữ liệu học mới tiếp tục đi qua luồng nhập của ứng dụng.

Khi bắt đầu công việc mới: đọc báo cáo, quy tắc, sổ yêu cầu và file mới trong inbox; đối chiếu mã nguồn trước khi thay đổi. Khi hoàn tất: ghi kết quả, bằng chứng kiểm tra và cập nhật báo cáo nếu hiện trạng thay đổi.

Đây là quy trình làm việc bằng file, chưa có dịch vụ tự theo dõi inbox hay tự triển khai. Chỉ cần gửi đường dẫn file yêu cầu trong hội thoại để AI tiếp nhận.

Làm mới số liệu, từ thư mục gốc NihonGo:

```powershell
.\linguaforge\.venv\Scripts\python.exe personal\scripts\refresh_snapshot.py
```

Script chỉ đọc database và API cục bộ; không thay đổi nội dung hoặc lịch học. Báo cáo Markdown cần được đối chiếu lại khi snapshot mới thay đổi.
