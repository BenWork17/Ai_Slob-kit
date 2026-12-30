# Tiêu chuẩn thiết kế: `academic-defense`

> **Phụ trách:** M2 · **Cập nhật:** 30/12/2026 · Đọc cùng `academic_defense_spec.md` và `styles/academic-defense.yaml`

File này nói slide **phải trông và lập luận thế nào**, dùng chung cho cả ba kiểu slide. Phần riêng của từng kiểu (diện mạo, thứ tự slide, bố cục nào cho slide nào) nằm ở `profiles/<deck_type>.md`. Bộ dựng tự lo được phần nào thì xem spec, mục 9.

Ba câu hỏi để quyết định mọi lựa chọn thiết kế:

1. Người xem cần tin điều gì sau slide này?
2. Bằng chứng nào làm họ tin?
3. Cách trình bày nào giúp họ thấy bằng chứng đó nhanh nhất?

## 1. Mạch lập luận và cấu trúc nội dung

**Nguyên tắc:** bộ slide đi từ đầu đến cuối theo trình tự của một nghiên cứu. Khi bài gốc có thứ tự hợp lý thì giữ thứ tự đó.

### 1.1. Trình tự chuẩn

| Phần (`section`) | Vai trò | Tỷ lệ thời gian |
|---|---|---|
| 1. Giới thiệu | Bối cảnh → vấn đề → câu hỏi nghiên cứu | 10–15% |
| 2. Công trình liên quan | Đã có gì, còn thiếu gì, nghiên cứu này khác ở đâu | 5–10% |
| 3. Phương pháp | Ý tưởng → cách làm → dữ liệu, độ đo, điều kiện thực nghiệm | 25–30% |
| 4. Kết quả | Bằng chứng cho từng câu hỏi, theo thứ tự của báo cáo | 35–40% |
| 5. Thảo luận | Ý nghĩa, đóng góp, hạn chế, phạm vi áp dụng | 10% |
| 6. Kết luận | Trả lời câu hỏi nghiên cứu, hướng tiếp theo | 5% |
| Tài liệu tham khảo, Phụ lục | Tra cứu, trả lời câu hỏi | Không tính giờ |

- **"Công trình liên quan" đứng trước Phương pháp,** kể cả khi bài báo đặt nó gần cuối. Người nghe cần biết đã có gì mới hiểu được điểm mới. Phần này quá ngắn thì gộp vào Giới thiệu.
- **Trong phần Kết quả, giữ thứ tự của bài gốc.** Chỉ đổi khi slide trước dùng khái niệm mà slide sau mới giải thích.
- Phần nào báo cáo không có thì bỏ, và đánh số lại cho liền nhau.
- Tỷ lệ thời gian là gợi ý. Trường hoặc hội nghị có quy định riêng thì theo quy định đó.

