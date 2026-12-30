# Tiêu chuẩn thiết kế: `academic-defense`

> **Phụ trách:** M2 · **Cập nhật:** 29/12/2026 · Đọc cùng `academic_defense_spec.md` và `styles/academic-defense.yaml`

File này nói slide **phải trông và lập luận thế nào**. Phần nào bộ dựng hiện tại chưa vẽ được thì xem spec, mục 9.

Ba câu hỏi để quyết định mọi lựa chọn thiết kế:

1. Người xem cần tin điều gì sau slide này?
2. Bằng chứng nào làm họ tin?
3. Cách trình bày nào giúp họ thấy bằng chứng đó nhanh nhất?

## 1. Mạch lập luận và cấu trúc nội dung

**Nguyên tắc:** bộ slide là một lập luận, không phải bản tóm tắt báo cáo theo thứ tự chương.

### 1.1. Khung lập luận

| Phần (`section`) | Vai trò | Tỷ lệ thời gian |
|---|---|---|
| 1. Bài toán | Vấn đề → khoảng trống → câu hỏi nghiên cứu | 15–20% |
| 2. Phương pháp | Ý tưởng chính → cách hoạt động → vì sao trả lời được câu hỏi | 25–30% |
| 3. Thực nghiệm | Điều kiện để kết quả đáng tin | 10% |
| 4. Kết quả | Bằng chứng cho từng câu hỏi | 30–35% |
| 5. Thảo luận và hạn chế | Kết quả có nghĩa gì, đúng trong phạm vi nào | 5–10% |
| 6. Kết luận | Trả lời câu hỏi nghiên cứu | 5% |
| Tài liệu tham khảo, Phụ lục | Tra cứu, trả lời hội đồng | Không tính giờ |

### 1.2. Bắt buộc

- **Một slide, một câu chính.** Viết câu đó ra trước khi chọn bố cục. Cần hai câu thì tách hai slide.
- **Nối câu hỏi với câu trả lời.** Mỗi câu hỏi nghiên cứu có slide kết quả riêng, và được nhắc lại bằng đúng từ ngữ đó ở Kết luận.
- **Đóng góp của người trình bày phải tách rõ** khỏi phần kế thừa từ người khác.
- **Thứ tự trong một slide:** kết luận (tiêu đề) → bằng chứng (hình, bảng, công thức) → diễn giải (chữ).
- **Tổng quan trước, chi tiết sau.** Vẽ toàn cảnh phương pháp trước khi vào công thức.
- **Khái niệm mới phải được giải thích trước khi dùng.** Từ viết tắt ghi đầy đủ ở lần đầu.

### 1.3. Số slide chính theo thời lượng

| Thời gian nói | Slide chính (không tính tài liệu tham khảo, phụ lục) |
|---|---|
| 10 phút | 8–10 |
| 15 phút | 11–14 |
| 20 phút | 14–18 |
| 30 phút trở lên | 18–25 |

### 1.4. Ngoại lệ

- Slide mục lục: chỉ dùng khi nói từ 20 phút, hoặc trường yêu cầu.
- Slide "Cảm ơn": chỉ dùng khi người dùng yêu cầu. Nên dừng ở Kết luận trong lúc hỏi đáp để hội đồng còn nhìn thấy nội dung.
- Báo cáo có cấu trúc riêng do trường quy định: theo trường.

### 1.5. Lỗi cần tránh

Chép nguyên đoạn văn từ báo cáo. Dành nhiều slide cho kiến thức nền hơn cho kết quả. Kể theo trình tự thời gian làm việc. Kết quả xuất hiện trước khi người xem biết độ đo là gì.

## 2. Kiểu chữ

**Nguyên tắc:** cỡ chữ cho biết mức quan trọng. Người ngồi cuối phòng vẫn đọc được nội dung chính.

