# YÊU CẦU BÀN GIAO DỮ LIỆU SCAN / OCR CHO LINGUAFORGE

**Phiên bản đặc tả:** 1.1 · **Schema:** `linguaforge-md/1` · **Ngày:** 30/12/2026.

**Bổ sung phân bộ và trình bày:** gói Minna phải khai báo `course: "minna-1"` cho bài 1–25 / N5 hoặc `course: "minna-2"` cho bài 26–50 / N4. Bài 25 thuộc Minna 1. Dữ liệu được ghép vào đúng bộ; tên file chỉ dùng truy vết. Mỗi mục ngữ pháp gửi thêm `display_title` (tối đa 200 ký tự), ví dụ “Hoàn thành hành động và sự tiếc nuối”; công thức vẫn giữ trong `japanese` / `formation`. Hai trường `course` và `display_title` là các trường được phép bổ sung trong schema hiện tại, ngoài bảng trường cơ bản bên dưới.

Tài liệu này gửi trực tiếp cho bên scan hoặc AI xử lý ảnh. Dữ liệu bàn giao phải theo đúng quy cách dưới đây để nhập vào website mà không cần sửa thủ công.

## 1. Sản phẩm phải bàn giao

Mỗi đợt gửi gồm:

1. **Một file `.md`, mã hóa UTF-8**, chứa dữ liệu có cấu trúc theo mục 3–5.
2. Thư mục `images/` chứa ảnh gốc đã dùng để trích xuất, nếu đợt xử lý có ảnh. Không chỉ gửi đường dẫn ảnh trên máy của bên scan.
3. Phần **“Báo cáo đối soát”** và **“Cần xác nhận”** trong chính file `.md`, đặt ngoài khối JSON.

Có thể nén cả thư mục để vận chuyển, nhưng bên nhận phải giải nén rồi chọn file `.md` để nhập. App hiện không tự nhập gói ZIP của luồng Markdown, không tự OCR ảnh kèm theo và không chạy mã lập trình do bên scan gửi.

Ví dụ bố cục bàn giao:

```text
ban-giao-bai28-29/
  data_2026-12-30_bai28-29_v1.md
  images/
    bai28-trang01.jpg
    bai28-trang02.jpg
    bai29-trang01.jpg
```

Ảnh phải rõ, đúng chiều, không cắt mất mép bảng hoặc ghi chú cần nhập. Ghi rõ trang nào thiếu, mờ, chụp trùng hoặc bị cắt; không tự xem những trang này là đã hoàn thành.

## 2. Quy tắc đặt tên file

```text
data_YYYY-MM-DD_bai<SỐ_BÀI>_v<PHIÊN_BẢN>.md
```

Ví dụ hợp lệ:

- `data_2026-12-30_bai28_v1.md` → `lessons: [28]`.
- `data_2026-12-30_bai28-29_v1.md` → `lessons: [28, 29]`.
- `data_2026-12-30_bai28-29-30_v2.md` → `lessons: [28, 29, 30]`, version 2.

Tên file dùng ASCII, không thêm khoảng trắng, `(1)`, hậu tố “final”, tên cấp độ hoặc tên người gửi. Không dùng `data_N4_bai2829.md`.

Ngày phải có thật và trùng `sent_date`. Liệt kê từng bài theo thứ tự tăng dần. Dấu `-` là dấu phân cách, **không phải khoảng bài**: `bai28-30` chỉ biểu thị `[28, 30]`; muốn gồm cả bài 29 phải ghi `bai28-29-30`.

Mỗi file chỉ có một cấp độ JLPT. Ngày, danh sách bài và version phải khớp tuyệt đối giữa tên file và JSON. Nếu đã gửi một gói rồi thay đổi nội dung, giữ ngày/nhóm bài của gói và tăng `v2`, `v3`… Không âm thầm thay nội dung dưới tên `v1` cũ.

## 3. Cấu trúc Markdown bắt buộc

File có thể có tiêu đề, ghi chú hoặc bảng để người đọc xem, nhưng phải có **đúng một khối fenced JSON**, mở bằng dòng `\`\`\`json` và đóng bằng dòng `\`\`\``. Khi soạn file thật, dùng ba dấu backtick thông thường, không có ký tự gạch chéo trước chúng.