Căn cứ: hướng dẫn của [Đại học Illinois](https://courses.physics.illinois.edu/PHYS496/sp2022/Lectures/JCTemplate.pdf) (vấn đề → công trình trước → điểm mới → phương pháp → kết quả → kết luận → nhận xét), [Đại học Cape Town](https://www.cs.uct.ac.za/mit_notes/research_methods/pdfs/chp17.pdf) (công trình liên quan trước phần của mình). Không có một chuẩn chung bắt buộc cho mọi trường. Riêng việc đặt Nhận xét vào Thảo luận, trước Kết luận, là lựa chọn của style này để buổi nói kết thúc ở câu trả lời.

### 1.2. Bắt buộc

- **Một slide, một ý chính, đủ chi tiết để tự hiểu.** Viết câu chính ra trước khi chọn bố cục. Cần hai câu chính thì tách hai slide. Quanh câu chính phải có lý do, điều kiện hoặc ví dụ (mục 2.5).
- **Nối câu hỏi với câu trả lời.** Mỗi câu hỏi nghiên cứu có slide kết quả riêng, và được nhắc lại bằng đúng từ ngữ đó ở Kết luận.
- **Đóng góp của người trình bày phải tách rõ** khỏi phần kế thừa từ người khác.
- **Thứ tự trong một slide:** tiêu đề → bằng chứng (hình, bảng, công thức) → diễn giải. Không có dòng phụ dưới tiêu đề, không có chú thích dưới hình (mục 2.2).
- **Đưa số ra thì phải giải thích.** Slide kết quả có hai hoặc ba ý có nhãn: `**Kết quả:**` là điều đo được, `**Giải thích:**` là lý do nguồn nêu, `**Hàm ý:**` là điều suy ra trong phạm vi của nguồn.
- **Lý do phải lấy từ báo cáo.** Báo cáo không nêu lý do thì bỏ ý "Giải thích" và ghi vào báo cáo bàn giao. Không tự nghĩ ra lý do.
- **Tổng quan trước, chi tiết sau.** Vẽ toàn cảnh phương pháp trước khi vào công thức.
- **Khái niệm mới phải được giải thích trước khi dùng.** Từ viết tắt ghi đầy đủ ở lần đầu.

### 1.3. Số slide chính theo thời lượng (kiểu `thesis_defense`; hai kiểu còn lại xem file kiểu slide)

| Thời gian nói | Slide nội dung (không tính bìa, mục lục, trang ngăn phần, cảm ơn, tài liệu tham khảo, phụ lục) |
|---|---|
| 10 phút | 8–10 |
| 15 phút | 11–14 |
| 20 phút | 14–18 |
| 30 phút trở lên | 18–25 |

### 1.4. Ngoại lệ

- Slide mục lục (`toc`): có với `thesis_defense`. Với `research_talk` chỉ dùng khi nói từ 20 phút. `paper_review` không cần. Nêu 3–6 phần chính, mỗi phần kèm một câu ngắn.
- Trang ngăn phần (`section_divider`): chỉ dùng khi nói từ 30 phút, hoặc người dùng yêu cầu. Bài ngắn thì dòng tên phần là đủ.
- Slide "Cảm ơn": chỉ dùng khi người dùng yêu cầu. Nên dừng ở Kết luận trong lúc hỏi đáp để hội đồng còn nhìn thấy nội dung.
- Báo cáo có cấu trúc riêng do trường quy định: theo trường.

### 1.5. Lỗi cần tránh

Chép nguyên đoạn văn từ báo cáo. Dành nhiều slide cho kiến thức nền hơn cho kết quả. Kể theo trình tự thời gian làm việc. Kết quả xuất hiện trước khi người xem biết độ đo là gì.

## 2. Chữ trên slide

**Nguyên tắc:** cỡ chữ cho biết mức quan trọng. Người ngồi cuối phòng vẫn đọc được mọi chữ trên slide.

### 2.1. Cỡ chữ của từng phần

**Luôn dùng cỡ chuẩn.** Cỡ thấp nhất chỉ là giới hạn khi nội dung không thể rút gọn hoặc tách slide. Bộ dựng tự làm theo thứ tự này; số nằm ở `font_pt` trong YAML.

| Phần | Chuẩn (pt) | Thấp nhất (pt) | Kiểu |
|---|---|---|---|
| Tiêu đề bìa | 44 (`research_talk`: 50) | 32 | Đậm |
| Chữ khác trên bìa | 22 | 18 | Thường |
| Tên phần, phía trên tiêu đề (`section`) | 22 | 20 | Đậm, `accent` |
| Tiêu đề slide | 32 | 28 | Đậm, `text`; cả bộ dùng chung một cỡ |
| Nội dung: gạch đầu dòng, khối, cột, hỏi đáp, câu kết luận (`callout`) | 24 | 20 | Thường; nhãn của ý đậm và lớn hơn 4pt, màu theo vai trò (mục 3.2) |
| Bảng trong phần chính | 20 | 18 | Đầu bảng đậm |
| Bảng trong phụ lục | 18 | 16 | Đầu bảng đậm |
| Nhãn, trục, chú giải của biểu đồ | 18 | 16 | Thường |
| Sơ đồ, mốc thời gian | 24 | 18; chi tiết của bước: 16 | Tên bước đậm |
| Công thức chính | 36 (`blackboard`: lớn hơn khi đủ chỗ) | 24 | Cambria Math |
| Số nổi bật | 54; ở `spotlight`, `bento`: tới 80–96 | 32 | Đậm, trên khối đậm |
| Tài liệu tham khảo | 20 | 16 | Thường |

- Bảng ít hàng tự lên 22. Khối và cột ít chữ tự lên tới 28.
- Bộ dựng chỉ viết chữ dưới 16pt khi nội dung quá dài, và luôn kèm cảnh báo `shrunk to`. Gặp cảnh báo này thì rút gọn hoặc tách slide. Cỡ nội dung 24 bằng mức tối thiểu mà hội nghị [JSM](https://ww2.amstat.org/meetings/jsm/2025/presentationtips.cfm) yêu cầu; các con số còn lại là lựa chọn của style này.
- **Chữ nằm trong hình chép từ báo cáo** không tự lớn lên. Khi xem ảnh slide, nếu chữ trong hình nhỏ hơn khoảng 12pt thì: có số liệu → dựng lại bằng `chart`; hình nhiều khung → cắt lấy khung cần nói; còn lại → cho hình chiếm toàn chiều rộng và nói tên trục trong `bullets`.

### 2.2. Những dòng không đưa lên slide

Slide của style này **không có chân slide**. Không có lựa chọn nào để bật lại các dòng sau:

| Dòng | Thay bằng |
|---|---|
| Dòng nguồn ở cuối slide | Ghi đủ ở `source_citation`; bộ dựng chuyển vào ghi chú người nói |
| Số trang | Không có. Khi nói hoặc trả lời, gọi tên mục: "mục 3", "Phụ lục B" |
| Dòng phụ dưới tiêu đề (`subtitle`) ở slide nội dung | Một ý có nhãn, tên trục hoặc đầu bảng. Chỉ bìa và trang ngăn phần có `subtitle` |
| Chú thích dưới hình | `caption` là mô tả cho trình đọc màn hình, không hiện. Slide có hai hình thì `caption` thành tên ngắn phía trên từng hình |

Bỏ dòng nguồn **không có nghĩa là bỏ trích dẫn**: xem mục 7.

### 2.3. Giọng văn khách quan

Slide nêu điều đo được, phạm vi của nó và ai nói. Không nêu cảm nhận.

| Tránh | Nên dùng |
|---|---|
| Thấy gì | Kết quả |
| Vì sao | Giải thích (của tác giả) |
| Mấu chốt | Kết quả chính |
| Điểm mới | Đóng góp |
| Cách thường làm | Phương pháp tham chiếu |
| Là gì | Định nghĩa |
| Nếu chỉ nhớ một điều | Kết luận chính |
| Bài báo khác các bài trước ở đâu? | So sánh với công trình trước |
| Vượt trội, ấn tượng, đột phá, rất tốt | Con số, kèm điều kiện đo |
| Chứng minh rằng (khi chỉ có thực nghiệm) | Cho thấy, trong phạm vi… |

- **Tách ba loại nội dung bằng nhãn:** điều đo được (`Kết quả`), điều tác giả giải thích hoặc phỏng đoán (`Giải thích của tác giả`, `Giả thuyết`), điều người trình bày nhận xét (`Nhận xét`).
- Tiêu đề không đặt dạng câu hỏi. Câu hỏi nghiên cứu nằm trong nội dung slide thì được.
- Giữ đúng mức chắc chắn của nguồn: "có thể" không thành "là".
- Bộ dựng cảnh báo các từ thường gặp trong bảng trên. Nó không hiểu nghĩa câu, nên Agent vẫn phải đọc lại.

### 2.4. Quy tắc viết

**Bắt buộc**

- Một font duy nhất: Arial. Chỉ dùng hai độ đậm: thường và đậm.
- **Tiêu đề chủ đề** (`topic_title`): một dòng, tối đa 50 ký tự.
- **Tiêu đề kết luận** (`action_title`, dùng cho slide kết quả): một câu đủ chủ ngữ và vị ngữ, tối đa 90 ký tự, được xuống hai dòng.
- Cả bộ dùng chung một cỡ tiêu đề. Tiêu đề không có dấu chấm cuối.
- Mỗi ý có nhãn: `**Nhãn:** nội dung`. Nhãn 1–4 từ. Nội dung là câu ngắn đủ nghĩa, 10–25 từ. Tối đa 5 ý, không có ý con cấp hai.
- Căn trái mọi đoạn chữ. Khoảng cách dòng 1.0–1.15.
- In đậm tối đa 1 cụm từ trong mỗi ý, chỉ cho từ mang nghĩa chính.

**Ngoại lệ:** công thức dùng font toán học (Cambria Math). Chữ nghiêng chỉ dùng cho tên bài báo và tên biến. Bìa được xuống hai dòng.

**Lỗi cần tránh:** thu nhỏ chữ để nhét vừa; viết hoa toàn bộ cả câu; gạch chân; chép nguyên đoạn văn của báo cáo; một chữ rơi xuống dòng cuối.

### 2.5. Đủ chi tiết: slide phải tự giải thích được

Người xem mở lại file sau buổi nói vẫn phải hiểu slide. Slide chỉ có một hình và hai cụm từ là **chưa xong**.

| Loại slide | Số từ nên có | Ít nhất phải có |
|---|---|---|
| Có hình, bảng, biểu đồ | 35–60 | Bằng chứng và 2–3 ý: đọc hình thế nào, số nói gì, trong điều kiện nào |
| Công thức | 45–80 | Công thức, nghĩa của **mọi** ký hiệu, cách đọc, một ví dụ số |
| Chỉ có chữ | 40–75 | 3–5 ý, mỗi ý có lý do hoặc ví dụ |
| Một con số lớn | 35–60 | Con số, điều kiện đo, mốc so sánh, phạm vi |
| Kết luận | 35–60 | Câu trả lời, con số chính, giới hạn |

- **Giới hạn: 30–90 từ mỗi slide chính.** Dưới 30 thì bộ dựng nhắc `only … words under the title`; trên 90 thì cảnh báo `the limit is 90`. Đếm mọi chữ trừ tên phần; ô bảng và chữ trong hình minh họa chỉ tính cho mức 30, không tính cho mức 90. Phụ lục và tài liệu tham khảo không đếm.
- **Mỗi ý trả lời hai câu:** *điều gì* và *vì sao*, hoặc *điều gì* và *trong điều kiện nào*. Ý chỉ có một danh từ thì chưa đủ.

| Thiếu | Đủ | Đã thêm gì |
|---|---|---|
| "**Dữ liệu:** Bộ X" | "**Dữ liệu:** Bộ X gồm 5,000 chuỗi, mỗi chuỗi 100 ngày, 5 đặc trưng" | Quy mô, cấu trúc |
| "**LSTM:** Ghi nhớ chuỗi" | "**LSTM:** Đọc chuỗi trạng thái đã qua và dự đoán trạng thái tiếp theo" | Đầu vào, việc làm, đầu ra |
| "**Kết quả:** Tốt hơn" | "**Kết quả:** RMSE giảm từ a xuống b trên tập kiểm thử" | Độ đo, hai giá trị, tập dữ liệu |
| "**Hạn chế:** Dữ liệu ít" | "**Hạn chế:** Chỉ thử trên một bộ dữ liệu, nên chưa biết kết quả ở vùng khí hậu khác" | Ảnh hưởng tới kết luận |
| "**Tiền xử lý:** Điền giá trị thiếu" | "**Tiền xử lý:** Điền tạm ô thiếu bằng trung bình có trọng số của các ngày gần đó, để mạng có đầu vào đầy đủ" | Cách làm, mục đích |

**Slide còn trống thì thêm theo thứ tự này,** lấy từ báo cáo, không tự nghĩ ra:

1. Lý do hoặc cơ chế mà báo cáo nêu.
2. Điều kiện: bộ dữ liệu, cấu hình, số lần chạy.
3. Một ví dụ số trong báo cáo, hoặc phép tính lại từ số của báo cáo (ghi "Ví dụ").
4. Một hình minh họa khái niệm (`illustration`, mục 6.3).
5. Vẫn trống thì gộp với slide bên cạnh. **Không** thêm câu chung chung như "Đây là hướng nghiên cứu quan trọng".

Số trong hai bảng trên chỉ là ví dụ về cách viết.

## 3. Màu sắc

**Nguyên tắc:** màu mang thông tin. Slide dùng **mảng màu lớn chạm nhau và chạy ra tới mép**, không dùng khung viền, không dùng đường kẻ mảnh. Trên mỗi slide, mắt phải tới đúng một chỗ trước tiên.

### 3.1. Ba lớp màu

| Lớp | Tên trong YAML | Dùng cho | Bao nhiêu |
|---|---|---|---|
| **Nền** | `background`, `surface`, `accent_tint` | Vùng trắng cho hình, bảng, công thức; khối nhạt cho lời giải thích | 60–75% slide |
| **Màu chính** | `accent` và bản đậm hơn của nó | Khối đậm của slide, đầu bảng, tên phần, phương pháp đề xuất | 10–30%; slide nền đậm thì cả slide |
| **Màu nhấn** | `highlight` | **Chỗ cần nhìn trước**: con số chính, hàng kết quả của bảng, ô bị thiếu, mũi tên, số đánh trên hình, ô đang đứng ở gáy phần | Dưới 10%, một hoặc hai chỗ |

| Tên | `thesis_defense` | `research_talk` | `paper_review` |
|---|---|---|---|
| `accent` | `#1B4965` xanh hải quân | `#17503F` xanh rừng | `#6D2436` đỏ rượu |
| `highlight` | `#F4A64E` cam | `#CFE36A` xanh chanh | `#F3CE5E` vàng bút đánh dấu |
| `accent_tint` | tự tính | `#DCE9E2` | `#F1E3E0` |
| `surface` | `#F1F5F9` | `#F0F5F2` | `#F8F4F1` |
| `explain` (giải thích) | `#1F6B62` xanh lục | `#255C8A` xanh dương | `#2B5C78` xanh thép |
| `limit` (giới hạn) | `#9C3D26` nâu đỏ | `#9C3D26` nâu đỏ | `#7A5200` vàng đất |
| `chart_context` (mô hình so sánh) | `#8593A8` | `#82938A` | `#988A8D` |
| `chart_2`, `chart_3` | `#C8553D`, `#2A9D8F` | `#C8553D`, `#3F7CAC` | `#2F6F8F`, `#B7791F` |

Bộ dựng tự tính các bản nhạt, bản vừa, bản đậm và màu chữ đặt trên từng nền. Agent **không ghi mã màu** trong `slide_spec.json`; muốn đổi màu một khối thì đổi nhãn (3.2) hoặc `emphasis` (3.3).

### 3.2. Màu theo vai trò của nhãn

Ý viết dạng `**Nhãn:** nội dung`. Bộ dựng chọn màu khối theo **nghĩa của nhãn**, nên người xem tách được điều đo được, lời giải thích và giới hạn trước khi đọc.

| Vai trò | Nhãn bộ dựng nhận ra | Màu khối |
|---|---|---|
| Kết quả | Kết quả, Kết luận, Phát hiện | Khối đậm `accent`, nhãn màu sáng |
| Giải thích | Giải thích, Giả thuyết, Cơ chế, Nguyên nhân, Lý do, Hàm ý, Ý nghĩa, Vai trò, Mục đích, Đóng góp, Ví dụ, Minh họa | Khối `explain` nhạt |
| Giới hạn | Phạm vi, Điều kiện, Ngoại lệ, Hạn chế, Giới hạn, Rủi ro, và nhãn bắt đầu bằng Thiếu, Chưa | Khối `limit` nhạt |
| Trung tính | Mọi nhãn khác: Đầu vào, Dữ liệu, Bước 1, tên mô hình… | Khối `accent_tint` và `surface` xen kẽ |

Hai khối cùng vai trò đứng cạnh nhau thì khối sau đậm hơn một bậc, để vẫn thấy ranh giới mà không cần đường kẻ.

- Muốn đúng màu thì đặt đúng nhãn. Đừng đặt nhãn "Kết quả" cho một nhận xét.
- Một slide có 3 ý thì nên có ít nhất 2 vai trò khác nhau. Cả ba ý đều trung tính thì dùng `emphasis` để có điểm nhấn.

### 3.3. Một khối đậm mỗi slide

Thứ tự bộ dựng chọn khối đậm: ý được chỉ định bằng `emphasis` → con số lớn (`hero_metric`) → `callout` → ý có nhãn Kết quả. Đã có một khối đậm thì các khối khác nhạt.

`"emphasis": 2` nghĩa là ý thứ hai trong `bullets` (đếm từ 1) là khối đậm. Dùng khi ý quan trọng nhất không mang nhãn "Kết quả", ví dụ "Giải pháp", "Tỉ lệ khuyết", hoặc cột "Phương pháp đề xuất" trong `pillars`.

### 3.4. Bắt buộc

- **Biểu đồ nhấn mạnh (mặc định):** phương pháp đề xuất dùng `accent`, mọi thứ còn lại dùng `chart_context`.
- **Biểu đồ phân loại:** chỉ khi các nhóm ngang hàng nhau. Dùng theo thứ tự `accent`, `chart_2`, `chart_3`. Từ 4 nhóm trở lên thì tách thành nhiều biểu đồ nhỏ.
- **Một đối tượng giữ một màu** trên cả bộ slide.
- `highlight` là màu nền, không dùng làm chữ trên nền sáng vì không đủ tương phản. Trên nền đậm nó được dùng cho nhãn và con số.
- Không dùng màu làm tín hiệu duy nhất. Luôn kèm nhãn chữ, vì có người khó phân biệt màu.
- Tương phản chữ và nền từ 4.5; hình và nền từ 3.

**Ngoại lệ:** trường có màu riêng thì ghi `brand.palette_override: {"accent": "#…"}`; khi đó màu của trường thay cho màu của kiểu slide, và phải kiểm tra lại tương phản. Ảnh chụp hoặc hình trong báo cáo giữ màu gốc.

**Lỗi cần tránh**

| Lỗi | Vì sao là slop | Thay bằng |
|---|---|---|
| Gradient, glow, đổ bóng, nền ảnh | Trang trí, không mang nghĩa | Mảng màu phẳng |
| Mỗi thẻ một màu cho vui mắt | Người xem tưởng màu có nghĩa | Màu theo vai trò của nhãn |
| Tô màu nhấn 4–5 chỗ trên một slide | Chỗ nào cũng nổi thì không chỗ nào nổi | Một hàng, một số, hoặc một ô |
| Đỏ là xấu, xanh lá là tốt | Có người không phân biệt được | Mũi tên ↑ ↓ và chữ |
| Khung viền quanh hình, vạch ngang dưới tiêu đề | Cổ điển, tốn chỗ, không thêm thông tin | Khoảng trắng và mảng màu |

### 3.5. Gáy phần (chỉ `thesis_defense`)

Dải hẹp ở mép trái, mỗi ô là một phần của bài nói. Ô mang màu nhấn cho biết đang ở phần nào; ô `PL` (tiếng Anh là `A`) là phụ lục.

- Khi trình chiếu, **bấm vào một ô để nhảy tới slide đầu của phần đó**. Dùng khi hội đồng hỏi lại một phần, hoặc để mở phụ lục.
- Bộ dựng tạo gáy từ `section`. `4. Kết quả: tốc độ` và `4. Kết quả: chi phí` là cùng một phần. Từ 2 đến 10 phần thì có gáy.
- Không có trên bìa, mục lục, và khi dùng template của trường. Bật, tắt bằng `rail` của từng kiểu trong YAML.

## 4. Bố cục

**Nguyên tắc:** bố cục đi theo quan hệ giữa các ý. Chọn theo hai bước: **nội dung** quyết định `layout` (4.2), **điều muốn người xem nhớ** quyết định `composition` (4.4).

### 4.1. Lưới (16:9, 13.333 × 7.5 in)

| Vùng | Vị trí |
|---|---|
| Lề trái, phải | 0.65 in. Vùng dùng được rộng 12.03 in |
| Tên phần | Trên 0.35, cao 0.41 |
| Tiêu đề | Trên 0.76, cao tối đa 1.07 (hai dòng). Có logo ở trên thì hẹp lại 1.5 in |
| Nội dung | Cách tiêu đề 0.3, đến 7.08 |
| Cột bên | `margin` rộng 4.35 (33%), `anatomy` 4.7 (35%), `spotlight` 4.8 (36%), sát mép phải, từ đỉnh tới đáy slide |
| Dải khối ở đáy | `full`, `anatomy`, `blackboard`, `versus`, `statement`: cao theo chữ, chạy hết bề ngang |
| Gáy phần (`thesis_defense`) | Sát mép trái, rộng 0.36 |

Ba đường thẳng hàng phải giữ trên mọi slide: mép trái 0.65, đỉnh tên phần 0.35, đỉnh tiêu đề 0.76. Lật slide mà tiêu đề nhảy chỗ là lỗi.

### 4.2. Chọn `layout` theo nội dung

Tìm dòng **đầu tiên** khớp với câu chính của slide.

| Mã | Câu chính là… | `layout` và trường đi kèm |
|---|---|---|
| B1 | Một con số quan trọng, có bối cảnh so sánh | `metric_chart`: `chart` và `hero_metric` |
| B1b | Một con số đứng riêng | `hero_metric` và 2–3 ý có nhãn |
| B2 | So sánh độ lớn, xu hướng | `chart` |
| B3 | Cần giá trị chính xác, hoặc nhiều độ đo | `table` |
| B4 | Ý nghĩa của công thức | `two_col`: `math_latex`, `symbols`, và các ý Cách đọc, Ví dụ, Vai trò (mục 6.1) |
| B5 | Cách một hệ thống hoạt động | `diagram_pipeline` nếu là chuỗi 2–8 bước (nên 3–5); hai, ba khối trao đổi với nhau: `illustration` `exchange`; còn lại `two_col` kèm `images` |
| B6 | Hai, ba phương án khác nhau ở đâu | `two_col` kèm `columns`, hoặc `two_col` với 2 hình |
| B6b | Trước và sau, cũ và mới | `as_is_to_be` kèm `columns` |
| B7 | Một khái niệm hoặc bối cảnh | `bullets` kèm `images` của báo cáo, hoặc `two_col` kèm `illustration` (mục 6.3) |
| B8 | 2–6 ý ngang hàng (đóng góp, hạn chế) | `cards` |
| B9 | Câu hỏi và câu trả lời | `qa` |
| B10 | Chỉ có chữ, không thể vẽ | `bullets`, 3–4 ý |
| B11 | Việc diễn ra theo thời gian | `milestone_timeline` kèm `milestones` |

`toc`, `section_divider`, `references` có bố cục riêng. Với B8, B9 và mục lục, viết mọi ý dạng `**Nhãn:** Nội dung`, viết hoa chữ đầu của nội dung.

### 4.3. Bắt buộc

- Mọi khối bám vào lưới. Các khối cùng loại bằng nhau về chiều rộng và lề trong.
- Khối màu chạm nhau và chạy ra mép slide, hoặc cách nhau đúng một khe hẹp (`bento`). Không đặt khối lơ lửng giữa nền trắng.
- Bằng chứng chính chiếm **ít nhất một nửa** vùng nội dung.
- Nội dung xuống tới ít nhất 60% chiều cao. Chữ dùng ít nhất 42% chiều cao của các khối màu. Thấp hơn thì bộ dựng gợi ý (`content fills only`, `coloured blocks are … empty`): thêm nội dung theo mục 2.5, hoặc đổi sang bố cục nhỏ hơn.
- Tiêu đề và tên phần ở **cùng một vị trí** trên mọi slide, trừ bìa.

**Ngoại lệ:** bìa, và slide phụ lục có bảng lớn (được dùng hết vùng nội dung).

**Lỗi cần tránh:** nội dung dồn lên góc trái trên, nửa dưới bỏ trống; khối màu lớn chỉ chứa một dòng chữ; thêm hình trang trí để lấp chỗ trống; bảng 2 hàng kéo giãn cho đầy slide.

### 4.4. Chọn `composition`: mười hai cách sắp xếp

`composition` là một trường của slide trong `slide_spec.json`. Nó quyết định **mắt nhìn vào đâu trước**. Agent ghi cho **mọi** slide nội dung. Không ghi thì bộ dựng chọn theo thứ tự của kiểu slide trong YAML, có tránh lặp lại.

`█` khối đậm · `▒` khối vừa · `░` khối nhạt · khoảng trắng là nền trắng.

```text
 margin                  bento                   full                    spotlight
 ┌──────────────┬─────┐  ┌────────────────────┐  ┌────────────────────┐  ┌────────────┬───────┐
 │ Tiêu đề      │░Ý 1░│  │ Tiêu đề            │  │ Tiêu đề            │  │ Tiêu đề    │███████│
 │              │░░░░░│  │ ┌───────────┐██████│  │ ┌────────────────┐ │  │            │█KẾT███│
 │  BẰNG        │▒Ý 2▒│  │ │ BẰNG      │█Ý 1██│  │ │   BẰNG CHỨNG   │ │  │  BẰNG      │█LUẬN██│
 │  CHỨNG       │▒▒▒▒▒│  │ │ CHỨNG     │██████│  │ └────────────────┘ │  │  CHỨNG     │█TO████│
 │              │░Ý 3░│  │ └───────────┘──────│  │░Ý 1░░▒Ý 2▒▒░Ý 3░░░░│  │            │▓Ý 2▓▓▓│
 │              │░░░░░│  │ ░Ý 2░░░░  ▒Ý 3▒▒▒▒ │  │░░░░░░▒▒▒▒▒▒░░░░░░░░│  │            │▓▓▓▓▓▓▓│
 └──────────────┴─────┘  └────────────────────┘  └────────────────────┘  └────────────┴───────┘
 anatomy                 blackboard              ledger                  pillars
 ┌──────────────┬─────┐  ┌────────────────────┐  ┌────────────────────┐  ┌────────────────────┐
 │ Tiêu đề      │Kí   │  │█Tiêu đề████████████│  │ Tiêu đề            │  │ Tiêu đề            │
 │              │hiệu │  │████████████████████│  │█Nhãn 1█░Nội dung░░░│  │░░░░░░░▒▒▒▒▒▒███████│
 │  CÔNG        │░γ ░░│  │███ CÔNG THỨC ██████│  │███████░░░░░░░░░░░░░│  │░Ý 1░░░▒Ý 2▒▒█Ý 3███│
 │  THỨC        │ μ   │  │████████████████████│  │▓Nhãn 2▓▒Nội dung▒▒▒│  │░░░░░░░▒▒▒▒▒▒███████│
 │░Cách ░▒Ví ▒▒▒│░σ ░░│  │▓γ▓▓▓▓▓μ▓▓▓▓▓σ▓▓▓▓▓▓▓│  │▓▓▓▓▓▓▓▒▒▒▒▒▒▒▒▒▒▒▒▒│  │░░░░░░░▒▒▒▒▒▒███████│
 │░đọc  ░▒dụ ▒▒▒│ K   │  │░Cách đọc░░▒Ví dụ▒▒▒│  │█Nhãn 3█░Nội dung░░░│  │░░░░░░░▒▒▒▒▒▒███████│
 └──────────────┴─────┘  └────────────────────┘  └────────────────────┘  └────────────────────┘
 stairs                  statement               versus                  cards
 ┌────────────────────┐  ┌────────────────────┐  ┌────────────────────┐  ┌────────────────────┐
 │ Tiêu đề     ███████│  │████████████████████│  │ Tiêu đề            │  │ Tiêu đề            │
 │       ▒▒▒▒▒▒█Bước 3│  │█ MỘT CÂU RẤT TO  ██│  │░Cũ░░░░░░[→]█Mới███│  │ ┌────────┐ ░Ý 1░░░ │
 │       ▒Bước▒███████│  │█ TRÊN NỀN ĐẬM    ██│  │░· ý░░░░░░░░█· ý███│  │ │ BẰNG   │         │
 │░░░░░░░▒2▒▒▒▒███████│  │████████████████████│  │░· ý░░░░░░░░█· ý███│  │ │ CHỨNG  │ ▒Ý 2▒▒▒ │
 │░Bước 1▒▒▒▒▒▒███████│  │▓Ý 1▓▓▓▓Ý 2▓▓▓▓Ý 3▓▓│  │▒Cơ chế: …▒▒▒▒▒▒▒▒▒│  │ └────────┘         │
 └────────────────────┘  └────────────────────┘  └────────────────────┘  └────────────────────┘
```

**Khi slide có bằng chứng** (hình, bảng, biểu đồ, hình minh họa)

| `composition` | Trông thế nào | Dùng khi | Không dùng khi |
|---|---|---|---|
| `margin` | Bằng chứng trên nền trắng; cột khối màu chạy hết mép phải, mỗi ý một khối | Hình vuông hoặc đứng, biểu đồ, bảng 2–3 cột; 2–4 ý | Hình ngang (rộng gấp 1.9 lần cao trở lên) |
| `bento` | Lưới khối cách nhau khe hẹp: bằng chứng ở ô lớn, ý chính là ô đậm bên cạnh, các ý khác ở hàng dưới | 2–4 ý có mức quan trọng khác nhau; thiết lập thực nghiệm; tổng hợp kết quả | Bảng trên 5 cột; ý dài trên 30 từ |
| `full` | Bằng chứng rộng hết slide; các ý là dải khối màu ở đáy | Hình ngang, chuỗi bước, `exchange`, bảng từ 4 cột | Hơn 4 ý |
| `spotlight` | Cột đậm 36% bên phải, một câu kết luận cỡ 24–32 hoặc một con số rất to | **Kết quả quan trọng nhất**, con số gây chú ý | Slide phụ trợ; ngay sau một slide nền đậm |
| `cards` | Bằng chứng và thẻ rời | Phụ lục; khi các cách khác không vừa | Slide chính cần điểm nhấn |

**Khi slide có công thức** (`math_latex`)

| `composition` | Trông thế nào | Dùng khi |
|---|---|---|
| `anatomy` | Công thức lớn trên nền trắng; cột phải giải nghĩa **từng ký hiệu**; dải dưới là cách đọc và ví dụ. Ba ký hiệu đầu có cùng màu ở công thức và ở lời giải nghĩa | Công thức có 3–7 ký hiệu mới. Mặc định cho mọi công thức |
| `blackboard` | Cả slide nền đậm, công thức rất lớn; dải ký hiệu ở dưới; cách đọc và ví dụ ở đáy | **Công thức quan trọng nhất** của bài, 1 lần (nhiều nhất 2) mỗi bộ. Tối đa 6 ký hiệu, 3 ý |
| `margin`, `full` | Như trên, không có bảng ký hiệu riêng | Công thức đã giải thích ở slide trước |

**Khi slide chỉ có chữ** (mọi ý có nhãn)

| `composition` | Trông thế nào | Dùng khi | Không dùng khi |
|---|---|---|---|
| `ledger` | Nhãn trên gáy đậm bên trái, nội dung bên phải, mỗi hàng một dải màu | 2–5 cặp khái niệm và nội dung: đầu vào, yêu cầu, đầu ra; hỏi và đáp; tóm tắt | Các ý cần so theo chiều ngang |
| `pillars` | 2–4 cột cao bằng nhau, cột quan trọng là khối đậm. Nhãn kết thúc bằng số (`Câu hỏi 1`) thành chữ số rất lớn | Thành phần ngang hàng, câu hỏi nghiên cứu, đóng góp | Nhãn quá 5 từ |
| `stairs` | 3–5 cột cao dần, bậc cuối là khối đậm | Các bước dẫn tới một kết quả; quá trình phát triển; mức độ tăng dần | Các ý không có thứ tự |
| `bento` | Một ô lớn đậm và 1–4 ô nhỏ | Một ý chính và các ý bổ trợ | Các ý ngang hàng |
| `statement` | Cả slide nền đậm, `callout` cỡ 32–44, 1–4 ý ngắn ở dải dưới | Kết luận, thông điệp của buổi nói | Có hình, bảng; câu dài hơn 25 từ |
| `cards` | Thẻ rời | Phụ lục, câu hỏi dự đoán | |

**Khi so sánh hoặc có một con số**

| `composition` | Trông thế nào | Dùng khi |
|---|---|---|
| `versus` | Hai nửa chạm nhau, tràn ra mép. Với `as_is_to_be`, nửa phải là khối đậm và có mũi tên màu nhấn. Thêm được 1–3 `bullets` thành dải ở đáy | Trước và sau; đóng góp và hạn chế; hai phương án; hai thành phần của một hàm mục tiêu |
| `spotlight` | Con số cỡ tới 80 ở cột đậm; 2–5 ý thành các hàng bên trái | Con số mở đầu, quy mô vấn đề |
| `bento` | Con số ở ô đậm lớn; 1–4 ý ở các ô nhỏ: độ đo thứ hai, điều kiện, phạm vi | Kết quả chính là một con số |

**Trường nào vào chỗ nào**

| Muốn | Ghi trong slide |
|---|---|
| Câu kết luận to trong `spotlight` | `callout`. Không có thì bộ dựng lấy ý có nhãn Kết quả, rồi tới ý đầu tiên. Dưới 16 từ |
| Câu to trong `statement` | Bắt buộc có `callout`, kèm `bullets`. Đặt cụm chính trong `**…**` để nó mang màu nhấn |
| Khối đậm là một ý cụ thể | `emphasis`: số thứ tự của ý trong `bullets` |
| Số to trong `pillars` | Mọi nhãn cùng dạng `Tên + số`: `**Câu hỏi 1:** …`, `**Câu hỏi 2:** …` |
| Giải nghĩa ký hiệu | `symbols`, xem mục 6.2 |
| Đánh số trên hình | `marks`, xem mục 6.4 |

```json
{"section": "4. Kết quả", "layout": "chart", "composition": "spotlight",
 "title": "…", "title_kind": "action_title", "callout": "một câu kết luận, dưới 16 từ",
 "chart": {"…": "…"}, "bullets": ["**Giải thích:** …", "**Phạm vi:** …"]}
```

**Bộ dựng kiểm tra trước khi vẽ.** Bố cục được ghi mà không vừa nội dung thì nó vẽ cách khác và cảnh báo `does not fit this content`. Khi đó rút gọn chữ, hoặc chọn bố cục khác. Tên sai thì cảnh báo kèm các tên dùng được cho slide đó.

### 4.5. Nhịp của cả bộ

Bộ slide đơn điệu khi slide nào cũng là "hình trên nền trắng, chữ bên cạnh". Quy tắc, bộ dựng có kiểm tra:

| Quy tắc | Cách làm |
|---|---|
| Hai slide liền nhau **không** cùng `composition` | Đọc lại cả dãy `composition` trước khi dựng |
| Không quá **4** slide nền trắng liền nhau (`margin`, `full`, `anatomy`, `cards`) | Chen `bento`, `ledger`, `pillars`, `versus` hoặc một slide nền đậm |
| `margin` và `full` cộng lại không quá **1/2** số slide chính | Đổi bớt sang `bento` |
| Slide nền đậm (`spotlight`, `statement`, `blackboard`): khoảng **1 trên 5**, không đứng liền nhau | Chỉ cho con số mở đầu, công thức cốt lõi, kết quả chính, kết luận |
| `research_talk`: slide công thức không quá **1/4** số slide chính | Giữ công thức cần để hiểu điểm mới, còn lại vào phụ lục |
| Bộ từ 10 slide chính dùng ít nhất **6** `composition` khác nhau | |
| Slide Câu hỏi nghiên cứu và slide Kết luận nối được với nhau | Cùng nhãn `Câu hỏi 1`, `Câu hỏi 2`, cùng thứ tự |

Đổi bố cục vì nội dung khác, không đổi chỉ để cho khác. Chuỗi slide so sánh trực tiếp (ba bộ dữ liệu, cùng một biểu đồ) thì giữ nguyên, và bỏ qua gợi ý của bộ dựng.

**Ví dụ một dãy có nhịp** (kết cấu 14 slide chính): `margin` → `ledger` → `pillars` → `anatomy` → `bento` → `full` → `versus` → `blackboard` → `full` → `stairs` → `bento` → `anatomy` → `spotlight` → `statement`.

| Đơn điệu | Có điểm nhấn |
|---|---|
| Mọi slide: hình ở trên, ba thẻ ở dưới | `full` → `margin` → `spotlight` cho kết quả chính → `bento` |
| Ba công thức liền nhau trên nền trắng | `anatomy` → `versus` nói ý nghĩa → `blackboard` cho công thức cốt lõi |
| Đóng góp viết thành 4 gạch đầu dòng | `pillars` với `**Đóng góp 1:** …` và `emphasis` cho đóng góp chính |
| Kết luận là danh sách ý | `statement` với một câu trả lời, ba ý ngắn ở dải dưới |
| Ba slide nền đậm liền nhau để "nổi bật" | Một `spotlight` cho kết quả quan trọng nhất, hai slide kia nền trắng |

## 5. Biểu đồ và bảng

**Nguyên tắc:** người xem phải rút ra được đúng kết luận mà số liệu cho phép, không hơn.

### 5.1. Chọn dạng

| Cần cho thấy | Dạng |
|---|---|
| So sánh các mô hình trên một độ đo | Cột ngang, xếp giảm dần |
| Thay đổi theo tham số có thứ tự, từ 4 điểm trở lên | Đường |
| Thay đổi theo tham số, 2–3 điểm | Cột đứng, giữ thứ tự tham số |
| Đánh đổi giữa hai đại lượng | Điểm phân tán |
| Kết quả qua nhiều lần chạy | Cột hoặc đường kèm khoảng sai số. Chỉ khi nguồn có dữ liệu |
| Ma trận nhầm lẫn | Hình lấy từ báo cáo, hoặc bảng các cặp hay nhầm nhất |
| Nhiều độ đo, hoặc khác biệt dưới 2% chiều dài trục | **Bảng** |
| Một con số | Số nổi bật kèm bối cảnh so sánh |

Không dùng: biểu đồ 3D, biểu đồ tròn, hai trục tung, radar.

### 5.2. Biểu đồ: bắt buộc

- **Cột luôn bắt đầu từ 0.** Đường được bắt đầu khác 0, nhưng phải có dòng "Trục tung không bắt đầu từ 0".
- Có tên độ đo, đơn vị, bộ dữ liệu và chiều tốt: "recall@20 ↑", "RMSE ↓".
- Tối đa 8 cột hoặc 4 đường. Nhiều hơn thì chọn lọc theo 5.4.
- Ghi giá trị trực tiếp lên cột; khi đó bỏ đường lưới. Nhiều điểm thì chỉ ghi điểm đầu, cuối và điểm được nhắc tới.
- Từ hai dãy trở lên thì có chú giải. Dãy được nhấn mạnh dùng `accent`, các dãy còn lại phân biệt bằng nét liền và nét đứt.
- Nguồn có độ lệch chuẩn thì vẽ khoảng sai số và ghi rõ đó là gì.

### 5.3. Bảng: bắt buộc

- Phần chính tối đa 7 hàng × 6 cột, tính cả đầu bảng. Bảng lớn hơn đưa vào phụ lục.
- Số căn phải, chữ căn trái. Cùng một cột có cùng số chữ số thập phân **như trong nguồn**.
- Đơn vị và chiều tốt đặt ở đầu cột, không lặp lại trong ô.
- Giá trị tốt nhất in đậm (`bold_cells`). Bằng nhau thì in đậm cả hai.
- **Hàng cần nhìn trước** đặt vào `highlight_rows`: hàng đó mang màu nhấn. Chỉ một hàng mỗi bảng: phương pháp đề xuất, hoặc hàng mà tiêu đề nhắc tới.
- Bộ dựng vẽ đầu bảng là dải đậm, mỗi hàng một dải nhạt, không kẻ khung.

### 5.4. Trung thực với số liệu

- Cắt bớt hàng thì ghi rõ: "5/12 mô hình, đầy đủ ở Phụ lục A".
- **Không được bỏ hàng có kết quả bằng hoặc tốt hơn phương pháp đề xuất.**
- Chỉ so sánh các số cùng bộ dữ liệu, độ đo, cách chia dữ liệu. Khác điều kiện thì ghi rõ hoặc không so.
- Chỉ viết "có ý nghĩa thống kê" khi nguồn có kiểm định.
- Khác biệt nhỏ và không có kiểm định thì viết "gần bằng", không viết "tốt hơn".

### 5.5. Độ tin cậy của thực nghiệm

Hội đồng và người cùng ngành thường hỏi bốn điều này. Tìm trong báo cáo cho mỗi kết quả chính:

1. Chạy bao nhiêu lần?
2. `±` là độ lệch chuẩn (SD) hay sai số chuẩn (SE)?
3. Có kiểm định thống kê không, tên là gì?
4. Mô hình so sánh được chạy lại, hay chép số từ bài khác?

Báo cáo có thì ghi cạnh số liệu. **Không có thì ghi vào báo cáo bàn giao, không tự thêm.** Khi chỉ có một lần chạy, chênh lệch nhỏ viết là "gần bằng".

**Lỗi cần tránh:** cắt trục cột; tô đậm mọi số; dán ảnh chụp bảng; để người xem tự tìm kết luận; vẽ xu hướng từ 2 điểm.

## 6. Nội dung toán học và hình minh họa

**Nguyên tắc:** công thức có mặt để giải thích phương pháp, không để tạo cảm giác phức tạp. Người xem phải hiểu nó *làm gì* trước khi đọc từng ký hiệu. Slide chỉ có công thức và một câu là **chưa xong**.

### 6.1. Một trang công thức đủ gồm năm phần

| Phần | Ghi ở trường | Ví dụ cách viết |
|---|---|---|
| 1. Công thức làm gì | `title` | "Trọng số lớp tỷ lệ nghịch với số ảnh" |
| 2. Công thức | `math_latex` | |
| 3. Nghĩa của **mọi** ký hiệu mới | `symbols` | `n_c`: số ảnh của lớp $c$ trong tập huấn luyện |
| 4. Cách đọc thành lời | `bullets`: `**Cách đọc:** …` | "Lớp càng ít ảnh thì mỗi ảnh của lớp đó càng nặng trong hàm mất mát" |
| 5. Ví dụ số nhỏ | `bullets`: `**Ví dụ:** …` | "$N = 1000$, $K = 10$: lớp có 50 ảnh nhận $w_c = 2$, lớp có 200 ảnh nhận $w_c = 0.5$" |

Có thể thêm ý thứ ba: `**Vai trò:**` (vì sao phương pháp cần bước này) hoặc `**Điều kiện:**` (khi nào công thức dùng được). Số công thức trong nguồn ghi ở `source_citation`.

- **Ví dụ số** lấy từ báo cáo, hoặc tính từ công thức với số nhỏ tự đặt và ghi rõ nhãn "Ví dụ". Tự tính thì ghi phép tính trong `speaker_notes`. Không để người xem nhầm nó là kết quả thực nghiệm.
- Mỗi slide một công thức chính, tối đa hai nếu công thức sau suy ra từ công thức trước (dùng `aligned`).
- Ký hiệu giống hệt báo cáo và thống nhất trên cả bộ slide. Vector, ma trận in đậm nếu báo cáo in đậm.
- Công thức trên slide sửa được trong PowerPoint. Ảnh PNG 300 DPI chỉ để dự phòng. Cỡ thấp nhất 24pt.
- Sau khi dựng, so công thức trên slide với công thức gốc: chỉ số trên, chỉ số dưới, dấu mũ, giới hạn tổng, dấu trừ.

### 6.2. `symbols`: giải nghĩa từng ký hiệu

```json
{"section": "3. Phương pháp", "layout": "two_col", "composition": "anatomy",
 "title": "…", "math_latex": "w_c = \\frac{N}{K \\, n_c}",
 "symbols": [{"symbol": "w_c", "meaning": "trọng số của lớp $c$ trong hàm mất mát"},
             {"symbol": "n_c", "meaning": "số ảnh của lớp $c$"}, {"symbol": "N", "meaning": "tổng số ảnh huấn luyện"},
             {"symbol": "K", "meaning": "số lớp"}],
 "bullets": ["**Cách đọc:** …", "**Ví dụ:** …"], "source_citation": "Báo cáo, công thức (5)"}
```

- `symbol` là LaTeX, **không** có dấu `$`, viết giống hệt trong `math_latex` để bộ dựng tìm được và tô cùng màu.
- **Ba mục đầu được tô màu** ở cả công thức và lời giải nghĩa. Đặt ba ký hiệu quan trọng nhất lên đầu, không xếp theo thứ tự xuất hiện.
- `meaning` nói **nghĩa trong bài toán**, không chỉ đọc tên: "mặt nạ: 1 nếu có quan sát, 0 nếu thiếu", không viết "biến mặt nạ". Có đơn vị hoặc khoảng giá trị thì ghi. 5–14 từ.
- `anatomy` nhận 1–7 ký hiệu, `blackboard` tối đa 6. Nhiều hơn thì tách công thức, hoặc bỏ ký hiệu người nghe đã biết.

### 6.3. `illustration`: vẽ ý tưởng khi báo cáo không có hình

Dùng cho khái niệm khó hình dung bằng chữ. Bộ dựng vẽ bằng khối của PowerPoint nên sửa được.

| `type` | Cho thấy | Trường |
|---|---|---|
| `distributions` | Các phân phối nằm đâu, một giá trị rơi vào đâu | `curves`: 1–4 đường `{label, mean, sd, weight, highlight}`; hoặc `panels`: tối đa 3 ô `{title, curves}`; `marker`: `{x, label}`; `unit`; `sum`: `false` để không vẽ đường tổng |
| `exchange` | Hai, ba khối trao đổi gì với nhau | `blocks`: `{name, detail, input, output, highlight}`; `links`: `{from, to, label}` giữa hai khối cạnh nhau, đếm từ 0 |
| `grid` | Dữ liệu nào có, dữ liệu nào thiếu | `rows` 1–7 tên, `columns` 2–12 tên, `cells`: mỗi hàng một danh sách, ô thiếu ghi `null`; `legend`: `{observed, missing}` |
| `shift` | Cùng các nhóm, trước và sau một bước | `labels` 2–6 tên; `before`, `after`: `{label, values}` |
| `proportion` | Một tổng thể được chia thế nào | `unit`; `parts` 2–5 phần `{label, value, highlight}` |

```json
"illustration": {"type": "grid", "note": "Ví dụ minh họa: quan trắc trong 5 ngày",
  "rows": ["Nhiệt độ", "Độ ẩm"], "columns": ["Ngày 1", "Ngày 2", "Ngày 3"],
  "cells": [["28°C", null, "31°C"], ["80%", "84%", null]],
  "legend": {"observed": "Có quan sát", "missing": "Bị thiếu"}}
```

- **`note` bắt buộc khi số là ví dụ:** ghi "Ví dụ minh họa: …". Số thật thì lấy từ báo cáo và ghi `source_citation`.
- Chỉ dùng khi hình **trả lời được câu "nó hoạt động thế nào?"**. Không dùng để lấp chỗ trống. Tối đa khoảng 1 trên 4 slide chính.
- Hình của báo cáo đã rõ thì dùng hình của báo cáo.
- `exchange`, `shift`, `proportion` là hình ngang: hợp với `full` và `bento`. `distributions`, `grid` hợp với `margin` và `bento`.

### 6.4. `marks`: đánh số lên hình

Hình nhiều phần thì đánh số để lời giải thích chỉ đúng chỗ. `marks` là một trường của slide, mỗi ý một điểm, cùng thứ tự với `bullets`; `x`, `y` từ 0 đến 1, tính từ góc trái trên của hình.

```json
"images": [{"path": "…/lstm.png", "caption": "…"}],
"marks": [{"x": 0.24, "y": 0.47}, {"x": 0.37, "y": 0.45}, {"x": 0.66, "y": 0.42}],
"bullets": ["**Cổng quên:** …", "**Cổng vào:** …", "**Cổng ra:** …"]
```

Đặt điểm vào khoảng trống cạnh phần cần nói, không che chữ. Phải xem ảnh slide sau khi dựng để chỉnh lại toạ độ.

### 6.5. Viết LaTeX, thuật toán, chứng minh

- Dùng được: `\mathbf`, `\bm`, `\boldsymbol`, `\mathcal`, `\mathbb`, `\text`, `\textbf`, `\operatorname`, `\hat`, `\frac`, `\tfrac`, `\sum`, `\left( \right)`, `\lVert`, `\underbrace`.
- Ma trận, hệ, nhiều dòng: đặt trong `pmatrix`, `cases`, `aligned`. Không để `\\` đứng ngoài các khối này.
- Không dùng được: `\xrightarrow`, `\cancel`, `\newcommand` và một số ký hiệu hiếm. Chương trình sẽ báo tên lệnh bị lỗi.
- Gặp lệnh không dùng được thì đổi sang cách viết khác **cùng nghĩa**. Không có thì cắt ảnh từ báo cáo. **Không sửa toán học để dựng cho được.**
- **Ký hiệu trong câu chữ:** đặt giữa hai dấu `$`, ví dụ `$\alpha_N$`. Dùng được trong tiêu đề, `bullets`, `callout`, ô bảng. Số tiền như `$5` vẫn là chữ thường.
- **Thuật toán:** tối đa 8 bước, mỗi bước một dòng, đánh số. Chỉ rõ đầu vào, đầu ra và **bước nào là đóng góp mới**. Mã giả đầy đủ đưa vào phụ lục.
- **Chứng minh:** phần chính chỉ nêu định lý, điều kiện, ý tưởng trong 2–3 bước.

**Ngoại lệ:** slide phụ lục được bỏ ví dụ, nhưng vẫn phải giải thích ký hiệu.

**Lỗi cần tránh**

| Lỗi | Sửa |
|---|---|
| Công thức và một câu "Đây là công thức cập nhật trọng số" | Đủ năm phần ở 6.1 |
| Ký hiệu nhồi vào một ý: "$N$: số ảnh; $K$: số lớp; $n_c$: …" | Mỗi ký hiệu một mục trong `symbols` |
| `meaning`: "tham số gamma" | "hệ số cân bằng giữa phần động và phần tĩnh, từ 0 đến 1" |
| Bốn slide công thức liền nhau | Giữ công thức cần để hiểu điểm mới, còn lại vào phụ lục |
| Gõ `e_u` hoặc LaTeX ngoài dấu `$` trong ô chữ | `$e_u$` |

## 7. Trích dẫn và bằng chứng

**Nguyên tắc:** người xem biết điều này của ai; người trình bày biết nó nằm ở đâu. Slide chỉ cần phần đầu, ghi chú giữ phần sau.

| Ở đâu | Ghi gì |
|---|---|
| Trên slide | `[n]` ngắn ngay cạnh nội dung lấy của người khác: trong tiêu đề, gạch đầu dòng hoặc ô bảng |
| `source_citation` (vào ghi chú người nói) | Vị trí cụ thể: `Báo cáo, Bảng 4.2` · `Kaplan và cộng sự [1], Hình 6` · `Tính từ [2], Bảng 4` |
| Slide Tài liệu tham khảo | Danh sách đầy đủ. Bộ dựng tự thêm một dòng ghi hình nào lấy từ tài liệu nào |

**Bắt buộc**

- **Không ghi số trang** trong trích dẫn. Dùng số hình, bảng, công thức hoặc mục, vì số trang đổi theo phiên bản.
- Hình, bảng, số của người khác luôn phải có `[n]` nhìn thấy được. Thiếu thì bộ dựng cảnh báo `only in the notes`. Với `paper_review`, bài đang trình bày là `[1]`, đã có tên ở bìa nên không phải lặp lại trên từng slide.
- Nói về việc của người khác thì chủ ngữ là họ: "Các tác giả đề xuất", không viết "chúng tôi".
- Slide Tài liệu tham khảo chỉ gồm các mục có `[n]`, giữ đúng số thứ tự trong báo cáo. Mỗi mục có tác giả, tên bài, nơi công bố, năm, DOI hoặc arXiv **nếu báo cáo có**.
- Dùng một kiểu trích dẫn thống nhất, theo kiểu của báo cáo.

Căn cứ: [ANU](https://www.anu.edu.au/students/academic-skills/research-writing/presentations/structure) yêu cầu ghi nhận hình và số liệu của người khác, trích dẫn trên slide viết ngắn, và có slide danh sách tài liệu ở cuối.

**Lỗi cần tránh:** "theo nhiều nghiên cứu"; dán nguyên danh sách 40 tài liệu; URL trần; dùng hình của người khác mà cả bộ slide không ghi ở đâu.

## 8. Thiết kế từng loại slide

Cột "Bố cục" dùng mã ở 4.2; `composition` cho từng slide xem file kiểu slide. Báo cáo không có nội dung cho loại nào thì bỏ loại đó (spec, mục 2.4).

| Slide | Trả lời câu hỏi | Bố cục | Lỗi hay gặp |
|---|---|---|---|
| **Bìa** | Đề tài gì, của ai? | Riêng của từng kiểu (file kiểu slide, mục 2) | Quá nhiều logo, tự đặt lại tên đề tài |
| **Mục lục** | Buổi nói gồm những phần nào? | Riêng (`toc`) | Liệt kê mọi mục con |
| **Giới thiệu** | Vấn đề gì, quan trọng với ai? | B7 | Mở đầu chung chung như "Ngày nay…" |
| **Khoảng trống nghiên cứu** | Cách hiện có còn thiếu gì? | B6, B6b, hoặc B3 | Chê công trình khác mà không có nguồn; tự nghĩ ra khoảng trống |
| **Mục tiêu, câu hỏi nghiên cứu** | Bài này sẽ trả lời gì? | B8 hoặc B9 | Mục tiêu là việc làm ("tìm hiểu…") thay vì câu hỏi |
| **Tổng quan phương pháp** | Ý tưởng chính là gì? | B5 | Sơ đồ quá 7 khối; không chỉ ra phần mới |
| **Công thức, thuật toán** | Bước then chốt làm gì? | B4, mục 6 | Chép cả trang suy dẫn |
| **Thiết lập thực nghiệm** | Vì sao kết quả đáng tin? | B3 | Liệt kê mọi tham số; dùng độ đo mà không giải thích |
| **Kết quả chính** | Câu hỏi 1 được trả lời thế nào? | B1, B2, B3 | Tiêu đề "Kết quả"; chỉ đưa số mà không nói rút ra gì |
| **Kết quả so sánh, bóc tách** | Hơn ở đâu, nhờ thành phần nào? | B3, B2 | Chỉ khoe chỗ thắng |
| **Thảo luận** | Vì sao, và có nghĩa gì? | B6, B7 | Lặp lại số; suy đoán như sự thật |
| **Hạn chế** | Kết quả không áp dụng được ở đâu? | B8, B6 | "Do thời gian có hạn…"; giấu xuống phụ lục |
| **Kết luận** | Câu hỏi được trả lời ra sao? | B9 | Đưa ra thông tin mới; chỉ kể việc đã làm |
| **Tài liệu tham khảo** | Nguồn ở đâu? | B10 | Danh sách không khớp `[n]` |
| **Phụ lục** | Nếu bị hỏi thêm thì sao? | B3, B4 | Đổ mọi thứ còn thừa vào |

### 8.1. Nội dung phải có trên từng loại slide

Đủ mọi mục ở cột "Bắt buộc" rồi mới tới cột "Nên thêm". Báo cáo không có mục nào thì bỏ mục đó và ghi vào báo cáo bàn giao.

| Slide | Bắt buộc | Nên thêm để đủ chi tiết |
|---|---|---|
| **Bìa** | Tên đề tài đầy đủ, người trình bày, ngày | Giảng viên, đơn vị |
| **Mục lục** | 3–6 phần, tên trùng với `section` | Mỗi phần một câu 5–10 từ nói phần đó trả lời gì |
| **Giới thiệu** | Một tình huống cụ thể; đầu vào và đầu ra của bài toán | Nguyên nhân của khó khăn, hệ quả nếu không giải quyết, một ví dụ có số |
| **Khoảng trống** | Hướng đã có kèm `[n]`; điểm chưa giải quyết | Hệ quả của điểm đó, hướng của bài này |
| **Câu hỏi nghiên cứu** | 1–3 câu hỏi có đánh số, trả lời được bằng bằng chứng | Mỗi câu ghi đo bằng độ đo nào, trên dữ liệu nào |
| **Ý tưởng, thành phần** | Tên từng thành phần và việc nó làm | Đầu vào, đầu ra của từng thành phần; vì sao cần kết hợp |
| **Tổng quan phương pháp** | Chuỗi bước có đầu vào, đầu ra; phần mới đặt `highlight` | Mỗi bước một `detail` 6–14 từ: nhận gì, làm gì, đưa ra gì |
| **Công thức** | Năm phần ở mục 6.1 | Vai trò trong phương pháp, khi nào công thức không dùng được |
| **Thiết lập thực nghiệm** | Dữ liệu và quy mô, cách chia, độ đo, mô hình so sánh | Tỉ lệ thiếu, cấu hình ảnh hưởng kết quả, số lần chạy |
| **Kết quả chính** | Tiêu đề là kết luận kèm phạm vi; bằng chứng; **Giải thích** hoặc **Hàm ý** | Mức chênh so với mốc, điều kiện đo, trường hợp ngoại lệ |
| **So sánh, bóc tách** | Đủ mô hình so sánh, gồm trường hợp hòa và thua | Thành phần nào tạo ra khác biệt, bao nhiêu |
| **Thảo luận** | Giải thích có trong báo cáo | Trường hợp không như mong đợi |
| **Hạn chế** | 1–4 hạn chế, mỗi cái kèm **ảnh hưởng tới kết luận** | Hướng xử lý mà báo cáo nêu |
| **Kết luận** | Từng câu hỏi kèm câu trả lời và một con số | Giới hạn của kết luận, hướng tiếp theo nối với một hạn chế |
| **Phụ lục** | Một việc mỗi slide: bảng đầy đủ, ví dụ tính tay, cấu hình, câu hỏi dự đoán | Một ý nói cách đọc bảng |

### 8.2. Tiêu đề

**Tiêu đề slide kết quả là một kết luận có phạm vi**, và đặt `title_kind: "action_title"`. Người nghe nhớ một câu kết luận kèm bằng chứng tốt hơn một nhãn chủ đề kèm gạch đầu dòng. Tiêu đề **không được nói rộng hơn bằng chứng trên chính slide đó**: biểu đồ chỉ có một cấu hình thì tiêu đề không được viết "ở cả ba cấu hình".

| Loại slide | Chưa tốt | Tốt hơn | Vì sao |
|---|---|---|---|
| Kết quả | "Kết quả thực nghiệm" | "Mô hình A hơn B ở cả ba cấu hình (tập X)" | Nói được kết luận và phạm vi |
| Kết quả hòa | "Mô hình A vượt trội" | "Trên tập Y, A chỉ ngang B về F1" | Đúng với số liệu |
| Khái niệm | "LSTM" | "LSTM ghi nhớ lịch sử của chuỗi" | Nói vai trò trong bài |
| Công thức | "Công thức (5)" | "Trọng số lớp tỷ lệ nghịch với số ảnh" | Nói công thức làm gì |
| Phương pháp | "Kiến trúc" | "Ba khối của mô hình đề xuất" | Biết kiến trúc của cái gì |
| Ví dụ | "Ví dụ" | "Ví dụ: lớp 50 ảnh nặng gấp bốn lớp 200 ảnh" | Thấy ngay kết quả của ví dụ |

## 9. Thống nhất nhưng không đơn điệu

| Giữ cố định trên cả bộ | Được thay đổi theo nội dung |
|---|---|
| Vị trí tên phần, tiêu đề | `layout` và `composition` |
| Font, cỡ chữ theo vai trò, bảng màu, nghĩa của màu nhấn | Khối nào là khối đậm |
| Kiểu bảng, kiểu biểu đồ, kiểu khối trong sơ đồ | Loại bằng chứng: hình, bảng, công thức, số lớn, hình minh họa |
| Tên, ký hiệu, màu của từng đối tượng | Mức dày hay thoáng |

Nhịp của bố cục: mục 4.5. Thêm hai điều:

- Slide chỉ có chữ tối đa **1/3** số slide chính, và không đứng liền nhau.
- Slide mang kết quả quan trọng nhất phải có điểm nhấn mạnh nhất: `spotlight`, hoặc `bento` với con số ở ô đậm lớn.

**Lỗi cần tránh:** mỗi biểu đồ một kiểu; đổi màu của cùng một đối tượng; thêm biểu tượng, ảnh minh họa chung chung.

### Xem lại cả bộ trước khi giao

1. Ghép ảnh mọi slide thành một trang. Có slide nào lạc kiểu, hoặc một dãy slide trông giống hệt nhau không?
2. Thu ảnh còn khoảng 1/4. Còn đọc được tiêu đề và thấy **một** tiêu điểm trên mỗi slide không? Có slide nào gần như trống không?
3. Đọc riêng các tiêu đề. Có thành một lập luận không?
4. Chuyển ảnh sang đen trắng. Biểu đồ còn phân biệt được không?

## 10. Lời nói và hỏi đáp

**Nguyên tắc:** slide là bằng chứng, lời nói là lập luận. Chữ trên slide không lặp lại lời nói.

### 10.1. `speaker_notes` của mỗi slide chính

```text
[Nói] 2–4 câu nói thành lời: ý chính, chỉ vào đâu trên slide, câu nối sang slide sau.
[Thời gian] 1:00
[Nguồn số liệu]
(mỗi số một dòng, cách ghi ở spec, mục 4.4)
```

- Lời nói chỉ dùng nội dung có trong báo cáo, theo đúng quy tắc chống bịa như chữ trên slide.
- Mỗi slide từ 0:30 đến 2:00. Tổng thời gian không vượt thời lượng, và chừa lại khoảng 10%.
- Slide bìa, phụ lục và tài liệu tham khảo không cần `[Thời gian]`.

### 10.2. Hỏi đáp

- Mỗi hạn chế, mỗi lựa chọn thiết kế, mỗi kết quả sát nhau thường sinh ra một câu hỏi. Với `thesis_defense` thì nên có slide `qa` trong phụ lục (cách lập: `profiles/thesis_defense.md`, mục 5).
- Câu trả lời lấy từ báo cáo và chỉ tới slide có bằng chứng. Gọi bằng tên mục (`mục 2`, `Phụ lục B`), **không ghi số slide**, vì số đổi khi thêm bớt slide.
- Câu hỏi mà báo cáo không trả lời được thì ghi vào báo cáo bàn giao. **Không soạn câu trả lời thay người trình bày.**

## 11. Để ai cũng đọc được

- Mỗi slide có tiêu đề thật và không trùng nhau, vì trình đọc màn hình đi theo tiêu đề. Bộ dựng tự đặt.
- Mỗi hình cần `caption`: loại hình, hai trục, xu hướng chính. Bộ dựng dùng nó làm mô tả thay thế (alt text), không hiện trên slide.
- Khi nói, đọc thành lời nội dung chính của hình, vì có người không nhìn rõ.
- Màu không phải tín hiệu duy nhất (mục 3).
