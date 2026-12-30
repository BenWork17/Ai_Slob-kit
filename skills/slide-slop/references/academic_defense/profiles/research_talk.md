# Kiểu slide: Báo cáo nghiên cứu (`research_talk`)

> **Đọc cùng:** [academic_defense_spec.md](../academic_defense_spec.md), [academic_defense_design.md](../academic_defense_design.md)
> **Dùng cho:** trình bày nghiên cứu **của mình** ở hội nghị, hội thảo, seminar của nhóm hoặc của trường
> **Người nghe:** người cùng ngành. Họ chưa đọc bài và muốn biết có gì mới

## 1. Nguyên tắc

- **Một thông điệp cho cả buổi.** Viết trước câu mà người nghe phải nhớ. Slide nào không phục vụ câu đó thì bỏ.
- **Nêu đóng góp sớm,** trong khoảng 1/5 thời gian đầu.
- **Trực giác trước, công thức sau.** Người nghe chưa đọc bài. Cho thấy ý tưởng bằng hình hoặc ví dụ, rồi mới viết ký hiệu.
- **Bài nói là lời mời đọc bài báo,** không phải bản tóm tắt đủ mọi mục. Chi tiết để ở slide dự phòng.
- **Người cùng ngành xét độ tin cậy.** Nêu số lần chạy và khoảng sai số nếu bài có.
- Phụ lục không bắt buộc. Nên có 1–3 slide dự phòng, đặt `is_appendix: true`.

## 2. Diện mạo: mảng màu lớn, một tiêu điểm

Người nghe xem lần đầu, ngồi xa và còn nhiều bài khác trong ngày. Mỗi slide phải thấy được ý chính trong 5 giây, rồi mới đọc chi tiết.

| Thành phần | Thiết kế |
|---|---|
| Màu chính, màu nhấn | Xanh rừng; xanh chanh cho đúng một chỗ cần nhìn trước |
| Bìa (`stage`) | Cả slide nền đậm, tên bài rất lớn; mép phải là các phần của bài nói, mỗi phần một khối. Có hình của nghiên cứu thì ghi vào `images` của bìa: hình thay cho danh sách phần và chạy hết mép phải |
| Dấu hiệu nhận biết | **Khối đậm lớn** ở các điểm mốc: `spotlight`, `blackboard`, `statement`, cột đậm của `pillars` |
| Bố cục chủ đạo | `bento`, `pillars`, `full`. Hạn chế `cards`: thẻ rời làm slide vụn |
| Nền đậm | 3–4 slide cho bài 20 phút: con số mở đầu, công thức cốt lõi, kết quả chính, thông điệp cuối |
| Độ dày | 35–60 từ mỗi slide, tối đa 4 ý. Khối đậm chứa ý chính, các khối nhạt chứa chi tiết |

## 3. Luồng slide

| # | Slide | 10 phút | 20 phút | `layout` · `composition` | Nội dung phải có |
|---|---|---|---|---|---|
| 1 | Bìa | 1 | 1 | `cover` | Tên bài, mọi tác giả, đơn vị, tên hội nghị |
| 2 | Vấn đề | 1 | 2 | `hero_metric` · `spotlight`; `bullets` kèm `illustration` hoặc `images` · `margin`; định nghĩa bài toán: `cards` · `ledger` | Một ví dụ nhìn thấy được, nguyên nhân, hệ quả; đầu vào và đầu ra |
| 3 | Ý tưởng và đóng góp | 1 | 1 | `cards` · `pillars`, `emphasis` cho cột của phương pháp đề xuất | 2–3 cột: từng thành phần làm gì, vì sao phải kết hợp |
| 4 | Công trình gần nhất, khác ở đâu | 0–1 | 1 | `as_is_to_be` · `versus` | Trái: cách hiện có kèm `[n]`; phải: cách của bài; `bullets`: cơ chế tạo ra khác biệt |
| 5 | Phương pháp: một hình tổng quan | 1 | 1 | `diagram_pipeline` · `full` | 3–5 bước, mỗi `detail` 6–14 từ, phần mới `highlight` |
| 6 | Phương pháp: từng phần mới | 1–2 | 4–5 | `illustration` · `bento` hoặc `full`; công thức: `anatomy`, một slide `blackboard`; hai thành phần: `versus`; các bước: `stairs` | Trực giác bằng hình hoặc ví dụ số, rồi công thức đủ năm phần (design, 6.1) |
| 7 | Thiết lập | Gộp vào kết quả | 1 | `table` hoặc `illustration` `proportion` · `bento` | Dữ liệu, quy mô, cách chia, độ đo, cấu hình chính |
| 8 | Kết quả chính | 1 | 1 | `chart` · `spotlight`; một con số: `hero_metric` · `bento` | Con số hoặc biểu đồ, mốc so sánh, điều kiện, phạm vi |
| 9 | Kết quả khác, bóc tách, trường hợp thua | 1–2 | 3–4 | `chart`, `table` · `margin`, `bento`, `full` luân phiên | Tiêu đề là kết luận; **Giải thích** hoặc **Hàm ý** |
| 10 | Hạn chế, phạm vi áp dụng | Gộp vào kết luận | 1 | `cards` · `ledger` | Nhãn là tên hạn chế, bên phải là ảnh hưởng tới kết luận |
| 11 | Kết luận | 1 | 1 | `bullets` · `statement` | `callout` là thông điệp của cả buổi, cụm chính trong `**…**`; ba ý: Phương pháp, Kết quả, Phạm vi |

