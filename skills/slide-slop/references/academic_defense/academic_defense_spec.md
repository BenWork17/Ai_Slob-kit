# Phiếu I/O và quy trình AI Agent: `academic-defense`

> **Ticket:** S1-11 · **Phụ trách:** M2 · **Cập nhật:** 29/12/2026

| File | Trả lời câu hỏi |
|---|---|
| `references/academic_defense/academic_defense_spec.md` (file này) | Nhận gì, trả gì, làm theo thứ tự nào, kiểm chứng ra sao, khi nào là xong |
| `references/academic_defense/academic_defense_design.md` | Slide phải được thiết kế thế nào |
| `styles/academic-defense.yaml` | Các con số cho máy đọc: font, cỡ chữ, màu, lề |

Đường dẫn trong phiếu tính từ `skills/slide-slop/`, trừ `.anti-slop/`, `core/`, `schemas/`, `contracts/` tính từ gốc repo.

**Khi có khác biệt, ưu tiên theo thứ tự:** yêu cầu của người dùng hoặc quy định của trường → YAML → hai file `.md`. Riêng phần kiểm chứng (mục 4) và nội dung cấm (mục 5) không ai được bỏ qua.

## 1. Dùng khi nào

| Mục | Giá trị |
|---|---|
| Mục đích | Bảo vệ đồ án, khóa luận, luận văn; seminar; báo cáo hội nghị |
| Người xem | Hội đồng, giảng viên, người cùng ngành. Họ đọc kỹ và hỏi lại |
| Ngôn ngữ | `vi`, `en` |
| Nguyên tắc gốc | Mỗi nhận định có bằng chứng. Mỗi con số có nguồn và điều kiện đo. Mỗi slide giúp trả lời một câu hỏi nghiên cứu |

## 2. Input

### 2.1. Người dùng đưa gì

| Đầu vào | Bắt buộc | Dùng để làm gì |
|---|---|---|
| Câu lệnh (prompt) | Có | Mục đích, thời lượng, ngôn ngữ, yêu cầu riêng |
| Báo cáo hoặc bài báo của người dùng | Có | Nguồn nội dung và số liệu duy nhất |
| Dữ liệu gốc: file kết quả, log, bảng tính | Không | Kiểm tra số trong báo cáo có đúng không |
| Tên người trình bày, giảng viên, trường, ngày | Không | Bìa |
| Logo, template của trường | Không | Nhận diện |

Người dùng **không** phải chuẩn bị file theo mẫu, không phải viết lại số liệu thành CSV.

### 2.2. Đưa vào `request.schema.json`

| Người dùng đưa | Trường | Ghi chú |
|---|---|---|
| Prompt | `brief` | |
| File báo cáo | `target_path` | `mode: GUARD`. Với `FIX`, trường này là file `.pptx` cần sửa |
| Thư mục dữ liệu gốc | `evidence_dir` | Chỉ điền khi có dữ liệu gốc thật. Không trỏ vào chính báo cáo |
| Phong cách | `style_id: academic-defense` | Đã biết style thì ghi thẳng. Câu lệnh chỉ có "luận văn" hoặc "thesis" hiện chưa được router nhận ra |

```json
{
  "mode": "GUARD",
  "output_type": "slide",
  "output_format": "pptx",
  "language": "vi",
  "style_id": "academic-defense",
  "brief": "Làm slide bảo vệ đồ án, nói 15 phút",
  "target_path": "bao_cao.pdf"
}
```

### 2.3. Định dạng file

Repo **chưa có code đọc báo cáo**. Agent đọc bằng khả năng của công cụ đang chạy.

| Định dạng | Cách xử lý |
|---|---|
| `.md`, `.txt`, `.csv` | Đọc trực tiếp |
| `.pdf`, `.docx` | Đọc nếu công cụ hỗ trợ. Sau khi đọc, kiểm tra lại từng bảng và công thức sẽ đưa lên slide |
| Không đọc được, bảng bị vỡ cột, file scan mờ | Dừng. Xin bản khác hoặc xin người dùng dán bảng đó. **Không đoán số** |

### 2.4. Nội dung tối thiểu

