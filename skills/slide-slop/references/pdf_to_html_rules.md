# Quy tắc chuyển PDF slide sang HTML theo style

Dùng cho **PDF trình chiếu**, không thay thế bộ dựng PPTX. Quy tắc chống bịa và style YAML gốc vẫn là nguồn chuẩn. HTML viewer chỉ điều hướng; không áp thiết kế của gallery cho nội dung từng trang.

## Quyết định chuyển đổi

1. Chọn style theo `--style` đã xác nhận → `style_id` của spec gốc → router lấy mục đích, khán giả hoặc đoạn chữ đầu PDF. Nếu router phân vân, trả ứng viên và hỏi lại; không chọn `standard-clean` âm thầm. `--style standard-clean` là lựa chọn hợp lệ. Nếu người dùng chỉ định style khác spec, ghi `STYLE_OVERRIDE_EXPLICIT`. Không suy style từ màu ảnh hoặc tên tệp.
2. Nạp đúng một `style_file` từ router. Phần dựng HTML dùng palette, font, cỡ chữ, căn nội dung, lề và ngưỡng chữ của pack. Với Bảo (`western-keynote`), dùng cỡ chữ keynote và kiểm tra ngưỡng chữ/lời dẫn; `academic-defense` kiểm tra breadcrumb và giữ công thức; `jp-corporate` kiểm tra nguồn, ngày, rủi ro và phụ lục; `standard-clean` giữ phong cách trung tính. Những luật không thể suy chắc từ PDF là điểm kiểm tra thủ công, không phải tuyên bố đạt chuẩn.
3. Mỗi trang PDF tương ứng một trang HTML, cùng thứ tự. `structured_html` chỉ khi lớp văn bản có thứ bậc rõ hoặc khớp spec và không có dấu hiệu cấu trúc phức tạp. Giữ nguyên chữ, thứ tự, dấu âm, số 0, đơn vị và nguồn. Khi có spec, số lượng trang phải khớp; nội dung hỗ trợ được so theo đúng thứ tự, chỉ chuẩn hóa NFC và khoảng trắng. Lời dẫn chỉ lấy từ spec đã ghép khớp, không sinh từ PDF.
4. `source_page` giữ hình cả trang theo tỷ lệ PDF khi có biểu đồ, sơ đồ, công thức nghi ngờ, scan, ảnh, bố cục chồng/multi-column, style quá dày hoặc trường spec chưa ánh xạ (vd brand, layout riêng của Bảo). Không OCR, không dựng lại node, số, nguồn hay quan hệ. Bản hình có văn bản trích xuất riêng nếu PDF có lớp chữ; thứ tự văn bản trích trên trang phức tạp cần người duyệt. `--preserve-pages` chọn giữ hình toàn bộ deck nếu ưu tiên bố cục gốc.
5. Duyệt báo cáo theo trang. `CONVERTED` nghĩa là không phát hiện vấn đề bằng các kiểm tra hiện có, **không** nghĩa là đã đối chiếu mọi luật của chủ style. `REVIEW_REQUIRED` là đã xuất HTML nhưng có fallback hoặc dữ liệu chưa xác nhận. Kiểm tra thủ công bằng PDF gốc khi bàn giao, nhất là biểu đồ, số, ngày tháng, ghi chú, nguồn, logo và thứ tự đọc. PDF liên kết, animation và biểu mẫu không được tái dựng thành tương tác gốc.

## Cách giữ tỷ lệ và bố cục

- PDF → HTML và `slide_spec.json` → HTML dùng chung mô-đun `html/slide_style.py` để lấy cỡ chữ từng vai trò, lề, font và fallback từ style pack. Cỡ chữ/lề scale theo chiều rộng **slide**, không theo viewport hay breakpoint riêng cho từng style. PDF dựng theo tỷ lệ từng trang gốc; preview từ spec dùng khổ deck của PPTX. Khổ PDF ngoài dải slide (1:1 đến 5:2) giữ hình gốc.
- HTML preview áp dụng quy tắc phần đầu/chân trang và trang bìa của style. Nếu nguồn chứa section, ngày hoặc trích dẫn mà style không đặt trên slide, HTML giữ ở vùng ngữ cảnh bên ngoài thay vì bỏ. Không tự sinh ngày còn thiếu. Với spec học thuật, công thức có sẵn được nhúng offline và đặt cạnh phần giải thích nếu có; converter PDF không suy công thức từ trang raster.
- Cấu hình style chỉ chi phối phần `structured_html`; `source_page` vẫn giữ phong cách xuất hiện trong PDF gốc. Kết quả không phải bản triển khai đầy đủ từng layout đặc thù của PPTX hoặc mẫu Canva.

## Chạy từ repo root

```powershell
python skills/slide-slop/html/pdf_to_html.py --pdf .anti-slop/input.pdf --style western-keynote
python skills/slide-slop/html/pdf_to_html.py --pdf .anti-slop/input.pdf --spec .anti-slop/slide_spec.json
python skills/slide-slop/html/pdf_to_html.py --pdf .anti-slop/input.pdf --hint "bảo vệ khóa luận"
```

Đầu ra mặc định: `.anti-slop/pdf-html/index.html` (mở offline) và `.anti-slop/pdf-html/report.json` (router, kiểu dựng và cảnh báo từng trang). Dùng `--out-html` / `--out-report` để đổi đường dẫn. Dùng thư mục mới khi thử route để tránh nhầm với HTML cũ; lúc router chưa chọn được style, converter không tạo hay ghi đè HTML. Mã thoát `0` khi có HTML, `2` khi router cần người dùng xác nhận, `1` khi đầu vào/lỗi thực thi không cho chuyển.

Converter dùng PyMuPDF **đã có và đã được phê duyệt trong môi trường**, không tải hoặc cài dependency; không có thư viện thì báo thiếu. Không gọi mạng, không thực thi JavaScript/đính kèm trong PDF và không nhúng PDF thô. Các giới hạn mặc định: PDF tối đa 80 MiB, 120 trang; tổng PNG trung gian tối đa 64 MiB. Kết quả demo/QA không commit.