Máy chỉ nhập khối JSON này. Các bảng Markdown và phần diễn giải bên ngoài **không được tự chuyển thành mục học**. Không gửi riêng bảng từ vựng hoặc văn bản OCR thuần rồi coi là đã đúng chuẩn.

JSON phải hợp lệ: dùng dấu nháy kép, không có comment, không có dấu phẩy thừa, không lặp tên khóa. Dùng số cho `version` / `lesson`, mảng cho `lessons` / `items` / `images`, boolean `true` hoặc `false` cho `needs_review`. Không thay trường không biết bằng `null`; dùng chuỗi rỗng cho trường chuỗi tùy chọn hoặc bỏ trường đó.

**Giới hạn:** tối đa 5.242.880 byte/file Markdown, 500 mục/file, 100 tên ảnh. Nếu vượt, tách thành các nhóm bài không trùng nhau. Nếu chỉ một bài đã vượt 500 mục, liên hệ bên nhận để chia gói; schema hiện chưa có `part` nên không tự thêm trường này.

## 4. Trường cấp gói

| Trường | Bắt buộc | Kiểu / giới hạn | Quy định |
|---|---|---|---|
| `schema_version` | Có | Chuỗi | Chính xác `linguaforge-md/1` |
| `sent_date` | Có | Chuỗi ngày ISO | `YYYY-MM-DD`, khớp tên file |
| `version` | Có | Số nguyên 1–9999 | Khớp hậu tố `vN` |
| `level` | Có | Chuỗi | Một trong `N5`, `N4`, `N3`, `N2`, `N1` |
| `lessons` | Có | Mảng 1–50 số bài | Mỗi bài từ 1 đến 50, không lặp; khớp tên file |
| `source` | Có | Chuỗi 1–1000 ký tự | Tên sách, quyển/ấn bản nếu biết, trang đã xử lý, căn cứ phân loại bài/cấp |
| `images` | Không | Mảng tối đa 100 chuỗi | Tên ảnh tương đối; mặc định `[]` |
| `items` | Có | Mảng 1–500 mục | Theo mục 5 |

Không thêm khóa như `vocabulary`, `grammar`, `romaji`, `confidence`, `answer_key`, `metadata` vào gói hoặc mục. Schema hiện không nhận những khóa này; thông tin bổ sung đặt trong `notes` hoặc phần báo cáo bên ngoài JSON.

## 5. Trường của từng mục học

| Trường | Bắt buộc | Giới hạn | Nội dung |
|---|---|---|---|
| `id` | Có | 1–80 ký tự | Chỉ chữ ASCII, số, `-`, `_`; ví dụ `b28-v001`, `b29-g001` |
| `type` | Có | Chuỗi | Chỉ `vocab` hoặc `grammar` |
| `lesson` | Có | Số nguyên 1–50 | Phải có trong `lessons` |
| `japanese` | Có | 1–500 ký tự | Từ/cụm/cấu trúc tiếng Nhật, không dùng tiêu đề tiếng Việt thay cho mẫu ngữ pháp |
| `reading` | Không | Tối đa 500 ký tự | Kana của mục nếu đọc xác định được; mặc định `""` |
| `english` | Có | 1–2000 ký tự | Nghĩa Anh; không ghi nghĩa Việt vào trường này |
| `vietnamese` | Có | 1–2000 ký tự | Nghĩa Việt, đúng ngữ cảnh trong nguồn |
| `formation` | Không | Tối đa 4000 ký tự | Cách kết hợp của ngữ pháp; mặc định `""` |
| `notes` | Không | Tối đa 4000 ký tự | Giải thích, ghi chú tay, điểm cần kiểm tra và nguồn ảnh/trang |
| `example_ja` | Không | Tối đa 2000 ký tự | Một câu ví dụ tiếng Nhật có căn cứ từ nguồn |
| `example_en` | Không | Tối đa 2000 ký tự | Bản dịch Anh của đúng câu ví dụ |
| `example_vi` | Không | Tối đa 2000 ký tự | Bản dịch Việt của đúng câu ví dụ |
| `page` | Không | Tối đa 80 ký tự | Chuỗi như `"12"`, `"12–13"`; không gửi số nguyên |
| `needs_review` | Không | Boolean | Mặc định `true`; bên scan phải gửi `true` cho mục cần đối chiếu |