| Báo cáo thiếu | Agent làm |
|---|---|
| Bài toán hoặc mục tiêu | **Dừng, hỏi** |
| Phương pháp | **Dừng, hỏi** |
| Kết quả | **Hỏi:** bảo vệ đề cương hay đã có kết quả? Nếu là đề cương thì thay phần Kết quả bằng kế hoạch đánh giá |
| Khoảng trống nghiên cứu, hạn chế, hướng tiếp theo | Làm tiếp, bỏ phần đó, ghi vào báo cáo bàn giao. Không tự viết |
| Phụ lục | Tự lập từ bảng đầy đủ và cấu hình chi tiết **đã có trong báo cáo**. YAML yêu cầu bộ slide có phụ lục |
| Tài liệu tham khảo | Làm tiếp, ghi nguồn là tên báo cáo. Không tự tìm trích dẫn thay |
| Thời lượng | Mặc định 15 phút |
| Tên, trường, giảng viên, logo | Để trống, ghi vào báo cáo bàn giao |

Khi phải hỏi, gom tất cả vào **một lần hỏi**.

## 3. Quy trình `GUARD` (tạo mới)

Các cổng chung trong `SKILL.md` (xét sơ đồ, hỏi lại, chống bịa số) vẫn phải chạy. Bảng dưới là phần thêm cho style này.

| # | Giai đoạn | Agent phải làm | Kết quả | Chưa được đi tiếp nếu |
|---|---|---|---|---|
| 1 | Nhận yêu cầu | Lập request (2.2), gọi `style-router`, đọc YAML và hai file `.md` | `.anti-slop/routing_plan.json` | Chưa rõ style, hoặc không mở được file |
| 2 | Đọc nguồn | Đọc **toàn bộ** báo cáo, gồm phụ lục và chú thích bảng. Ghi lại câu hỏi nghiên cứu, đóng góp, điều kiện thực nghiệm, hạn chế | Hiểu nội dung | Thiếu phần phải dừng hỏi ở 2.4 |
| 3 | Lập bảng bằng chứng | Với mỗi nhận định và con số dự định dùng: ghi vị trí trong nguồn, điều kiện đo, trạng thái kiểm chứng (mục 4). Tìm chỗ mâu thuẫn trong báo cáo | Danh sách bằng chứng | Còn số chưa rõ vị trí |
| 4 | Dựng mạch lập luận | Viết **một câu chính cho mỗi slide**. Nối từng câu hỏi nghiên cứu với slide kết quả và câu kết luận tương ứng (design, mục 1) | Dàn ý | Có slide không viết được câu chính, hoặc câu hỏi chưa có câu trả lời |
| 5 | Chọn bố cục | Chọn theo loại nội dung của từng slide (design, mục 4 và 8), rồi viết spec. Chạy `scripts/check_anti_fabrication.py` để so số với nguồn | `.anti-slop/slide_spec.json`, `.anti-slop/anti_fab_report.json` | JSON sai schema, hoặc kết quả là `BLOCKED` |
| 6 | Dựng | Với mỗi công thức: ghi LaTeX vào `math_latex`, chạy `scripts/render_math_png.py`, có PNG thì điền `math_png_path`. Sau đó chạy `scripts/pptx_adapter.py`, đọc `warnings` trả về | `.anti-slop/output.pptx` | Có cảnh báo chưa xử lý |
| 7 | Tự kiểm tra | Xuất ảnh, xem **từng** slide. Đối chiếu lại từng số với nguồn, không dùng trí nhớ. Chấm theo mục 8 | `.anti-slop/slop_findings.json` | Còn lỗi `CRITICAL` |
| 8 | Bàn giao | Báo trạng thái và những điểm cần người dùng xem (7.3) | Báo cáo ngắn trong câu trả lời | |

Nếu một slide không đạt ở bước 7, quay lại bước 4 hoặc 5. **Không thu nhỏ chữ để nhét vừa.**

**`FIX` (sửa slide có sẵn):** sao lưu vào `.anti-slop/backup/` → đọc slide → liệt kê lỗi → chờ người dùng duyệt → chỉ sửa mục đã duyệt → kiểm tra lại. Số liệu trong slide cũ cũng phải đối chiếu với báo cáo, không mặc định là đúng.

