# Quy tắc mặc định · Slide HTML

Áp dụng cho đầu ra `html` / `both`. PPTX và HTML đọc chung `slide_spec.json`; không sửa dữ kiện để vừa khung. Các tên preset dưới đây là **quyết định bố cục**, không phải trường mới trong schema. Dùng trường/layout có sẵn; nếu renderer chưa hỗ trợ, ghi rõ và chọn fallback đã duyệt.

## Chọn layout trước khi chọn thư viện

| Câu hỏi cần trả lời | Preset HTML 16:9 | Mặc định / fallback |
|---|---|---|
| Ai gọi ai, theo thứ tự nào? | **Sequence toàn chiều ngang.** Actor ở đầu cột, thời gian đi từ trên xuống; nét đứt cho phản hồi; nhãn trên mũi tên. | Tối đa khoảng 5 lane và 8 thông điệp mỗi slide. Nếu dài, chia theo pha và lặp tiêu đề lane. Mẫu dùng SVG nội bộ; parser Mermaid hiện tại chưa hỗ trợ `sequenceDiagram`. Ngoài mẫu, dùng SVG/PNG tĩnh đã duyệt hoặc bảng thứ tự `Bước / Từ / Đến / Thông điệp`; không đổi sequence thành flowchart nếu mất thứ tự gọi/trả. |
| Bước tiếp theo là gì? Thành phần nào kết nối nhau? | **Flow toàn chiều ngang** khi có nhãn cạnh hoặc trên 4 nút; **64:36** chỉ khi sơ đồ gọn và cột phụ giải thích một kết luận. Đi trái → phải hoặc trên → dưới, không trộn hướng. | Mermaid flowchart IR → SVG bằng adapter nội bộ. Từ 7 nút hoặc khi cạnh cắt qua nhãn, thử tách theo pha; không thu nhỏ để nhét vừa. Gắn nhãn cho nhánh quyết định; tương tác chỉnh node không phải mặc định của deck. |
| Nhóm nào lớn hơn hoặc chênh bao nhiêu? | **Biểu đồ 64:36** nếu có kết luận ngắn; **toàn chiều ngang** nếu nhãn dài hoặc cột phụ không có nội dung. | Cột ngang cho tên dài; cột dọc cho nhóm ngắn. Trục cột bắt đầu tại 0 hoặc cắt qua 0 nếu có âm. Một màu cho một series; màu thứ hai chỉ để mã hóa ý nghĩa. |
| Chỉ số thay đổi thế nào theo thời gian? | **Đường + chú thích**; ưu tiên một series, giữ thứ tự thời gian. | SVG đường nội bộ (`diagram_line_chart`, chỉ HTML) dùng các kỳ cách đều theo thứ tự nguồn. Nếu khoảng thời gian không đều, thiếu/mơ hồ hoặc cần đầu ra PPTX song song, dùng bảng/timeline phù hợp hoặc hỏi lại; không tự nội suy. Nêu đơn vị và điểm đọc chính. |
| Từng nhóm chiếm bao nhiêu trong một tổng? | **Vòng tỷ trọng + bảng nhãn** cho 2–5 nhóm, có tổng và giá trị gốc cạnh tỷ lệ. | `diagram_donut_chart` (chỉ HTML), `chart.parts_of_whole: true` khi nguồn xác nhận nhóm không chồng lặp và phủ hết tổng; số không âm, tổng dương. Không dùng vòng để so sánh chênh lệch nhỏ hoặc gộp các đơn vị khác nhau. |
| Người xem cần đọc ảnh hoặc bằng chứng nào? | **Ảnh 64:36** với giải thích ngắn; **toàn chiều ngang** khi người xem phải đọc chi tiết trên ảnh. | `contain` mặc định, giữ tỉ lệ; không cắt ảnh bằng chứng. Có mô tả thay thế, caption và nguồn. Với file ngoài hoặc renderer chưa nhúng được, không vẽ ảnh giả; báo thiếu và dùng fallback đã duyệt. |
| Người xem cần làm gì với chuyển động? | Bản tĩnh phải đầy đủ trước. Tương tác/animation chỉ làm rõ trạng thái hoặc thứ tự. | Điều khiển bằng bàn phím, không tự chạy mặc định, hỗ trợ `prefers-reduced-motion`. Mô phỏng có thẻ “minh họa”; trạng thái runtime thật cần nguồn trạng thái thật. |

## Guardrails khi AI dựng slide