**Yêu cầu chất lượng bàn giao:** ngoài các ràng buộc schema, bên scan phải điền `page` và nguồn ảnh trong `notes` khi có ảnh; mục grammar phải có `formation` và giải thích trong `notes`. Những yêu cầu chất lượng này do người nhận đối soát, không phải tất cả đều được máy tự kiểm tra.

Không trùng `id` trong cùng gói. Không lặp tổ hợp `type + japanese + reading`, kể cả ở hai bài khác nhau trong cùng gói. Khi một từ xuất hiện nhiều lần, giữ một mục chính, ghi các lần xuất hiện/bài/trang còn lại trong `notes` và báo cáo đối soát. Nếu cần mỗi bài một liên kết độc lập cho cùng từ, tách bàn giao theo từng bài; không tạo cách đọc giả để vượt kiểm tra trùng.

## 6. Quy tắc đọc và chuẩn hóa

### Từ vựng

- Giữ đúng Kanji/Kana, dấu trường âm `ー`, âm ngắt `っ`, tiểu tự `ゃゅょ`, dấu dakuten/handakuten.
- Tách nhãn nhóm động từ `I / II / III`, loại tính từ và ngữ cảnh ngoặc vuông khỏi từ chính; giữ chúng trong `notes`. Không làm mất ngữ cảnh khi bỏ khỏi `japanese`.
- Không tự đổi thể lịch sự sang thể từ điển hoặc sửa cách dùng trong sách nếu chưa thống nhất. Giữ cách biểu đạt nguồn và ghi rõ mọi chỉnh lý.
- Không đoán cách đọc của Kanji chưa rõ. Để `reading: ""` và ghi vấn đề trong `notes` nếu từ và nghĩa đã xác định chắc chắn.

### Ngữ pháp, ví dụ và ghi chú

- Mỗi cấu trúc/nghĩa sử dụng là một mục có `type: "grammar"`. `japanese` là mẫu Nhật; tiêu đề giải thích Việt và cách ghép đặt trong `formation` / `notes`.
- Nếu cùng một mẫu có nhiều cách dùng, gộp giải thích vào một mục phù hợp hoặc trao đổi cách chia; không tạo mục trùng khóa trong một gói.
- Phân biệt **[NGUỒN IN]**, **[GHI CHÚ TAY]**, **[DỊCH AI]**, **[CẦN ĐỐI CHIẾU]** trong `notes` khi phù hợp. Đây là nhãn trong chuỗi ghi chú, không phải khóa JSON mới.
- Nếu ảnh chỉ có nghĩa Việt, có thể bổ sung bản dịch Anh để tương thích hệ thống, nhưng phải ghi `[DỊCH AI] Nghĩa Anh do AI dịch từ nghĩa Việt; cần duyệt.` Không gọi bản dịch này là nguyên văn sách.
- Không dựng lại câu Nhật từ một đoạn dịch Việt rồi trình bày như câu Nhật đã có trong ảnh. Câu ví dụ chưa có đối ứng thì để trống trường tương ứng và liệt kê vấn đề.
- Không tự bịa đáp án bài tập, hội thoại bị thiếu hoặc nội dung ở trang chưa được cung cấp.
- Schema v1 chỉ có một bộ `example_*` mỗi mục. Các ví dụ bổ sung có thể giữ trong `notes` trong giới hạn 4000 ký tự, hoặc ghi nguyên văn ở phụ lục Markdown; **phụ lục không được nhập tự động**. Báo rõ phần nào chỉ được lưu ở phụ lục, không cắt bớt âm thầm.
- Luồng này chưa có schema nhập riêng bài tập/đề thi hoặc hội thoại nhiều lượt. Không ép chúng thành từ vựng rồi tuyên bố đã nhập đủ mọi chức năng; giữ ở phụ lục và báo cho người nhận.

### Nội dung mờ hoặc chưa chắc chắn