## 4. Kiểm chứng số liệu và nhận định

### 4.1. Ba trạng thái

| Trạng thái | Điều kiện | Được đưa lên slide? |
|---|---|---|
| **Đã xác minh** | Số trong báo cáo **khớp với dữ liệu gốc** người dùng đưa (`evidence_dir`), cùng điều kiện đo | Có, kèm nguồn |
| **Chỉ trích dẫn** | Tìm thấy trong báo cáo hoặc bài báo ở vị trí cụ thể, nhưng không có dữ liệu gốc để kiểm tra | Có, kèm nguồn chỉ rõ bảng, hình hoặc mục |
| **Chưa đủ bằng chứng** | Không tìm thấy trong nguồn; nguồn tự mâu thuẫn; đọc không rõ; chỉ có trong prompt | **Không**, trừ các trường hợp ở 4.3 |

- Không có `evidence_dir` thì **không số nào** được ghi là "đã xác minh". `SKILL.md` gọi chung các số này là `UNVERIFIED`. Phiếu này tách chúng thành "chỉ trích dẫn" và "chưa đủ bằng chứng".
- "Chỉ trích dẫn" nghĩa là slide **đúng với báo cáo**. Nó không chứng minh báo cáo đúng.
- Nhận định bằng lời cũng có ba trạng thái như trên.

### 4.2. Số tự tính

- Chỉ tính từ số đã có trong nguồn, cùng điều kiện đo và cùng đơn vị.
- Trạng thái của kết quả bằng trạng thái **thấp nhất** trong các số đầu vào.
- Chân trang ghi "tính từ Bảng …". Phép tính ghi trong `speaker_notes`.
- Không tính trung bình qua các bộ dữ liệu nếu báo cáo không làm vậy.

### 4.3. Trường hợp đặc biệt

| Trường hợp | Agent làm |
|---|---|
| Nguồn ghi hai giá trị khác nhau cho cùng một số | Không chọn thay. Hỏi người dùng. Nếu phải giao ngay: dùng giá trị trong bảng chi tiết, ghi rõ vị trí, nêu mâu thuẫn trong notes và báo cáo |
| Số chỉ có trong prompt | Hỏi nguồn. Người dùng xác nhận là số của họ thì ghi "Số liệu do người trình bày cung cấp" |
| Báo cáo trích số của công trình khác | Ghi cả hai: "[7], dẫn lại trong báo cáo, Bảng 2". Không ghi như thể đã đọc [7] |
| Số chỉ đọc được bằng mắt từ biểu đồ | Ghi "khoảng" và "đọc từ Hình …". Không dùng để tính tiếp |
| Dữ liệu gốc khác với báo cáo | Lỗi `SLIDE-FACT-01`. Dừng slide đó, báo cả hai giá trị |

### 4.4. Ghi trạng thái ở đâu

Hệ thống chưa có file riêng cho bằng chứng, nên dùng hai trường có sẵn:

- `source_citation`: hiện ở chân trang cho người xem.
- `speaker_notes`: mỗi slide có số liệu kết thúc bằng khối dưới đây. Người trình bày cũng dùng nó để trả lời hội đồng.

```text
[Nguồn số liệu]
0.912 | accuracy, tập kiểm thử, 5 lần chạy | chỉ trích dẫn | Báo cáo, Bảng 4.2
3.1 điểm phần trăm | hiệu tuyệt đối | tự tính: (0.912 - 0.881) x 100 | từ Bảng 4.2
```

Số trong khối trên là ví dụ minh họa.

## 5. Giữ nguyên nội dung và những điều cấm

### 5.1. Phải giữ nguyên

