# S1-06 · Đặc tả I/O preview HTML

Preview HTML dùng cùng `slide_spec.json` với PPTX. Sprint 1 nghiệm thu bốn style `jp-corporate`, `academic-defense`, `western-keynote` và `standard-clean`. Mỗi lần render nhận spec của một deck và xuất một HTML 16:9 tự chứa cùng file lời dẫn Markdown. [Schema](../../../schemas/slide_spec.schema.json) · [Wireframe tương tác](../html/templates/preview_wireframe.html)

## Đầu vào

| Nhóm | Trường | Quy ước cho preview |
|---|---|---|
| Cấu hình deck | `style_id`, `aspect_ratio`, `language` | Thiếu style dùng `standard-clean`. Style được chỉ định nhưng không hợp lệ cần báo lỗi. Thiếu tỷ lệ dùng `16:9`. Với `4:3`, preview dùng cùng khổ với PPTX. Chữ và lề scale theo chiều rộng của slide, không theo viewport. Dùng UTF-8, font stack có fallback tiếng Việt và tiếng Nhật. Với nội dung đa ngôn ngữ, gắn `lang` cho đoạn tiếng Nhật khi biết ngôn ngữ. |
| Metadata | `meta.title`, `meta.date_stamp`, `meta.presenter`, `meta.organization` | Tên tài liệu lấy từ `meta.title`, có thể lấy tiêu đề slide đầu làm mặc định. `jp-corporate` cần ngày từ spec. Khi thiếu ngày nguồn, báo thiếu dữ liệu và giữ trống ngày trên preview. |
| Danh sách slide | `slides[]`, `slides[].title` | Ít nhất một slide và mỗi slide có `title`, theo đúng thứ tự trong mảng. `index` là số hiển thị nếu được cung cấp, mặc định theo thứ tự từ 1. `layout` chọn cách bố trí, mặc định `bullets`. |
| Nội dung | `section`, `subtitle`, `bullets`, `hero_metric`, `table`, `chart`, `callout` | Dùng nguyên nội dung từ spec. Bảng dùng `headers` và `rows`. Chart dùng `labels`, `values` (số hữu hạn) và `unit` khi có. Giữ số `0`, dấu âm và thứ tự nguồn. Các layout đã nối renderer SVG: `diagram_horizontal_bar`, `diagram_vertical_bar`, `diagram_line_chart` (chỉ HTML, kỳ cách đều; `chart.spacing: equal`). Dữ liệu sai cấu trúc được thay bằng cảnh báo ngay tại vùng biểu đồ. |
| Tài nguyên | `images[].path`, `images[].caption`, `math_png_path`, `brand.logo_path` | Đọc file cục bộ theo quy ước đường dẫn hiện có của repo, nhúng vào HTML bằng data URI. Báo cảnh báo có số slide và trường khi file thiếu hoặc không đọc được. `math_latex` phải qua bước tạo ảnh công thức trước khi đưa vào phần hiển thị. |
| Nguồn và lời dẫn | `source_citation`, `speaker_notes`, `is_appendix` | Giữ nguyên nguồn và lời dẫn đã cung cấp. Hiện phụ lục theo thứ tự trong spec. `western-keynote` yêu cầu lời dẫn từng slide. Nếu thiếu, báo cảnh báo cho slide tương ứng. |

Mẫu dùng chung cho cả bốn style. Thay `style_id` để chạy style khác, rồi dùng các trường của từng bố cục cho ca chuyên biệt ở phần dưới.

```json
{
  "style_id": "standard-clean",
  "aspect_ratio": "16:9",
  "language": "vi",
  "meta": {"title": "Kết quả kiểm thử mẫu", "date_stamp": "2026-12-29"},
  "slides": [
    {
      "title": "Ưu tiên xử lý hai ca còn lại",
      "section": "Kết quả kiểm thử",
      "layout": "bullets",
      "bullets": ["Đạt 8 trên 10 ca.", "Rà hai ca còn lại trước khi bàn giao."],
      "source_citation": "Dữ liệu mô phỏng S1-06",
      "speaker_notes": "Trình bày phạm vi của 10 ca và nêu bước xác minh tiếp theo."
    }
  ]
}
```

## Đầu ra

```powershell
# Chạy từ repo root sau khi lưu mẫu vào .anti-slop/slide_spec.json
python skills/slide-slop/html/html_adapter.py `
  --spec .anti-slop/slide_spec.json `
  --out-html .anti-slop/preview.html `
  --out-notes .anti-slop/speaker_notes.md
