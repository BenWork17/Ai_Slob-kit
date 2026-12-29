# Glossary — Thuật Ngữ Dùng Chung (`anti-slop-kit`)

| Thuật ngữ | Định nghĩa ngắn | Ghi chú |
|---|---|---|
| **AI Slop** | Đầu ra do AI tạo ra mang dấu hiệu rập khuôn, thừa thãi, thiếu thẩm mỹ, thiếu cấu trúc hoặc bịa dữ kiện | Đo bằng 4 nhóm lỗi: ngôn từ, thị giác, cấu trúc/UX, căn cứ thực tế |
| **`GUARD` (Mode 1)** | Chống AI slop **ngay từ đầu** khi tạo mới bằng contracts, style pack và kiểm tra sau sinh | Dùng cho tạo mới Slide, Report, Text, Code, FE |
| **`FIX` (Mode 2)** | Quét và sửa **an toàn** output đã có sẵn, bắt buộc có backup `.bak`, duyệt diff và bảo toàn dữ kiện | Không tự sửa ngầm hàng loạt |
| **Style Router (`style-router`)** | Bộ điều hướng đứng trước mọi skill output để chọn đúng `style_id` (hoặc hỏi lại khi `confidence < 0.70`) | Cài tại `core/route_request.py` |
| **Style Pack** | File YAML khai báo quy tắc, bảng màu, font, `layout_defaults` và ngưỡng kiểm tra cho 1 phong cách | `skills/<skill>/styles/<style_id>.yaml` |
| **Zone Layout (`ZonePlan`)** | Cách khai báo bố cục theo vùng (*vùng nào chứa nội dung nào*) thay vì tự tính tọa độ/cỡ chữ/màu thủ công | Xem [ADR 0001](../04_decisions/0001_declarative_zone_layout.md) |
| **Slop Score (0–100)** | Điểm sạch 3 tầng: Hard Gate (`≤ 59` / `BLOCKED`) · Script Checks (~65 điểm) · Blind AI-Judge `0/1/2` (~35 điểm) | Cài tại `core/score_engine.py` |
| **Hard Gate** | Cổng chặn tuyệt đối cho lỗi chí mạng (sai/bịa số liệu, raw LaTeX, lộ secret, mất dữ kiện khi `FIX`) | Không lấy điểm đẹp khác bù được |
| **Golden Pair** | Cặp 1 file mẫu rất tệ (`slop < 55`) và 1 file chuẩn (`clean ≥ 90`) để kiểm chứng thước đo | Nằm trong `evals/` |
| **Mutation Test** | Cố tình làm sai 1 số liệu hoặc chèn 1 lỗi chí mạng vào file chuẩn → điểm bắt buộc tụt `≤ 59` | Chống lỗi thước đo "vô cảm" |
| **Preserve Invariants** | Quy tắc cấm làm mất/đổi số liệu, ngày tháng, tiền tệ, URL/path, phủ định, logic code khi `FIX` | Bật mặc định trong `request.schema.json` |
| **Action Title / Flip Test** | Tiêu đề slide dạng **1 câu kết luận đầy đủ**; đọc riêng các tiêu đề từ đầu → cuối ra trọn mạch chuyện | Đặc trưng của `consulting-mbb` |
| **Ho-Ren-So (報連相)** | Phong cách báo cáo Nhật: kết luận trước, hiện trạng, rủi ro, hành động tiếp theo & dữ liệu đối chiếu | Đặc trưng của `jp-corporate` |