- **Công thức không quá 1/4 số slide chính.** Độ đo quen thuộc (RMSE, MAE, F1), hàm mất mát phụ, suy dẫn, ví dụ tính tay: đưa vào phụ lục, trừ khi bài đề xuất chính công thức đó.
- **Không để ba slide công thức liền nhau.** Xen giữa bằng hình minh họa, `versus` hoặc `stairs`.
- **Theo loại nghiên cứu:** xây dựng hệ thống thì dành thêm một slide cho kiến trúc và một slide đo hiệu năng. Lý thuyết thì nêu định lý và ý chính của chứng minh, không trình bày từng dòng.

## 4. Cách viết

Giọng của người kể cho đồng nghiệp: vào thẳng vấn đề, nói cơ chế thay vì khen, so sánh cụ thể với ai trên cái gì. Số và tên trong các bảng dưới chỉ là ví dụ về cách viết.

### 4.1. Theo từng loại slide

| Slide | Tránh | Nên dùng | Vì sao |
|---|---|---|---|
| **Mở đầu** | "Outline" ở bài nói 10 phút | Slide đầu là vấn đề, có một ví dụ | Mất 1 phút mà người nghe chưa biết gì |
| **Vấn đề** | "Dữ liệu thiếu là một thách thức lớn" | "**Hệ quả:** Khó học quan hệ giữa các biến, nên khó dự đoán giá trị tiếp theo" | Nói thách thức đó gây ra điều gì |
| **Ví dụ mở đầu** | Mô tả bằng lời | `illustration` `grid` cho thấy ô nào thiếu, kèm "**Minh họa:** 5 trong 15 ô bị thiếu" | Nhìn thấy ngay |
| **Ý tưởng** | "Kết hợp ưu điểm của A và B" | "A cho biết chuỗi đang ở trạng thái nào; B cho biết trạng thái đó sẽ chuyển sang đâu" | Nói rõ mỗi phần đóng góp gì |
| **Đóng góp** | "Đề xuất một mô hình mới hiệu quả" | "**Đóng góp 1:** Trọng số các cụm thay đổi theo thời gian, thay vì cố định" | Người cùng ngành biết đúng chỗ mới |
| **Khác biệt** | "Khác với các phương pháp trước" | "[4] giữ trọng số cố định; ở đây LSTM cập nhật trọng số tại từng bước" | Có tên, có cơ chế |
| **Công thức** | Chép công thức rồi đọc từng ký hiệu | "**Cách đọc:** Ngày càng gần điểm thiếu thì trọng số càng lớn. **Ví dụ:** Với $\alpha = 0.5$, ngày liền kề có trọng số 0.61, ngày cách hai bước chỉ còn 0.14" | Trực giác và ví dụ trước ký hiệu |
| **Kiến trúc** | Dán hình kiến trúc của bài, không giải thích | Hình kèm "**(a)** …, **(b)** …, **(c)** …", hoặc `marks` đánh số lên hình | Người nghe biết nhìn vào đâu |
| **Huấn luyện** | "Huấn luyện end-to-end" | "**Vấn đề:** Chọn cụm là phép rời rạc, gradient không truyền qua. **Giải pháp:** Thay bằng phân phối mềm" | Nêu vấn đề rồi mới nêu kỹ thuật |
| **Kết quả** | "Our method outperforms all baselines" | "Ours beats B and C on X, ties with D on Y" | Kiểm tra được, có cả chỗ hòa |
| **Một con số** | "Đạt RMSE 0.49" | "RMSE 0.49 trên tập X, dùng 80 ngày bị khuyết để dự báo 20 ngày" | Con số không có điều kiện thì không so được |
| **Sai số** | "0.912 ± 0.004" không giải thích | "0.912 ± 0.004 (độ lệch chuẩn, 5 lần chạy)" | `±` có nhiều nghĩa |
| **Bảng** | Bảng 12 dòng chép từ bài báo | Biểu đồ các dòng cần so; bảng đầy đủ ở slide dự phòng | Không ai đọc được 12 dòng trong 40 giây |
| **Hạn chế** | "Còn một số hạn chế nhất định" | "**Chưa so sánh:** Chưa chạy mô hình đối chứng trên cùng dữ liệu, nên chưa biết mức cải thiện" | Nói trước điều người nghe sẽ hỏi |
| **Kết luận** | "Chúng tôi đã đề xuất và đánh giá…" | "Trọng số cụm **thay đổi theo thời gian** giúp dự báo được khi dữ liệu thiếu nhiều" | Một câu mang về, không phải nhật ký công việc |