| Vai trò | Cỡ (pt) | Độ đậm | Màu (`palette`) |
|---|---|---|---|
| Tiêu đề bìa | 36 | Đậm | `text` |
| Tiêu đề slide | 28 | Đậm | `text` |
| Số nổi bật | 44–54 | Đậm | `accent` |
| Câu kết luận trong slide | 22–24 | Đậm | `accent` |
| Nội dung, bullets | 20 | Thường | `text` |
| Bảng trong phần chính | 18, tối thiểu 16 | Thường; đầu bảng đậm | `text` |
| Bảng trong phụ lục | Tối thiểu 14 | Thường | `text` |
| Nhãn, trục biểu đồ; chữ trong sơ đồ | 16, tối thiểu 14 | Thường | `text` |
| Danh sách tài liệu tham khảo | 16, tối thiểu 14 | Thường | `text` |
| Chú thích hình, breadcrumb | 14 | Thường; breadcrumb đậm | `muted`; breadcrumb `accent` |
| Nguồn, số trang | 12 | Thường | `muted` |

`min_font_pt: 20` trong YAML là ngưỡng của **chữ nội dung**. Các vai trò khác theo bảng trên.

**Bắt buộc**

- Một font duy nhất: Arial. Chỉ dùng hai độ đậm: thường và đậm.
- Tiêu đề nằm trên một dòng, tối đa 50 ký tự. Không có dấu chấm cuối.
- Mỗi ý tối đa 2 dòng, dưới 18 từ. Tối đa 5 ý. Không có ý con cấp hai.
- **Tối đa 65 từ mỗi slide, nên dưới 45.** Đếm mọi chữ, trừ ô bảng, nhãn biểu đồ, breadcrumb, chân trang, slide phụ lục, slide tài liệu tham khảo.
- Căn trái mọi đoạn chữ. Khoảng cách dòng 1.0–1.15; khoảng cách giữa các ý 8–12pt.
- In đậm tối đa 1 cụm từ trong mỗi ý, chỉ cho từ mang nghĩa chính.

**Ngoại lệ:** công thức dùng font toán học (Cambria Math). Chữ nghiêng chỉ dùng cho tên bài báo và tên biến. Bìa được xuống hai dòng.

**Lỗi cần tránh:** thu nhỏ chữ để nhét vừa; viết hoa toàn bộ cả câu; gạch chân; câu văn đầy đủ trong bullets; một chữ rơi xuống dòng cuối.

## 3. Màu sắc

**Nguyên tắc:** màu mang thông tin, không để trang trí. Trên mỗi slide, mắt phải tới đúng một chỗ trước tiên.

| Tên trong `palette` | Mã | Dùng cho |
|---|---|---|
| `background` | `#FFFFFF` | Nền mọi slide |
| `text` | `#14181F` | Chữ chính |
| `accent` | `#1B4965` | Kết quả chính, phương pháp đề xuất, đầu bảng |
| `muted` | `#5A6577` | Chú thích, nguồn, trục |
| `surface` | `#F1F5F9` | Nền khối, hàng cần chú ý trong bảng |
| `border` | `#CBD5E1` | Đường kẻ bảng, viền mảnh |
| `chart_context` | `#8593A8` | Các mô hình dùng để so sánh |
| `chart_2` | `#C8553D` | Nhóm thứ hai khi các nhóm ngang hàng |
| `chart_3` | `#2A9D8F` | Nhóm thứ ba khi các nhóm ngang hàng |

**Bắt buộc**

- **Chế độ nhấn mạnh (mặc định):** phương pháp đề xuất dùng `accent`, mọi thứ còn lại dùng `chart_context`.
- **Chế độ phân loại:** chỉ khi các nhóm ngang hàng nhau. Dùng theo thứ tự `accent`, `chart_2`, `chart_3`. Từ 4 nhóm trở lên thì tách thành nhiều biểu đồ nhỏ.
- **Một đối tượng giữ một màu** trên cả bộ slide.
- Không dùng màu làm tín hiệu duy nhất. Luôn kèm nhãn chữ, vì có người khó phân biệt màu.
- Tương phản chữ và nền từ 4.5; hình và nền từ 3.
- `chart_context`, `chart_2` và `chart_3` không dùng cho chữ.

**Ngoại lệ:** trường có bộ màu riêng thì thay `accent` qua `brand.palette_override`, rồi kiểm tra lại tương phản. Ảnh chụp hoặc hình trong báo cáo giữ màu gốc.

