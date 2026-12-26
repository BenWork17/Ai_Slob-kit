---
name: slide-slop
description: Prevent (GUARD) and fix (FIX) AI slop in presentations — PPTX primary (python-pptx) with HTML preview, supporting 5 distinct styles via style-router.
---

# Slide Slop (`pptx` chính + `html` phụ)

## Pre-flight Check
1. Đọc `.anti-slop/routing_plan.json` (nếu chưa có → gọi `style-router` trước).
2. Nạp `references/base_rules.yaml` và `style_file` được chọn trong `styles/`.

## Input bắt buộc
- `mode`: `GUARD` (tạo mới từ `source_content` / `brief`) hoặc `FIX` (sửa `target_path` `.pptx`/`.html`).
- `output_format`: mặc định `pptx` (tùy chọn `html` hoặc `both`).
- `evidence_dir`: tùy chọn (nếu có sẽ đối chiếu số liệu thật; không có gắn `UNVERIFIED`).

## Workflow `GUARD`
1. Lập **`slide_spec.json`** khớp `schemas/slide_spec.schema.json`.
2. Gọi `scripts/pptx_adapter.py` (chính) và `scripts/html_adapter.py` (nếu yêu cầu preview).
3. Chạy `scripts/check_slide_slop.py` + `core/score_engine.py` để xác nhận đạt ngưỡng `READY` / `ACCEPTABLE`.

## Workflow `FIX`
1. Lưu bản gốc `.bak` vào `.anti-slop/backup/`.
2. Chạy `scripts/check_slide_slop.py` → xuất `slop_findings.json` & **Slop Score (Trước)**.
3. **Điểm dừng `@Người làm duyệt`:** xác nhận danh sách lỗi cần sửa.
4. Chạy `scripts/fix_slide_inplace.py` (chỉ sửa mục đã duyệt, bảo toàn số liệu/nguồn thật).
5. Re-scan + báo **Slop Score (Sau)** & diff tóm tắt.
