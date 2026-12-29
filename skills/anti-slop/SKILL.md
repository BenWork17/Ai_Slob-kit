---
name: anti-slop
description: Master orchestrator for anti-slop-kit. Detects output types across a project, invokes style-router, and coordinates GUARD or FIX runs with unified contracts and Slop Score reporting.
---

# Anti-Slop Orchestrator

Skill cha điều phối toàn bộ 5 output (`slide-slop`, `report-slop`, `text-slop`, `code-slop`, `frontend-slop`).

## Thứ tự ưu tiên
**`prompt người dùng` > `layout` > `default`** (áp dụng cả khi chọn phong cách qua `style-router` lẫn khi hợp nhất cấu hình trong từng adapter).

## Quy trình
1. **Bắt buộc gọi `style-router` trước** (`python core/route_request.py ... --validate --out .anti-slop/routing_plan.json`). Nếu thiếu thông tin (`NEEDS_INPUT`) hoặc mơ hồ (`DISAMBIGUATE`), dừng hỏi người dùng rồi **gọi lại `style-router`** cho đến khi `status == "ROUTED"`.
2. Đọc `.anti-slop/routing_plan.json` (`status == "ROUTED"`) rồi gọi đúng skill output tương ứng (`skill_entry`), chia sẻ chung `contracts/global_anti_slop.yaml` và `evidence_dir`.
3. Với chế độ `FIX`: bắt buộc backup vào `.anti-slop/backup/`, hiển thị bảng lỗi và chờ `@Người làm duyệt` trước khi ghi đè.
4. Chạy lại script kiểm tra + `core/score_engine.py`, xuất báo cáo Trước/Sau vào `.anti-slop/`.
