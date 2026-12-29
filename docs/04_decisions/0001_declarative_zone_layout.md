# ADR 0001: Chuyển `pptx_adapter.py` sang kiến trúc Declarative Zone-Based Layout

- **Trạng thái:** Đã chấp nhận (`2026-12-28`)
- **Phạm vi:** `skills/slide-slop/scripts/pptx_adapter.py`, `skills/slide-slop/layouts/*.py`
- **Liên quan:** Review Sprint 1 mục 3

## 1. Bối cảnh & vấn đề
Phiên bản `pptx_adapter.py` trước đó cung cấp khoảng 10 hàm vẽ rời cấp thấp (ví dụ `add_textbox` nhận tới 10 tham số). Hệ quả:
- Mỗi file `layouts/<style_id>.py` phải tự tính tọa độ (`left_in`, `top_in`, `width_in`, `height_in`), cỡ chữ và màu sắc.
- Dễ lặp code, lệch lề giữa 5 phong cách và dễ bỏ sót nội dung trên `slide_spec.json` mà không có cảnh báo.
- Khó kiểm tra tràn chữ tập trung.

## 2. Quyết định
Chuyển sang mô hình **Declarative Zone-Based Layout**:
1. **Layout chỉ khai báo ý định (`ZonePlan`):** `template` (tên lưới vùng như `cover`, `single`, `two_col`, `metric_chart`, `top_bottom`, `closing`) + `slots` (nội dung nào nằm ở vùng nào).
2. **Module chung (`pptx_adapter.py`) chịu trách nhiệm toàn bộ phần dựng hình:**
   - Quy đổi tỷ lệ vùng (`ZONE_TEMPLATES`) → tọa độ thật theo kích thước slide + `margins` của style.
   - Áp `font_family`, `title_pt`, `body_pt`, `palette` theo ưu tiên: `spec.brand.*` > `styles/<style_id>.yaml` > fallback an toàn.
   - Tự kiểm tra tràn chữ (`estimate_text_overflow`) và phát warning.
   - Tự đối chiếu các field có dữ liệu trên slide với các field thực sự được render → cảnh báo **`unrendered content`** nếu có nội dung chưa được vẽ.
3. Giữ nguyên các tiện ích dùng cho kiểm tra/`FIX`: `resolve_defaults()`, `load_style()`, `extract_slide_text()`, `replace_run_text_preserve_style()`.

## 3. Hệ quả
- **Tích cực:** Mỗi file `layouts/<style_id>.py` rút gọn còn ~15–25 dòng cực dễ đọc; 0 trùng lặp phép tính tọa độ; không bao giờ âm thầm bỏ sót nội dung trên slide.
- **Đánh đổi:** Các bố cục quá đặc thù không nằm trong 6 lưới chuẩn sẽ cần thêm 1 entry mới vào `ZONE_TEMPLATES` trong `pptx_adapter.py` (thay vì vẽ tọa độ tự do trong file layout).