| Loại | Quy tắc | Không được |
|---|---|---|
| Số liệu | Giữ đúng cách viết trong nguồn, kể cả số 0 cuối | `0.830` thành `0.83` |
| Đơn vị | Luôn đi cùng số. Phần trăm ghi rõ "tương đối" hoặc "điểm phần trăm" | "tăng 5%" mà không rõ loại |
| Điều kiện đo | Bộ dữ liệu, độ đo, cấu hình, số lần chạy đi cùng con số | "Đạt 0.912" |
| Độ bất định | Nguồn có `±`, khoảng tin cậy, p-value thì giữ | Chỉ ghi giá trị trung bình |
| Mức chắc chắn | Giữ "có thể", "chưa", "gần như", "trong phạm vi" | "gợi ý rằng" thành "chứng minh" |
| Công thức | Giữ ký hiệu, chỉ số, điều kiện | Đổi tên biến cho gọn |
| Tên, trích dẫn | Giữ tên mô hình, tác giả, năm, DOI, số `[n]` như trong báo cáo | Đánh số lại, tự sửa DOI |

### 5.2. Tuyệt đối không tự tạo

1. Số liệu, kết quả, ý nghĩa thống kê, số lần chạy, độ lệch chuẩn.
2. Trích dẫn, DOI, tên tác giả, tên hội nghị.
3. Khoảng trống nghiên cứu, đóng góp, hạn chế, hướng phát triển không có trong báo cáo.
4. Lý do giải thích kết quả mà báo cáo không nêu. Có thể **gợi ý trong báo cáo bàn giao**, không đưa lên slide.
5. Biểu đồ, hình, ảnh chụp giao diện trông như dữ liệu thật. Sơ đồ minh họa phải ghi "Minh họa".
6. Tên người trình bày, giảng viên, trường, logo.
7. Chi tiết phương pháp để "cho đủ bước".

Kiến thức chung chỉ được dùng để giải thích một khái niệm báo cáo đã nhắc tới, và không kèm số liệu.

## 6. Slop: lỗi phải bắt

Mức `CRITICAL` làm điểm tối đa còn 59, kết quả là `BLOCKED`. Mức `WARNING` trừ 8 điểm, có trần theo nhóm (`core/score_engine.py`).

### 6.1. Tám lỗi chung (`references/base_rules.yaml`)

| Mã | Mức | Với style này nghĩa là |
|---|---|---|
| `SLIDE-FACT-01` | `CRITICAL` | Số trên slide khác nguồn, hoặc thuộc loại "chưa đủ bằng chứng" |
| `SLIDE-MATH-02` | `CRITICAL` | Còn `\frac`, `\sum`, `$…$` trong ô chữ |
| `SLIDE-VIS-03` | `WARNING` | Có gradient |
| `SLIDE-FONT-04` | `WARNING` | Chữ nhỏ hơn mức của vai trò đó (design, mục 2) |
| `SLIDE-WORD-05` | `WARNING` | Quá 65 từ (cách đếm: design, mục 2) |
| `SLIDE-COPY-06` | `WARNING` | Có cụm từ trong `contracts/global_anti_slop.yaml`, hoặc emoji |
| `SLIDE-CITE-07` | `WARNING` | Có số liệu, bảng, biểu đồ, công thức nhưng thiếu nguồn |
| `SLIDE-OVER-08` | `WARNING` | Chữ hoặc hình tràn khỏi khung, khỏi slide |

### 6.2. Lỗi riêng của slide học thuật

Mã `ACAD-xx` là đề xuất, chưa có trong `base_rules.yaml`. Tất cả ở mức `WARNING`. Cột "Nhóm" là `category` khi ghi vào `slop_findings.json`.

| Mã | Lỗi | Nhóm | Cách sửa |
|---|---|---|---|
| `ACAD-01` | Khẳng định quá bằng chứng: "vượt trội", "chứng minh", "luôn", "có ý nghĩa thống kê" mà nguồn không có căn cứ | `copy` | Thêm phạm vi và số liệu, hoặc nói nhẹ hơn |
| `ACAD-02` | Lẫn phần trăm tương đối với điểm phần trăm | `copy` | Tính lại từ hai số gốc, ghi rõ loại |
| `ACAD-03` | So sánh thiếu điều kiện đo hoặc khác điều kiện | `copy` | Bổ sung, hoặc bỏ so sánh |
| `ACAD-04` | Chỉ đưa kết quả có lợi | `copy` | Đưa trường hợp hòa, thua vào phần chính |
| `ACAD-05` | Biểu đồ gây hiểu sai: trục cột không từ 0, thiếu tên độ đo | `visual` | Theo design, mục 5 |
| `ACAD-06` | Công thức không được giải thích | `density` | Theo design, mục 6 |
| `ACAD-07` | Nguồn mơ hồ, `[n]` không có trong danh sách, nhận kết quả của người khác | `citation` | Ghi đúng tác giả và vị trí |
| `ACAD-08` | Đứt mạch: câu hỏi nghiên cứu không có câu trả lời, hoặc nguồn có hạn chế mà slide không nêu | `layout` | Bổ sung slide từ nguồn |
| `ACAD-09` | Đơn điệu: 3 slide liên tiếp cùng bố cục, hoặc hơn 1/4 slide chính chỉ có chữ | `layout` | Theo design, mục 9 |