### 4.2. Nhãn nên dùng

| Muốn nói | Nhãn |
|---|---|
| Vấn đề | `Minh họa`, `Nguyên nhân`, `Hệ quả`, `Đầu vào`, `Yêu cầu`, `Đầu ra` |
| Ý tưởng | Tên từng thành phần, hoặc `Đóng góp 1`, `Đóng góp 2` |
| Phương pháp | `Vấn đề`, `Giải pháp`, `Cơ chế`, `Vai trò`, `Cách đọc`, `Ví dụ` |
| Kết quả | `Kết quả`, `Giải thích`, `Hàm ý`, `Điều kiện`, `Ngoại lệ`, `Phạm vi` |
| Tiếng Anh | `Result`, `Explanation`, `Implication`, `Scope`, `Example`, `Mechanism` |

### 4.3. Khuôn câu

Điền bằng nội dung của bài. Thiếu một chỗ trống thì bỏ phần đó, không tự điền.

- Thông điệp: `[Cách làm] giúp [việc] trong [điều kiện]`
- Đóng góp: `[Thay đổi cụ thể], thay vì [cách trước đây]`
- Cơ chế: `Khi [tình huống], [thành phần] làm [việc], nên [kết quả]`
- So sánh: `Hơn [ai] trên [dữ liệu], ngang [ai] trên [dữ liệu], thua ở [trường hợp]`
- Phạm vi: `Đúng với [điều kiện đã thử]; chưa thử [điều kiện khác]`

### 4.4. Lời nói (`speaker_notes`)

Mỗi slide 40–75 giây. Câu đầu nói ý chính của khối đậm, câu sau chỉ vào bằng chứng, câu cuối nối sang slide sau bằng một câu hỏi mà slide sau trả lời. Slide công thức: nói trực giác và ví dụ trước, chỉ vào từng màu, không đọc từng ký hiệu.

## 5. Độ tin cậy của thực nghiệm

Với mỗi kết quả chính, tìm trong bài: số lần chạy, `±` là độ lệch chuẩn hay sai số chuẩn, có kiểm định hay không, mô hình so sánh chạy lại hay chép số từ bài khác.

- Bài có thì ghi vào `error_label`, đầu bảng hoặc một ý trên slide.
- Bài **không** có thì ghi vào báo cáo bàn giao. Không tự thêm, và không viết "ổn định" hay "có ý nghĩa thống kê".

## 6. Kiểm trước khi giao

**Nội dung**

- [ ] Nói được thông điệp của bài trong một câu, và câu đó là `callout` của slide Kết luận?
- [ ] Người chưa đọc bài hiểu được điểm mới sau slide số 3 hoặc 4?
- [ ] Mỗi khái niệm khó có hình minh họa hoặc ví dụ số trước công thức?
- [ ] Mỗi slide công thức có đủ `symbols`, cách đọc, ví dụ?
- [ ] Mỗi kết quả chính có điều kiện đo và lời giải thích lấy từ bài?
- [ ] Trường hợp hòa hoặc thua vẫn được nêu? Công trình liên quan có `[n]`?

**Hình thức**

- [ ] Thu ảnh còn 1/4, mỗi slide vẫn thấy một tiêu điểm?
- [ ] Có đủ các điểm mốc: vấn đề, công thức cốt lõi hoặc ý tưởng, kết quả chính, thông điệp cuối? Không có hai slide nền đậm liền nhau?
- [ ] Công thức không quá 1/4 số slide chính? Không có hai slide liền nhau cùng `composition`?
- [ ] Không slide chính nào dưới 30 từ, không khối màu nào gần như trống?
- [ ] Slide cuối phần chính là Kết luận, để lại trên màn hình trong lúc hỏi đáp?