**Lỗi cần tránh:** gradient, glow, đổ bóng; nền tối hoặc nền ảnh; mỗi bullet một màu; đỏ và xanh lá để chỉ tốt và xấu; thanh màu hoặc gạch trang trí không mang nghĩa.

## 4. Bố cục

**Nguyên tắc:** bố cục đi theo quan hệ giữa các ý. Khoảng trống dùng để nhóm và tách ý.

### 4.1. Lưới (16:9, 13.333 × 7.5 in)

| Vùng | Vị trí |
|---|---|
| Lề trái, phải | 0.65 in. Vùng dùng được rộng 12.03 in |
| Breadcrumb | Trên 0.35, cao 0.28 |
| Tiêu đề | Trên 0.65, cao 0.55. Có logo góc phải thì hẹp lại 1.2 in |
| Nội dung | Từ 1.65 đến 6.65 |
| Nguồn, số trang | Trên 6.96, cao 0.3 |

Chia 12 cột, khoảng cách giữa hai cột là 0.3 in.

| Tỷ lệ | Khối trái (x, rộng) | Khối phải (x, rộng) |
|---|---|---|
| 6/6 | 0.65, 5.87 | 6.82, 5.87 |
| 7/5 | 0.65, 6.89 | 7.84, 4.84 |
| 5/7 | 0.65, 4.84 | 5.79, 6.89 |
| 8/4 | 0.65, 7.92 | 8.87, 3.81 |
| 3 thẻ | 0.65, 3.81 | 4.76 và 8.87, mỗi thẻ rộng 3.81 |

### 4.2. Chọn bố cục theo nội dung

Tìm dòng **đầu tiên** khớp với câu chính của slide.

| Mã | Câu chính là… | Bố cục | `layout` hiện dùng |
|---|---|---|---|
| B1 | Một con số quan trọng, có bối cảnh so sánh | 8/4: biểu đồ trái, số lớn và diễn giải phải | `metric_chart` |
| B2 | So sánh độ lớn, xu hướng | Biểu đồ toàn chiều rộng, một câu kết luận bên dưới | `chart` |
| B3 | Cần giá trị chính xác, hoặc nhiều độ đo | Bảng toàn chiều rộng, tối đa 3 ý bên dưới | `table` |
| B4 | Ý nghĩa của công thức | 7/5 hoặc 6/6: công thức trái, trực giác và ví dụ phải | `two_col` |
| B5 | Cách một hệ thống hoạt động | Sơ đồ toàn chiều rộng, 2–3 ý bên dưới | `bullets` kèm `images`, hoặc `diagram_pipeline` nếu là chuỗi bước |
| B6 | Hai phương án khác nhau ở đâu | 6/6: hai khối song song, cùng thứ tự tiêu chí | `two_col` |
| B7 | Một khái niệm hoặc bối cảnh | 5/7: chữ trái, hình minh họa phải | `bullets` kèm `images` |
| B8 | 2–4 ý ngang hàng (đóng góp, hạn chế) | Lưới thẻ 2×2 hoặc 3 cột, thẻ cao bằng nhau | `bullets` |
| B9 | Câu hỏi và câu trả lời | Mỗi hàng một cặp: câu hỏi trái, trả lời phải | `bullets` |
| B10 | Chỉ có chữ, không thể vẽ | 3–4 ý, rộng tối đa 10 in | `bullets` |

B1 và B2 hiện phải kèm `bullets`, nếu không biểu đồ không được vẽ (spec, mục 9).

Với B8 và B9, viết bullets dạng `**Nhãn:** nội dung` để sau này bộ dựng tách được nhãn.

### 4.3. Bắt buộc

- Mọi khối bám vào lưới. Các khối cùng loại bằng nhau về chiều rộng, chiều cao, lề trong.
- Khoảng cách: 0.1–0.15 in trong một nhóm; 0.3 in giữa các khối; từ 0.4 in giữa hai nhóm ý.
- Bằng chứng chính chiếm **ít nhất một nửa** vùng nội dung.
- Khoảng trống ít nhất 25% vùng nội dung.
- Tiêu đề, breadcrumb, chân trang ở **cùng một vị trí** trên mọi slide, trừ bìa.

**Ngoại lệ:** bìa, và slide phụ lục có bảng lớn (được dùng hết vùng nội dung).