## 7. Output

### 7.1. File

| File | Nội dung |
|---|---|
| `.anti-slop/slide_spec.json` | Bản thiết kế, đúng `schemas/slide_spec.schema.json` |
| `.anti-slop/output.pptx` | Slide 16:9. Chữ, bảng, biểu đồ, công thức đều sửa được. Công thức không chuyển được thì là ảnh, kèm cảnh báo |
| `.anti-slop/anti_fab_report.json` | Kết quả so số trên slide với nguồn |
| `.anti-slop/slop_findings.json` | Danh sách lỗi, đúng `schemas/slop_findings.schema.json` |
| `.anti-slop/backup/*.bak` | Chỉ với `FIX` |

### 7.2. Trường của một slide

| Trường | Khi nào | Quy tắc |
|---|---|---|
| `title` | Luôn có | Tối đa 50 ký tự |
| `title_kind` | Slide kết quả, thảo luận | `action_title`: tiêu đề là một kết luận. Các slide khác để mặc định `topic_title` |
| `section` | Mọi slide trừ bìa | Ví dụ `2. Phương pháp` |
| `layout` | Luôn có | Một trong: `cover`, `bullets`, `two_col`, `table`, `chart`, `metric_chart`, `appendix`, `closing`, hoặc `diagram_*` cho sơ đồ dựng sẵn |
| `bullets` | Khi cần chữ | 3–5 ý, mỗi ý dưới 18 từ |
| `math_latex` | Slide công thức | Nguồn của công thức sửa được trên slide. Kèm `bullets` giải thích |
| `math_png_path` | Khi `render_math_png.py` tạo được PNG | Ảnh dự phòng. Ma trận và công thức nhiều dòng không có PNG là bình thường |
| `table` | Slide bảng | `headers`, `rows`; mọi hàng đủ số cột |
| `chart` | Slide biểu đồ | `unit` (tên độ đo), `labels`, `values`. Hiện phải kèm `bullets` (mục 9) |
| `hero_metric` | Làm nổi một số | `value`, `label`; `label` nêu điều kiện đo. Hiện chưa vẽ được (mục 9) |
| `source_citation` | Slide có số liệu, bảng, biểu đồ, công thức, hình lấy lại | Chỉ rõ tới bảng, hình, công thức hoặc mục |
| `is_appendix` | Slide phụ lục | `true` |
| `speaker_notes` | Bắt buộc với slide có số liệu | Có khối `[Nguồn số liệu]` ở 4.4 |

### 7.3. Trạng thái bàn giao

| Trạng thái | Điều kiện |
|---|---|
| **Hoàn chỉnh** | Mọi slide đạt 8.1, cả bộ đạt 8.2 |
| **Bản nháp** | Không có lỗi `CRITICAL`, nhưng còn điểm chưa đạt. Phải liệt kê từng điểm |
| **Chưa giao được** | Còn lỗi `CRITICAL`, hoặc thiếu nội dung phải hỏi |

Báo cáo bàn giao gồm đúng năm mục, bỏ mục nào trống: (1) trạng thái và lý do; (2) số "chưa đủ bằng chứng" đã bị loại; (3) mâu thuẫn trong báo cáo gốc; (4) phần thiếu cần người dùng bổ sung; (5) điều chưa kiểm tra được.

## 8. Khi nào là xong

### 8.1. Một slide hoàn chỉnh

