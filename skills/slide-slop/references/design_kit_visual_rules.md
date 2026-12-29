# Quy tắc trực quan hóa Frontend Design Kit

## Chọn công cụ theo đầu ra

| Người xem cần | Công cụ | Yêu cầu |
|---|---|---|
| Đọc quan hệ, nhánh hoặc thứ tự | Mermaid | Lưu mã nguồn sơ đồ và xác nhận từng cạnh có căn cứ. Cấu hình `securityLevel: strict` cho bản mẫu. |
| Kéo node, nối cạnh hoặc thử workflow | React Flow | Lưu mô hình nodes/edges; kiểm tra điều kiện nối; hỗ trợ bàn phím và có thao tác đặt lại bản mẫu. |
| Hiểu một thay đổi theo thời gian | Manim | Dựng video từ scene có nguồn. Cho người xem chủ động phát, tạm dừng và đọc tóm tắt dạng chữ. |
| So sánh giá trị | Biểu đồ hoặc bảng | Lấy giá trị từ nguồn; ghi đơn vị, mốc 0 và phạm vi trục. Dùng bảng khi cần đọc chính xác nhiều giá trị. |
| Theo dõi hệ thống thật | Workflow + dữ liệu runtime | Lấy trạng thái từ sự kiện đã xác minh. Gắn nhãn minh họa nếu đang dùng dữ liệu mẫu. |

## Quy tắc nghiệm thu

| Mã | Quy tắc | Cách kiểm tra |
|---|---|---|
| `VIS-FACT-01` | Số liệu, đơn vị, nguồn và cạnh của sơ đồ khớp dữ liệu đầu vào. Thiếu nguồn thì đánh dấu mô phỏng hoặc thiếu căn cứ. | Đối chiếu từng giá trị, nhãn và cạnh với nguồn hoặc dữ liệu mẫu có khai báo. |
| `VIS-CHART-02` | Chiều dài cột bắt đầu từ mốc 0, số `0` có độ dài bằng 0 và dấu âm được giữ. | So sánh các thanh với dữ liệu gốc, đọc nhãn trục và thử ca `0`/âm. |
| `VIS-LAYOUT-03` | Mỗi slide có một thông điệp. Tiêu đề, biểu đồ, nhãn và chú thích đủ chỗ; bỏ badge trang trí và nội dung lặp. | Mở slide trên desktop và chiều rộng khoảng 390 px. Kiểm tra tràn khung, vỡ chữ và zoom. |
| `VIS-FLOW-04` | Có tên node rõ, điểm đầu/cuối và điều kiện nối. Điều khiển bàn phím có focus nhìn thấy. | Kéo node, thử nối hợp lệ và không hợp lệ, dùng bộ chọn bàn phím, rồi đặt lại. |
| `VIS-MOTION-05` | Chuyển động thể hiện tiến trình hoặc thay đổi. Video có nút điều khiển, tóm tắt và không tự phát. | Kiểm tra Play, Pause và hết video. Kiểm tra cấu hình giảm chuyển động và đọc phần tóm tắt. |
| `VIS-OFFLINE-06` | Deck tự chứa mở qua `file://`, các tương tác và media không phụ thuộc CDN. | Mở file bản bàn giao. Thử cả ba renderer, xem trạng thái lỗi và kiểm tra yêu cầu mạng. |

Các lỗi `VIS-FACT-01` và `VIS-CHART-02` chặn bàn giao khi làm sai thông tin. Những lỗi khiến người xem không thể đọc hoặc thao tác cũng chặn bàn giao. Ghi kết quả kiểm tra đã thực hiện theo từng ca.

## Thiết lập bản mẫu thử nghiệm

Mã demo và scene Manim nằm trong [`html/design-kit/`](../html/design-kit). Demo này tách riêng khỏi renderer HTML mặc định và không được tự gọi từ skill. Nó dùng Node.js 22+, Python 3.10, Manim Community 0.19.1 và các phiên bản npm trong lockfile. Lockfile ghi lại phiên bản, không thay thế bước duyệt dependency.

Chỉ render/build khi môi trường đã có các dependency được đội dự án kiểm duyệt và phê duyệt. Không tải, cài hay chạy package chưa được duyệt. Khi không có môi trường đó, dùng [wireframe offline không phụ thuộc các package này](../html/templates/preview_wireframe.html).

Từ repo root, scene [`PipelineScene`](../html/design-kit/pipeline_scene.py) dùng tên `pipeline.mp4` và `pipeline-poster.png` với media dir `.anti-slop/frontend-design-kit/manim`. Sau khi có hai asset và môi trường đã duyệt, chạy `npm.cmd run build` trong `skills/slide-slop/html/design-kit`. Bản build nhúng JavaScript, CSS, poster và MP4; HTML xuất ra tại `Agen/frontend-design-kit/index.html`. Video, cache và bản xuất không được đưa lên Git chung.

### Ca nghiệm thu của deck

1. Slide **Kiến trúc** render sơ đồ từ mã Mermaid và đọc được cả ba nhánh.
2. Slide **Workflow** cho kéo, zoom và đặt lại. Thử nối `Yêu cầu` tới `Kiểm chứng` bằng bộ chọn. Chuyển slide rồi quay lại để kiểm tra trạng thái còn trong phiên.
3. Slide **Manim** phát video có bốn bước và giữ trạng thái dừng khi chưa bấm Play. Điều khiển video hoạt động khi mở qua `file://`.
4. Slide **Dữ liệu** hiển thị `4 + 2 + 4 + 3 = 13`, đối chiếu số tên theo từng nhóm.
5. Slide **Quy tắc** chỉ cập nhật số mục đã duyệt khi người xem tích ô. Kiểm tra thêm phím mũi tên, nút lời dẫn và màn hình hẹp.

Tài liệu công cụ: [React Flow](https://reactflow.dev/learn) · [Mermaid](https://mermaid.js.org/config/configuration) · [Manim Community](https://docs.manim.community/en/stable/installation/windows.html).