**Lỗi cần tránh:** nội dung dồn lên góc trái trên, nửa dưới bỏ trống; bảng 2 hàng kéo giãn cho đầy slide; thêm hình trang trí để lấp chỗ trống; các thẻ cao thấp khác nhau. Slide ít nội dung thì phóng to bằng chứng chính, hoặc gộp với slide khác.

## 5. Biểu đồ và bảng

**Nguyên tắc:** người xem phải rút ra được đúng kết luận mà số liệu cho phép, không hơn.

### 5.1. Chọn dạng

| Cần cho thấy | Dạng |
|---|---|
| So sánh các mô hình trên một độ đo | Cột ngang, xếp giảm dần |
| Thay đổi theo tham số có thứ tự, từ 4 điểm trở lên | Đường |
| Thay đổi theo tham số, 2–3 điểm | Cột đứng, giữ thứ tự tham số |
| Đánh đổi giữa hai đại lượng | Điểm phân tán |
| Phân bố qua nhiều lần chạy | Hộp, hoặc điểm kèm khoảng sai số. Chỉ khi nguồn có dữ liệu |
| Ma trận nhầm lẫn | Bảng màu một tông, có số trong ô |
| Nhiều độ đo, hoặc khác biệt dưới 2% chiều dài trục | **Bảng** |
| Một con số | Số nổi bật kèm bối cảnh so sánh |

Không dùng: biểu đồ 3D, biểu đồ tròn, hai trục tung, radar.

### 5.2. Biểu đồ: bắt buộc

- **Cột luôn bắt đầu từ 0.** Đường được bắt đầu khác 0, nhưng phải ghi "Trục không bắt đầu từ 0".
- Có tên độ đo, đơn vị, bộ dữ liệu và chiều tốt: "recall@20 ↑", "RMSE ↓".
- Tối đa 8 cột hoặc 4 đường. Nhiều hơn thì chọn lọc theo 5.4.
- Ghi giá trị trực tiếp lên cột; khi đó bỏ đường lưới. Nhiều điểm thì chỉ ghi điểm đầu, cuối và điểm được nhắc tới.
- Đặt tên dãy cạnh đường hoặc cột. Chỉ dùng chú giải khi không đủ chỗ.
- Nguồn có độ lệch chuẩn thì vẽ khoảng sai số và ghi rõ đó là gì.

### 5.3. Bảng: bắt buộc

- Phần chính tối đa 7 hàng × 6 cột, tính cả đầu bảng. Bảng lớn hơn đưa vào phụ lục.
- Số căn phải, chữ căn trái. Cùng một cột có cùng số chữ số thập phân **như trong nguồn**.
- Đơn vị và chiều tốt đặt ở đầu cột, không lặp lại trong ô.
- Giá trị tốt nhất in đậm. Bằng nhau thì in đậm cả hai.
- Hàng của phương pháp đề xuất dùng nền `surface`. Chỉ kẻ ngang mảnh, không kẻ dọc.

### 5.4. Trung thực với số liệu

- Cắt bớt hàng thì ghi rõ: "5/12 mô hình, đầy đủ ở Phụ lục A".
- **Không được bỏ hàng có kết quả bằng hoặc tốt hơn phương pháp đề xuất.**
- Chỉ so sánh các số cùng bộ dữ liệu, độ đo, cách chia dữ liệu. Khác điều kiện thì ghi rõ hoặc không so.
- Chỉ viết "có ý nghĩa thống kê" khi nguồn có kiểm định.
- Khác biệt nhỏ và không có kiểm định thì viết "gần bằng", không viết "tốt hơn".

**Lỗi cần tránh:** cắt trục cột; tô đậm mọi số; dán ảnh chụp bảng; để người xem tự tìm kết luận; vẽ xu hướng từ 2 điểm.

## 6. Nội dung toán học

**Nguyên tắc:** công thức có mặt để giải thích phương pháp, không để tạo cảm giác phức tạp. Người xem phải hiểu nó *làm gì* trước khi đọc từng ký hiệu.

**Bắt buộc**