1. Viết được câu chính của slide trong một câu, và người xem nhận ra câu đó trong khoảng 5 giây.
2. Mọi số trên slide có trạng thái "đã xác minh" hoặc "chỉ trích dẫn", kèm điều kiện đo.
3. Có nguồn khi có số liệu, bảng, biểu đồ, công thức hoặc hình lấy lại.
4. Tiêu đề không nói rộng hơn bằng chứng trên slide. Bố cục khớp với loại nội dung (design, mục 4).
5. Đạt cỡ chữ, số từ, tương phản trong design và YAML.
6. Không tràn, không đè, không cụt chữ. Kiểm tra bằng ảnh xuất ra, không chỉ bằng code.
7. Bỏ slide này đi thì mạch lập luận bị hổng. Nếu không hổng, chuyển nó vào phụ lục hoặc xóa.

### 8.2. Cả bộ hoàn chỉnh

1. Chỉ đọc lần lượt các tiêu đề vẫn hiểu được lập luận.
2. Mỗi câu hỏi nghiên cứu có ít nhất một slide kết quả và một câu trả lời ở Kết luận.
3. Kết quả bất lợi và hạn chế trong nguồn có mặt ở phần chính.
4. Mọi `[n]` trên slide có trong Tài liệu tham khảo, và ngược lại.
5. Cùng một đại lượng có cùng tên, ký hiệu, màu và số chữ số thập phân trên mọi slide.
6. Số slide hợp với thời lượng nói (design, mục 1).
7. Mọi tiêu chí ở 8.3 từ 1 điểm trở lên; `evidence` và `data_honesty` phải đạt 2.

### 8.3. Chấm chất lượng

Truyền sáu tiêu chí này vào `judge_scores` của `compute_score()`. **Không được bỏ trống:** khi thiếu `judge_scores`, hàm tự cho đủ 35 điểm.

| Tiêu chí | 0 | 1 | 2 |
|---|---|---|---|
| `argument` | Các slide rời rạc | Có mạch, còn bước nhảy | Câu hỏi → phương pháp → bằng chứng → trả lời liền mạch |
| `evidence` | Có nhận định không nguồn | Có nguồn nhưng chưa chỉ tới bảng hoặc mục | Mọi nhận định truy được tới vị trí cụ thể |
| `clarity` | Phải đọc notes mới hiểu | Hiểu được nhưng phải đọc hết chữ | Nhìn vào là thấy ý chính |
| `visual` | Lệch hàng, chật, hoặc toàn chữ | Gọn nhưng đều đều | Hình thức phục vụ nội dung, có điểm nhấn rõ |
| `data_honesty` | Biểu đồ hoặc câu chữ gây hiểu sai | Đúng nhưng thiếu điều kiện hoặc trường hợp bất lợi | Đủ điều kiện, đủ trường hợp hòa và thua |
| `defense_ready` | Không trả lời được câu hỏi thường gặp | Có phụ lục nhưng thiếu bảng đầy đủ | Có số liệu dự phòng cho các câu hỏi khó |

Agent chấm sản phẩm của chính mình nên điểm này chỉ để tham khảo. Báo rõ là "tự chấm".

## 9. Hệ thống hiện làm được gì

Đã chạy thử ngày 29/12/2026. `layouts/academic_defense.py` đã chia vùng nội dung và đặt được công thức sửa được. Bảng, biểu đồ, hình và chữ vẫn dùng **bộ vẽ chung** của `pptx_adapter.py`.