- **Một slide, một kết luận, một visual chính.** Thứ tự: tiêu đề → visual → nguồn/đơn vị; diễn giải dài chuyển sang notes hoặc slide tiếp. Đừng mặc định dùng lưới card, badge, icon và cột phụ cho mọi slide.
- **Khung trắng khi được yêu cầu.** Canh theo lưới 8 pt, căn mép chung giữa tiêu đề, visual và chân trang; dùng khoảng trắng để phân nhóm. Mặc định một accent; dùng thêm màu khi cần mã hóa vai trò, nhánh hoặc trạng thái. Không gradient, glow, glass hay hiệu ứng trang trí. Preview trắng không tự thay palette PPTX/brand đã duyệt.
- **Giữ nét riêng của style:** lấy font, cỡ chữ, lề và quyền hiển thị đầu/chân trang từ style pack đang dùng. `jp-corporate` không thêm dải màu trái/trên bị cấm và tôn trọng quy tắc bìa; `academic-defense` ưu tiên phương pháp, đơn vị, nguồn và chỉ chia cột công thức khi có phần giải thích; `western-keynote` dùng câu chốt ngắn, visual lớn và không thêm footer cho keynote thuần; `standard-clean` giữ cấu trúc trung tính. Giữ nguồn và ngữ cảnh đã cung cấp bên ngoài khung khi style không đặt chúng trên slide.
- **Không đổi dữ liệu để làm đẹp.** Không bỏ số 0, dấu âm, đơn vị, nguồn, mốc, nhãn cạnh hoặc đổi thứ tự thời gian. Chỉ ghi `VERIFIED` khi đã đối chiếu bằng chứng. Dữ liệu minh họa phải ghi rõ. Biểu đồ sai cấu trúc hoặc loại không hỗ trợ phải báo rõ; không làm cột giả hoặc bịa số.
- **Chặn trước khi bàn giao:** chữ thường đạt tương phản ≥ 4.5:1, chú thích và nhãn đọc được ở mức 100%, đầu mũi tên không chạm chữ, không clipping hoặc đè vùng nguồn. Ở màn hình hẹp, cho pan vùng slide 16:9 thay vì co chữ vô hạn. Kiểm tra khi in: chrome/controls ẩn, nội dung và nguồn còn đủ.
- **Màu và chuyển động có nghĩa:** dùng màu theo vai trò trong flow (ví dụ đầu vào, thao tác, chờ, nhánh ra); đi kèm chữ hoặc hình để không phụ thuộc độc nhất vào màu. Chỉ vẽ sáng đường đang chạy và nhấn node của bước hiện tại. Tham khảo cách vẽ đường theo nhịp của [ManimGL / 3Blue1Brown](https://github.com/3b1b/manim), không sao chép mã hay thêm runtime. Bản tĩnh vẫn phải chứa đủ node và đường nối. Mô phỏng có nút chạy, tạm dừng, chọn bước và về tổng quan; không gắn trạng thái chạy thật lên ví dụ.
- **Mũi tên chuyển động:** chỉ chạy khi cần giải thích trình tự hoặc hướng dữ liệu. Nếu người dùng yêu cầu hiệu ứng khi mở slide, chạy một lượt ngắn, có nút dừng/chạy lại, không lặp vô hạn. Giữ nguyên đường nối tĩnh khi in, khi tắt hiệu ứng hoặc khi bật giảm chuyển động. Không đồng nhất chuyển động minh họa với trạng thái của hệ thống thật.
- **Offline trước:** không gọi CDN, runtime bên ngoài hoặc nhúng SVG tùy ý từ nguồn không tin cậy. Dùng HTML/CSS/SVG nội bộ hoặc ảnh/asset cục bộ đã duyệt. Tách output chạy thử vào thư mục bị ignore.

## Danh mục công cụ theo nhu cầu

| Nhu cầu | Dùng trong kit này | Chỉ xem xét khi có case riêng và dependency đã được duyệt |
|---|---|---|
| Flow, pipeline, kiến trúc tĩnh | Mermaid IR nội bộ → SVG hoặc shape PPTX | D2/Graphviz cho kiến trúc lớn, PlantUML cho UML |
| Workflow sửa node hoặc theo dõi thực thi | Mẫu SVG chỉ minh họa, không phải workflow editor | React Flow + ELK.js/Dagre; theo dõi thực thi còn cần dữ liệu runtime |
| Bar/line đơn giản | SVG nội bộ, hiển thị đơn vị; dùng bảng cho số chính xác | ECharts/Recharts/Vega-Lite cho dashboard, D3 cho biểu diễn đặc thù |
| Giải thích chuyển động | SVG/CSS hoặc điều khiển bước nội tuyến khi cần | Manim xuất video/poster; Motion/GSAP cho ứng dụng web; Three.js chỉ khi 3D có ý nghĩa |
| Nghiệm thu | Mở trình duyệt offline, kiểm tra responsive/print/keyboard và đối chiếu dữ liệu | Playwright/axe-core để tự động hóa khi môi trường đã duyệt công cụ |

Xem [đặc tả I/O S1-06](s1_06_html_preview_io.md) khi cần kiểm tra dữ liệu đầu vào/đầu ra và [wireframe review](../html/templates/preview_wireframe.html) cho ví dụ chạy được offline. Không coi thư viện ở cột cuối là đã cài hay là điều kiện mặc định của preview. [Demo Design Kit thử nghiệm](design_kit_visual_rules.md) nằm riêng trong `html/design-kit/`; không tự build, chạy hoặc cài dependency của demo khi xuất slide.