- Mỗi slide một công thức chính, tối đa hai nếu công thức sau suy ra từ công thức trước.
- Công thức luôn đi cùng bốn thứ: (1) một câu nói nó làm gì; (2) nghĩa của **mọi** ký hiệu mới; (3) một trực giác hoặc ví dụ số nhỏ, ghi "Minh họa"; (4) nguồn tới số công thức.
- Ký hiệu giống hệt báo cáo và thống nhất trên cả bộ slide. Vector, ma trận in đậm nếu báo cáo in đậm.
- Công thức trên slide phải sửa được trong PowerPoint, màu `text`. Ảnh PNG 300 DPI chỉ để dự phòng. Chữ trong công thức khi chiếu phải lớn ít nhất bằng chữ nội dung (20pt).
- Sau khi dựng, so công thức trên slide với công thức gốc: chỉ số trên, chỉ số dưới, dấu mũ, giới hạn tổng, dấu trừ.

**Viết LaTeX cho `scripts/render_math_png.py`**

- Dùng được: `\mathbf`, `\bm`, `\boldsymbol`, `\mathcal`, `\mathbb`, `\text`, `\textbf`, `\operatorname`, `\hat`, `\frac`, `\tfrac`, `\sum`, `\left( \right)`, `\lVert`, `\underbrace`.
- Ma trận, hệ, nhiều dòng: đặt trong `pmatrix`, `cases`, `aligned`. Không để `\\` đứng ngoài các khối này.
- Không dùng được: `\xrightarrow`, `\cancel`, `\newcommand` và một số ký hiệu hiếm. Chương trình sẽ báo tên lệnh bị lỗi.
- Gặp lệnh không dùng được thì đổi sang cách viết khác **cùng nghĩa**. Không có thì cắt ảnh từ báo cáo. **Không sửa toán học để dựng cho được.**

**Thuật toán:** tối đa 8 bước, mỗi bước một dòng, đánh số. Chỉ rõ đầu vào, đầu ra và **bước nào là đóng góp mới**. Mã giả đầy đủ đưa vào phụ lục.

**Chứng minh:** phần chính chỉ nêu định lý, điều kiện, ý tưởng trong 2–3 bước. Chứng minh đầy đủ đưa vào phụ lục.

**Ngoại lệ:** slide phụ lục được bỏ trực giác và ví dụ, nhưng vẫn phải giải thích ký hiệu.

**Lỗi cần tránh:** LaTeX thô trong ô chữ; ký hiệu không giải thích; ký hiệu có chỉ số gõ thành `e_u` trong bullets (thay bằng lời, ví dụ "vector của người dùng u"); công thức nhỏ hơn chữ nội dung; ba công thức trên một slide.

## 7. Trích dẫn và bằng chứng

**Nguyên tắc:** hội đồng phải biết ngay điều này do ai nói và nằm ở đâu.

| Loại nhận định | Cách ghi |
|---|---|
| Kết quả của người trình bày | `Báo cáo, Bảng 4.2` |
| Kết quả của người khác | `Tác giả và cộng sự, Hội nghị Năm [n], Table 4` |
| Số tự tính | `Tính từ [n], Table 4` |
| Hình lấy nguyên | `Nguồn: [n], Hình 2` |
| Hình vẽ lại | `Vẽ lại từ [n], Hình 2` |
| Kiến thức phổ biến trong ngành | Không cần nguồn |

**Bắt buộc**

- Nguồn chỉ rõ tới bảng, hình, công thức hoặc mục. Chỉ ghi tên bài là chưa đủ.
- Slide có nhiều nguồn thì đặt `[n]` ngay cạnh nhận định, chân trang ghi đầy đủ.
- Nói về việc của người khác thì chủ ngữ là họ: "Các tác giả đề xuất", không viết "chúng tôi".
- Slide Tài liệu tham khảo chỉ gồm các mục có `[n]` trên slide, giữ đúng số thứ tự trong báo cáo. Mỗi mục có tác giả, tên bài, nơi công bố, năm, DOI hoặc arXiv **nếu báo cáo có**.
- Dùng một kiểu trích dẫn thống nhất, theo kiểu của báo cáo.

**Ngoại lệ:** tên phương pháp đã trích ở slide trước thì slide sau chỉ cần `[n]`.