| Việc | Hiện trạng | Agent phải làm |
|---|---|---|
| Slide chữ | Dựng được, chữ 20pt. Nội dung dồn lên nửa trên; thẻ và hỏi đáp (B8, B9) vẽ như bullets thường | Dùng được cho bản nháp |
| Bảng | Chữ 10.5pt; `bullets` cùng slide bị bỏ, có cảnh báo; `callout` vẽ được bên dưới bảng | Giao dạng bản nháp. Đưa ý chính vào `title` hoặc `callout` |
| Biểu đồ | Chỉ một dãy cột, không có nhãn số. **Trục không bắt đầu từ 0** khi các giá trị gần nhau. **Không có `bullets` thì biểu đồ không được vẽ**; `hero_metric` cũng không được vẽ. Cả hai đều có cảnh báo | Không dùng `chart` cho bản hoàn chỉnh. Dùng bảng. Ở bản nháp thì luôn kèm `bullets` và ghi số nổi bật vào đó |
| Hình | Chỉ vẽ ảnh đầu tiên. Đứng một mình thì chiếm vùng nội dung; đi cùng `bullets` thì chỉ khoảng 4 × 2.5 in. Ảnh thứ hai và chú thích bị bỏ, **không cảnh báo** | Mỗi slide một ảnh. Ghi chú thích vào `source_citation` |
| Sơ đồ `diagram_*` | Đã thử `diagram_pipeline`: vẽ bằng khối sửa được, chữ 13.5pt. `bullets` cùng slide bị bỏ, có cảnh báo | Dùng được cho bản nháp |
| `quote`, `code_block`, `hero_metric` | Không vẽ, có cảnh báo | Không dùng các trường này |
| `subtitle` ngoài bìa và slide kết | **Không vẽ, không cảnh báo** | Không đặt nội dung vào đây |
| Breadcrumb, chân trang | 10pt viết hoa, 9pt | Ghi là chưa đạt |
| Công thức | `render_math_png.py` đổi LaTeX thành công thức sửa được, gồm cả ma trận, hệ và nhiều dòng. Lệnh không hỗ trợ thì giữ ảnh nếu có, kèm cảnh báo. Công thức dài tự thu nhỏ, tới 14pt mới cảnh báo. Bản HTML chưa hiện công thức | **Không tự vẽ công thức.** Viết LaTeX theo design, mục 6. Thấy công thức nhỏ hơn 20pt thì tách slide |
| Kiểm tra lỗi | `check_anti_fabrication.py` so được số với nguồn, nhưng nguồn phải là file chữ (`.md`, `.txt`) và **không kiểm tra công thức**. `check_slide_slop.py` chưa có code | Báo cáo `.pdf`, `.docx` thì lưu phần chữ thành `.md` trước. Tự đối chiếu công thức và điều kiện đo, báo rõ là kiểm tra bằng tay |
| Sửa `FIX` | `fix_slide_inplace.py` chưa có code. Chỉ có hàm đọc chữ và hàm thay chữ trong `pptx_adapter.py` | Liệt kê lỗi, sửa chữ sau khi được duyệt |

**Hệ quả:** nội dung và kiểm chứng làm đủ được ngay, nhưng phần nhìn chưa đạt tiêu chuẩn. Hiện nay mọi bộ slide chỉ được giao ở trạng thái **Bản nháp**.

## 10. Đề xuất cần duyệt

| # | Đề xuất | Lý do | Ai quyết định |
|---|---|---|---|
| 1 | Làm tiếp `layouts/academic_defense.py` theo design, mục 10. Công thức đã xong; việc gấp nhất là slide chỉ có biểu đồ đang ra trang trống | Không có nó thì tiêu chuẩn thiết kế không thành slide thật | M2 |
| 2 | Đặt trục biểu đồ cột từ 0 trong `pptx_adapter.py` | Lỗi này ảnh hưởng cả 5 style | Người giữ `pptx_adapter.py` |
| 3 | Ngưỡng cỡ chữ theo vai trò, thay cho một `min_font_pt` chung | Chân trang 12pt không phải lỗi | Lead, M1 |
| 4 | Code đọc `.docx`, `.pdf` | Kết quả đang phụ thuộc vào công cụ AI. Cần thêm thư viện | Lead |
| 5 | Thêm "luận văn", "luận án", "thesis" vào `style_registry.yaml` | Router đang không nhận ra | Lead |
| 6 | Thêm `ACAD-01` đến `ACAD-09` vào `base_rules.yaml` | Để máy và người dùng chung một bộ mã | Lead |
| 7 | Không tự cho 35 điểm khi thiếu `judge_scores` | Slide chưa ai chấm vẫn có thể ra `READY` | Lead |
| 8 | Trong `SKILL.md`: đổi `source_content` thành `target_path`, thêm dòng dẫn tới phiếu của từng style | `request.schema.json` không có `source_content`. Hiện Agent chỉ biết tới phiếu này qua ghi chú đầu YAML | Lead |
