---
name: style-router
description: Route any anti-slop request (GUARD or FIX) to the right output skill and style pack before running. Use whenever output style is unspecified or ambiguous.
---

# Style Router

Bắt buộc chạy trước khi thực thi bất kỳ skill output nào (`slide-slop`, `report-slop`, `text-slop`, `code-slop`, `frontend-slop`).

## Quy trình
1. Kiểm tra đầu vào bằng `core/validate_input.py`. Thiếu trường bắt buộc → hỏi lại, không tự đoán.
2. Chạy `python core/route_request.py --output <type> --mode <GUARD|FIX> --lang <vi|en|ja> --hint "<mô tả>" --out .anti-slop/routing_plan.json`.
3. Nếu `status == "ROUTED"`: chuyển thẳng sang `skill_entry` kèm `style_file` đã chọn.
4. Nếu `status == "DISAMBIGUATE"`: dừng hỏi người dùng chọn **1 trong Top 2–3 `candidates`**, không tự chạy tiếp.