**Lỗi cần tránh:** "theo nhiều nghiên cứu"; dán nguyên danh sách 40 tài liệu; URL trần; nguồn chỉ có ở slide cuối.

## 8. Thiết kế từng loại slide

Cột "Bố cục" dùng mã ở 4.2. Báo cáo không có nội dung cho loại nào thì bỏ loại đó (spec, mục 2.4).

| Slide | Trả lời câu hỏi | Phải có | Bố cục | Lỗi hay gặp |
|---|---|---|---|---|
| **Bìa** | Đề tài gì, của ai? | Tên đề tài đầy đủ, người trình bày, giảng viên, đơn vị, ngày (nếu có) | Riêng. Tên đề tài là phần lớn nhất | Quá nhiều logo, tự đặt lại tên đề tài |
| **Giới thiệu** | Vấn đề gì, quan trọng với ai? | Một tình huống cụ thể, phạm vi bài toán, đầu vào và đầu ra | B7 | Mở đầu chung chung như "Ngày nay…" |
| **Khoảng trống nghiên cứu** | Cách hiện có còn thiếu gì? | Hướng đã có kèm `[n]` → điểm chưa giải quyết → hệ quả | B6, hoặc B3 với các tiêu chí so sánh | Chê công trình khác mà không có nguồn; tự nghĩ ra khoảng trống |
| **Mục tiêu, câu hỏi nghiên cứu** | Bài này sẽ trả lời gì? | 1–3 câu hỏi có đánh số, trả lời được bằng bằng chứng; đóng góp chính | B8 hoặc B9 | Mục tiêu là việc làm ("tìm hiểu…") thay vì câu hỏi |
| **Tổng quan phương pháp** | Ý tưởng chính là gì? | Sơ đồ có đầu vào, các bước, đầu ra; phần mới tô `accent` | B5 | Sơ đồ quá 7 khối; không chỉ ra phần mới |
| **Công thức, thuật toán** | Bước then chốt làm gì? | Theo mục 6 | B4 | Chép cả trang suy dẫn |
| **Thiết lập thực nghiệm** | Vì sao kết quả đáng tin? | Dữ liệu và quy mô, cách chia, độ đo và nghĩa của nó, mô hình so sánh, cấu hình ảnh hưởng kết quả | B3 | Liệt kê mọi tham số; dùng độ đo mà không giải thích |
| **Kết quả chính** | Câu hỏi 1 được trả lời thế nào? | Tiêu đề là kết luận kèm phạm vi; bằng chứng; mức chênh | B1, B2 | Tiêu đề "Kết quả"; không nói rút ra gì |
| **Kết quả so sánh, bóc tách** | Hơn ở đâu, nhờ thành phần nào? | Đủ mô hình so sánh, gồm trường hợp hòa và thua | B3, B2 | Chỉ khoe chỗ thắng |
| **Thảo luận** | Vì sao, và có nghĩa gì? | Giải thích có trong báo cáo; trường hợp không như mong đợi | B6, B7 | Lặp lại số; suy đoán như sự thật |
| **Hạn chế** | Kết quả không áp dụng được ở đâu? | 2–4 hạn chế, mỗi cái kèm **ảnh hưởng tới kết luận** | B8 | "Do thời gian có hạn…"; giấu xuống phụ lục |
| **Kết luận** | Trả lời câu hỏi nghiên cứu ra sao? | Từng câu hỏi kèm câu trả lời và một con số; hướng tiếp theo nối với một hạn chế | B9 | Đưa ra thông tin mới; chỉ kể việc đã làm |
| **Tài liệu tham khảo** | Nguồn ở đâu? | Theo mục 7 | B10, cỡ chữ theo mục 2 | Danh sách không khớp `[n]` |
| **Phụ lục** | Nếu bị hỏi thêm thì sao? | Bảng đầy đủ, cấu hình chi tiết, suy dẫn, câu hỏi dự đoán | B3, B4 | Đổ mọi thứ còn thừa vào |

**Tiêu đề slide kết quả là một kết luận có phạm vi**, và đặt `title_kind: "action_title"`. Tiêu đề **không được nói rộng hơn bằng chứng trên chính slide đó**: biểu đồ chỉ có một cấu hình thì tiêu đề không được viết "ở cả ba cấu hình".