- Nếu không xác định được `japanese`, `english` hoặc `vietnamese`: chưa đưa mục đó vào `items`.
- Liệt kê nguyên vị trí ảnh/trang/dòng, phần đọc được và câu hỏi cần xác nhận ở phần **“Cần xác nhận”** bên ngoài JSON.
- Không dùng `???`, `TBD`, chuỗi rỗng hoặc nghĩa tự đoán để lấp trường bắt buộc cho qua kiểm tra máy.
- Không bỏ sót âm thầm. Mọi dòng/bảng trong phạm vi được giao phải được phân loại: đã nhập, gộp trùng, chỉ lưu phụ lục hoặc cần xác nhận.

## 7. Quy tắc ảnh tham chiếu

- Dùng đường dẫn tương đối với dấu `/`, ví dụ `images/bai28-trang01.jpg`.
- Chỉ nhận đuôi `.jpg`, `.jpeg`, `.png`, `.webp`; khuyến nghị dùng tên ASCII, chữ/số/`-`/`_`.
- Không dùng URL, `C:\...`, đường dẫn bắt đầu `/`, dấu `\` hoặc thành phần `..`.
- Danh sách `images` ở cấp gói chưa ánh xạ tự động từng mục. Với mỗi mục, ghi tên ảnh và vị trí trong `notes`, số trang trong `page`.
- Máy chỉ kiểm tra định dạng tên ảnh, **không chứng nhận ảnh thật đã được gửi hay đọc đúng**. Bên scan phải bàn giao file ảnh và người nhận đối chiếu riêng.

## 8. Mẫu hoàn chỉnh

Khối dưới đây biểu diễn nội dung của một file `.md` mẫu. Phần dữ liệu là ví dụ minh họa định dạng, không phải xác nhận nội dung SGK ở trang được ghi. Khi bàn giao thật, thay tất cả thông tin mẫu bằng nguồn đã xử lý.

Tên file mẫu: **`data_2026-12-30_bai28-29_v1.md`**. Không nhập file mẫu này như dữ liệu mới nếu gói cùng tên/ngày/bài/version đã có trong hệ thống.

````markdown
# Bàn giao dữ liệu bài 28–29

## Báo cáo đối soát
- Ví dụ định dạng, không phải bản bàn giao SGK thật.
- Tổng: 2 mục = 1 từ vựng + 1 ngữ pháp.
- Nghĩa Anh do AI dịch, cần duyệt.

```json
{
  "schema_version": "linguaforge-md/1",
  "sent_date": "2026-12-30",
  "version": 1,
  "level": "N4",
  "course": "minna-2",
  "lessons": [28, 29],
  "source": "MẪU MINH HỌA ĐỊNH DẠNG; thay bằng tên sách, quyển, ấn bản và trang thật",
  "images": ["images/bai28-trang01.jpg", "images/bai29-trang01.jpg"],
  "items": [
    {
      "id": "b28-v001",
      "type": "vocab",
      "lesson": 28,
      "japanese": "踊ります",
      "reading": "おどります",
      "english": "dance",
      "vietnamese": "múa",
      "notes": "MẪU. [DỊCH AI] Nghĩa Anh cần duyệt. Ảnh tham chiếu minh họa: images/bai28-trang01.jpg; thay bằng vị trí thật.",
      "page": "MẪU",
      "needs_review": true
    },
    {
      "id": "b29-g001",
      "display_title": "Hoàn thành hành động và sự tiếc nuối",
      "type": "grammar",
      "lesson": 29,
      "japanese": "Vて しまいます",
      "reading": "",
      "english": "complete an action; express regret about an action",
      "vietnamese": "hoàn thành một hành động; biểu thị tiếc nuối",
      "formation": "Động từ thể て + しまいます",
      "notes": "MẪU. [DỊCH AI] Nghĩa Anh cần duyệt. Ghi lại giải thích thực tế từ nguồn tại đây; ảnh tham chiếu minh họa: images/bai29-trang01.jpg.",
      "example_ja": "",
      "example_en": "",
      "example_vi": "",
      "page": "MẪU",
      "needs_review": true
    }
  ]
}
```

## Cần xác nhận
- Không có trong ví dụ này. Bản bàn giao thật phải liệt kê các vị trí chưa đọc chắc chắn.
````

## 9. Báo cáo đối soát phải có trong mỗi file

Đặt bên ngoài JSON, gồm:

1. Tên sách/quyển/ấn bản, cấp độ, bài và danh sách trang/ảnh đã nhận.
2. Số ảnh đã xử lý; ảnh thiếu/mờ/trùng/cắt nếu có.
3. Tổng số mục trong `items`, tách `vocab` / `grammar` và theo từng bài.
4. Số dòng/mục gộp trùng và tham chiếu tới ID giữ lại.
5. Mục chưa nhập vì chưa đọc rõ, với ảnh/trang/vị trí và lý do cụ thể.
6. Nội dung chỉ giữ trong phụ lục, không nằm trong dữ liệu nhập tự động.
7. Những phần được AI dịch/biên soạn thêm và người/AI kiểm tra cuối.

Báo cáo phải khớp JSON. Bên scan chịu trách nhiệm đối soát đầy đủ với phạm vi ảnh được giao; máy không tự đánh giá “đã scan hết sách”.

## 10. Checklist trước khi gửi

- [ ] File `.md` UTF-8, đúng tên và đúng ngày/bài/version.
- [ ] Một cấp độ mỗi gói; `lessons` không lặp và khớp tên file.
- [ ] Đúng một khối JSON hợp lệ; không có khóa tự thêm.
- [ ] Mỗi mục đủ `id`, `type`, `lesson`, `japanese`, `english`, `vietnamese`.
- [ ] Không trùng ID hoặc tổ hợp type + japanese + reading trong gói.
- [ ] Nghĩa Anh và Việt đặt đúng trường; bản dịch AI được đánh dấu.
- [ ] Cách đọc, Kanji, dấu nhỏ và dạng động từ đã đối chiếu ảnh.
- [ ] Ngữ pháp có cấu trúc, cách dùng; câu ví dụ và bản dịch khớp nhau.
- [ ] Có nguồn ảnh/trang; ảnh tham chiếu thật đã được gửi kèm.
- [ ] Mục chưa rõ và phần chỉ nằm ở phụ lục đã được liệt kê.
- [ ] Đúng giới hạn 500 mục / 5.242.880 byte; ghi chú không vượt độ dài schema.
- [ ] Đã chạy kiểm tra hoặc gửi qua bước xem trước; không xem việc hợp lệ schema là bằng chứng OCR chính xác.

## 11. Kiểm tra và nghiệm thu

Schema chính thức đi kèm: **`schema.json`**. Bản mẫu rời: **`MAU-THAM-KHAO-BAN-GIAO.md`**; khi dùng thật phải đổi tên đúng quy tắc ở mục 2.

Nếu có source LinguaForge, kiểm tra file mà chưa thêm mục học, chạy từ thư mục `linguaforge`:

```powershell
.\.venv\Scripts\python.exe scripts\import_markdown.py "C:\duong-dan\data_2026-12-30_bai28-29_v1.md"
```

Hoặc dùng **Create → Nhận dữ liệu Markdown từ AI → Chọn .md & xem trước**. Chỉ bấm nhập khi đã đối chiếu. Bản thân bước nhập tạo thẻ nháp; người dùng còn cần duyệt thẻ trước khi học.

File sai cấu trúc bị từ chối cả gói, không nhập một phần. Bên scan phải sửa và gửi lại. File đúng schema nhưng OCR/dịch sai vẫn cần sửa nội dung.

Gửi lại nguyên gói không nhân đôi dữ liệu. Gửi nội dung khác dưới cùng ngày/bài/version bị báo xung đột. Version mới **không tự ghi đè** mục học cũ: giữ nguồn đề xuất mới để người nhận xử lý; không hứa rằng gửi `v2` sẽ tự sửa toàn bộ thẻ đã có.

## 12. Nội dung có thể gửi nguyên văn cho bên scan

> Vui lòng bàn giao theo đặc tả `linguaforge-md/1`: một file Markdown UTF-8, đúng tên `data_YYYY-MM-DD_bai28-29_v1.md`, chứa đúng một khối JSON theo schema và file mẫu đính kèm. Bắt buộc có từ/cấu trúc Nhật, nghĩa Anh, nghĩa Việt, bài, ID; giữ nguồn ảnh/trang và ghi rõ bản dịch AI. Không chỉ gửi bảng Markdown, không bỏ sót âm thầm hoặc đoán chữ chưa rõ. Gửi kèm ảnh đã dùng và báo cáo đối soát. Tự kiểm tra cấu trúc trước khi gửi; bản sửa phải tăng version.