```

| Đầu ra | Nghiệm thu |
|---|---|
| `preview.html` | Một file UTF-8 mở qua `file://`, CSS và JS nội tuyến, ảnh nhúng, không có request mạng hay CSS gradient. Mỗi slide 16:9 gồm tiêu đề, nội dung và chân trang theo style. Notes nằm ngoài khung, ẩn mặc định, mở bằng nút hoặc phím `N`. In một slide mỗi trang và ẩn bộ điều khiển. |
| `speaker_notes.md` | Tiêu đề deck, một mục cho mỗi slide theo đúng thứ tự. Có số slide, tiêu đề, nguồn nếu có và lời dẫn gốc. Slide thiếu lời dẫn ghi rõ trạng thái. |
| Kết quả CLI | Giữ JSON hiện có gồm `status`, `out_html`, `out_notes`, `style_id`, `slide_count`, `html_bytes`, `notes_bytes`. S1-16 cần báo cảnh báo có vị trí khi bỏ nội dung và trả lỗi cho đầu vào không hợp lệ. |

`output_path` trong spec dùng cho PPTX. Hai đường dẫn HTML và Markdown do từng đối số CLI xác định. Hai định dạng cần khớp thứ tự, tiêu đề, dữ liệu, nguồn, ảnh và lời dẫn. Mỗi renderer dùng phép đo bố cục riêng.

## Wireframe và trường theo style

| Style | Mẫu nền trắng | Kiểm tra khi dựng |
|---|---|---|
| `jp-corporate` | Sequence đăng ký: toàn chiều ngang cho 5 lane; thời gian đi từ trên xuống | `section`, `source_citation`, `meta.date_stamp`. Mẫu sequence là SVG tĩnh; adapter Mermaid chưa nhận `sequenceDiagram`. Giữ phụ lục nếu spec có `is_appendix`. |
| `academic-defense` | Biểu đồ 64:36: chọn cột ngang hoặc đường ở bên trái, một kết luận ở bên phải | `section`, `chart`, `source_citation`. Giữ số 0, âm, đơn vị; chỉ dùng đường với các kỳ cách đều. |
| `western-keynote` | Câu chốt lớn, một sơ đồ kiến trúc Mermaid toàn chiều ngang | `title`, `diagram_flowchart`, `speaker_notes`. Wireframe sáng theo brief; không đổi mặc định tối của style PPTX. |
| `standard-clean` | Workflow hai nhánh toàn chiều ngang (mô phỏng có điều khiển, màu theo vai trò) hoặc ảnh minh họa 64:36 kèm chú giải | `section`, `source_citation`, nội dung flow hoặc ảnh. Không bịa điều kiện nhánh; có caption và không cắt ảnh bằng chứng. |

### Tích hợp và quy tắc mặc định

- Skill nạp [quy tắc layout HTML](html_preview_rules.md) khi xuất `html` / `both`. Quy tắc ưu tiên đúng loại visual, một visual chính mỗi slide, chia slide nếu quá dày, không bịa dữ liệu và không phụ thuộc CDN.
- Sơ đồ kiến trúc dùng SVG nội bộ, bố cục ba vùng: đặc tả, bộ dựng riêng, tệp đầu ra. Mermaid nguồn trong `kit-mermaid-source` giữ cấu trúc tham chiếu; bản mẫu không chạy Mermaid.js.
- Mẫu biểu đồ lưu dữ liệu trong `kit-chart-source`. Cột ngang, cột dọc, đường và vòng tỷ trọng dùng chung `html_charts.py` với adapter. Ba kiểu đầu vào danh mục dùng cùng 13 công cụ chia theo bốn nhóm; mẫu đường dùng số liệu mô phỏng. Vòng tỷ trọng dùng `diagram_donut_chart` (chỉ HTML) và `chart.parts_of_whole: true` cho nhóm không chồng lặp. Tham khảo kiểu trình bày từ [Apache ECharts](https://github.com/apache/echarts); không tải hoặc cài runtime.
- Bản review có hàng thẻ ngang chọn mẫu, nút Mẫu trước/Mẫu sau và chế độ Trình chiếu (thoát bằng `Esc` hoặc nút thoát). Lời dẫn, in và hiệu ứng mũi tên nằm ở vùng tùy chọn dưới slide; không có sidebar hay nút lưới bố cục. Màn hình hẹp cuộn ngang trong hàng thẻ và khung 16:9, không cuộn ngang cả trang.

## Kiểm thử chuyển tiếp S1-16

1. Dùng cùng một spec cho PPTX và HTML ở mỗi style, rồi đối chiếu các trường theo bảng. Dùng cả slide chứa tiếng Việt và tiếng Nhật.
2. Mở offline và kiểm tra notes, in, tràn nội dung, bảng dài và ảnh thiếu. Kiểm tra biểu đồ có `values: [0, 8, -2]` và nhãn/đơn vị tương ứng.
3. Kiểm tra cách adapter báo cho `4:3`, ảnh thiếu, công thức thô và notes thiếu ở keynote.

Bản trình chiếu là mẫu review bố cục cho S1-06. Adapter hiện đã xuất HTML và notes. Những điểm còn cần triển khai ở S1-16 gồm nhúng ảnh/công thức thông thường, giữ đúng ngày và nguồn cho style Nhật, xử lý tỷ lệ và đơn vị biểu đồ, và báo các trường chưa render.