| Chưa tốt | Tốt hơn |
|---|---|
| Kết quả thực nghiệm | Mô hình A hơn B ở cả ba cấu hình (tập X) |
| Mô hình A vượt trội | Trên tập Y, A chỉ ngang B về F1 |

## 9. Thống nhất nhưng không đơn điệu

| Giữ cố định trên cả bộ | Được thay đổi theo nội dung |
|---|---|
| Vị trí tiêu đề, breadcrumb, nguồn, số trang | Bố cục B1–B10 |
| Font, cỡ chữ theo vai trò, bảng màu | Tỷ lệ chia cột |
| Kiểu bảng, kiểu biểu đồ, kiểu khối trong sơ đồ | Loại bằng chứng: hình, bảng, công thức, số lớn |
| Tên, ký hiệu, màu của từng đối tượng | Mức dày hay thoáng |

**Bắt buộc**

- Không quá **2 slide liên tiếp** cùng một mã bố cục trong phần chính.
- Bộ từ 10 slide chính trở lên dùng ít nhất **4 mã bố cục** khác nhau.
- Slide chỉ có chữ (B10) tối đa **1/4** số slide chính.
- Slide mang kết quả quan trọng nhất phải thoáng nhất và có điểm nhấn mạnh nhất.

**Ngoại lệ:** chuỗi slide cùng bố cục để so sánh trực tiếp (ví dụ ba bộ dữ liệu, cùng một biểu đồ). Khi đó giữ nguyên trục và thứ tự.

**Lỗi cần tránh:** đổi bố cục chỉ để cho khác; mỗi biểu đồ một kiểu; thêm biểu tượng, ảnh minh họa chung chung.

### Xem lại cả bộ trước khi giao

1. Ghép ảnh mọi slide thành một trang. Có slide nào lạc kiểu, hoặc một dãy slide trông giống hệt nhau không?
2. Thu ảnh còn khoảng 1/4. Còn đọc được tiêu đề và thấy điểm chính không?
3. Đọc riêng các tiêu đề. Có thành một lập luận không?
4. Chuyển ảnh sang đen trắng. Biểu đồ còn phân biệt được không?

## 10. Yêu cầu cho `layouts/academic_defense.py`

Đây là **đề xuất**. Tới 29/12/2026 file này mới chia vùng nội dung và đặt công thức sửa được. Phần dưới là những gì bộ dựng riêng cần có để tiêu chuẩn trên thành slide thật. Không cần sửa `schemas/`, vì `chart`, `table` là object mở và `layout` là chuỗi tự do.

| Việc | Yêu cầu |
|---|---|
| Khung chung | Đọc font, màu, lề, cỡ chữ từ `spec["brand"]`. Breadcrumb 14pt không viết hoa, nguồn và số trang 12pt, không có thanh màu trên cùng |
| Bảng | 18pt; tự căn phải cột số; nhận thêm `highlight_rows`, `bold_cells`; vẽ được `bullets` bên dưới |
| Biểu đồ | Vẽ được cả khi không có `bullets`; vẽ được `hero_metric`; trục cột từ 0; nhãn số; nhận thêm `type` (`bar`, `column`, `line`), `series`, `highlight`, `number_format`, `better` (`up` hoặc `down`) |
| Công thức | **Đã có:** công thức sửa được, tự thu nhỏ theo khung. **Còn thiếu:** tỷ lệ 7/5, cảnh báo khi nhỏ hơn 20pt |
| Hình | Chiếm vùng chính theo B5 hoặc B7, có chú thích và mô tả thay thế (alt text) |
| Thẻ, hỏi đáp | Nhận `layout` mới `cards`, `qa`, tách nhãn từ `**Nhãn:** nội dung` |
| Không bỏ sót nội dung | Trường có dữ liệu mà không vẽ được thì phải thêm vào `warnings`. Đã có cho phần lớn trường; còn thiếu `subtitle`, ảnh thứ hai và chú thích ảnh |
| Sửa được | Dùng placeholder cho tiêu đề và nội dung; bullets là danh sách thật, không phải ký tự "•" |
