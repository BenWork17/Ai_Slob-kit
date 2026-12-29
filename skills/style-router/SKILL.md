---
name: style-router
description: Route any anti-slop request (GUARD or FIX) to the right output skill and style pack before running. Use whenever output style is unspecified or ambiguous.
---

# Style Router

> Quy ước đường dẫn: tính từ **repo root**. Nếu chạy từ thư mục skill đã sync, xác định repo root trước (thư mục chứa `contracts/style_registry.yaml` và `core/route_request.py`).

Bắt buộc chạy trước khi thực thi bất kỳ skill output nào (`slide-slop`, `report-slop`, `text-slop`, `code-slop`, `frontend-slop`).

## Thứ tự ưu tiên
1. **`user_prompt` (cao nhất):** `style_id` chỉ định rõ hoặc tín hiệu rõ từ `style_hint` / `audience` / `brief` của người dùng.
2. **`layout`:** `layout_style_id` kế thừa từ layout/spec/template hiện có (chỉ dùng khi prompt không chỉ định rõ và không phủ định style đó).
3. **`default` (thấp nhất):** `fallback_style` (`standard-clean`) chỉ được chọn khi người dùng xác nhận (`--use-default` hoặc chọn trực tiếp).

## Quy trình (bắt buộc lặp lại nếu thiếu thông tin)
1. Kiểm tra đầu vào bằng `python core/validate_input.py --input <request.json>` (hoặc truyền inline `--mode`, `--output`, `--brief`, `--target`).
2. Chạy router:
   ```powershell
   python core/route_request.py --output <type> --mode <GUARD|FIX> --lang <vi|en|ja|multi> `
     --hint "<mô tả>" --brief "<nội dung>" [--layout-style <style_id>] [--use-default] `
     --validate --out .anti-slop/routing_plan.json
   ```
3. Xử lý kết quả:
   - `status == "ROUTED"`: chuyển sang `skill_entry` kèm đúng `style_file` đã chọn (ghi nhận rõ `priority_source`: `user_prompt` | `layout` | `default`).
   - `status == "DISAMBIGUATE"` (`retry_required: true`): dừng, hỏi người dùng chọn **1 trong Top 2–3 `candidates`** (hoặc xác nhận dùng mặc định), rồi **gọi lại router** với câu trả lời mới.
   - `status == "NEEDS_INPUT"` (`retry_required: true`): dừng, báo rõ `reason` / `missing_fields` / `did_you_mean`, thu thập thông tin thiếu rồi **gọi lại router**.
4. Tuyệt đối không chạy skill output khi chưa có `.anti-slop/routing_plan.json` với `status == "ROUTED"`.

## Lưu ý xử lý
- Chuẩn hóa Unicode (`NFKC`) cho tiếng Việt tổ hợp và ký tự ASCII toàn chiều rộng tiếng Nhật.
- Khớp ranh giới từ cho từ khóa Latin/tiếng Việt, bỏ qua các cụm đồng âm dễ nhầm (như `cập nhật`, `chuẩn bị`) và nhận diện phủ định cục bộ (không áp dụng, tránh, `not`, `〜ではない`).

## Load Scope
- Chỉ đọc `contracts/style_registry.yaml` (qua `core/route_request.py`), `schemas/request.schema.json` (khi kiểm tra đầu vào) và `.anti-slop/routing_plan.json`; không đọc `docs/`, `evals/`, hay các file `styles/*.yaml` trước khi style được chốt.
