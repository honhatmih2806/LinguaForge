# Nạp audio N5–N1

**Trạng thái cập nhật:** các nguồn raw mới tải chủ yếu là văn bản/JSON/CSV/TypeScript. Tatoeba mới có câu tiếng Nhật, chưa có audio hoặc cặp dịch. App hiện chưa có audio giáo trình trong ngân hàng nghe thật; file WAV demo là file im lặng. Gói RAR Minna II đã được kiểm tra trước đó có 225 MP3 bài 26–50, nhưng việc so sánh gói không đồng nghĩa đã nhập các track vào app. Xem [nguồn mới](../dataset/sources/NGUON-MOI.md).

Ứng dụng đã có player, tốc độ 0.5–1.5×, lặp A–B, gắn bài/sách, transcript và nghe chép. Chưa kèm bản ghi âm của bộ sách. Bạn tải file được phép từ nguồn chính thức, rồi nạp vào app; không cần chuyển cho mình qua chat.

| Cấp | Tài nguyên chính thức | Ghi chú |
|---|---|---|
| N5 | [Minna I Second Edition — Honsatsu audio](https://www.3anet.co.jp/np/en/resrcs/230020/) | Audio đi kèm sách chính, kiểm tra đúng ấn bản |
| N4 | [Minna II Second Edition — Honsatsu audio](https://www.3anet.co.jp/np/en/resrcs/240020/) | Có gói MP3, gồm hội thoại và phần câu hỏi |
| N5 | [Minna I Listening Tasks 25](https://www.3anet.co.jp/np/en/resrcs/234421/) | Dùng cùng sách Listening Tasks 25 tương ứng |
| N3–N1 | [JLPT — đề mẫu, audio và script](https://www.jlpt.jp/e/samples/sampleindex.html) | Chọn đúng cấp độ, tuân thủ điều kiện của nguồn |

Đã kiểm tra trang nguồn ngày 2026-12-29. Audio đi kèm sách chính và gói CD đầy đủ là các sản phẩm khác nhau: gói đầy đủ từ vựng/mẫu câu có thể trả phí hoặc chỉ cho nghe trực tuyến. Không cố tải phần chỉ được streaming.

## Cách nhanh nhất

1. Mở app → chọn **N5 / N4 / N3 / N2 / N1** ở góc trên → **Listening**.
2. Nhập **Bài số**, ví dụ `26`. Chọn sách tương ứng nếu muốn gắn file với sách.
3. Bấm **Nạp audio / ZIP** và chọn MP3/WAV/M4A/OGG/FLAC/AAC/OPUS hoặc ZIP chứa các file này.
4. ZIP tối đa **250 MB**; có thể chia thành nhiều gói. File trùng nội dung được bỏ qua.
5. Chọn một track để nghe. A và B lấy thời điểm hiện tại; bật **Lặp A–B** khi B > A.
6. Bấm **Thêm / sửa transcript của file**, dán transcript bạn có quyền sử dụng và lưu. Khi có transcript, **Kiểm tra bản chép** mới chấm đúng/sai. Chưa có transcript thì bài chép vẫn được lưu, không tự đoán đáp án.

## Cách nạp nhiều file bằng thư mục

Đặt file vào một trong ba thư mục:

```text
data/inbox/N5/audio/
data/inbox/N4/audio/
data/inbox/N3/audio/
```

Trong Listening bấm **Quét thư mục audio**. Tên như `L26_01.mp3`, `Lesson26_02.mp3` giúp tự gán bài. Với các tên chỉ có số track, hãy nhập bài khi upload hoặc đổi tên trước; app không đoán bài từ thứ tự track của nhà xuất bản.

File được chép vào `data/media/`, nên có thể giữ bản tải gốc ở nơi riêng. Sao lưu thêm thư mục này cùng với database; bản backup SQLite không chứa byte âm thanh.

## Đề hoặc script dạng PDF

Nạp PDF trong **Sách & bài tập**, chọn loại **Đề thi** hoặc **Bài tập**. Mở toàn bộ trang, làm bài và lưu đáp án theo trang. Nếu muốn chấm trắc nghiệm tự động, dùng mẫu JSON ở **Đề luyện → Tải file mẫu**, nạp ngân hàng, duyệt câu trong Create rồi phát hành đề. Hệ thống không tự bịa đáp án của bản quét thiếu đáp án.
