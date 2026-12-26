---
name: anti-slop
description: Master orchestrator for anti-slop-kit. Detects output types across a project, invokes style-router, and coordinates GUARD or FIX runs with unified contracts and Slop Score reporting.
---

# Anti-Slop Orchestrator

Skill cha điều phối toàn bộ 5 output (`slide-slop`, `report-slop`, `text-slop`, `code-slop`, `frontend-slop`).

## Quy trình
1. Luôn gọi `style-router` trước để khóa `.anti-slop/routing_plan.json`.
2. Gọi đúng skill output tương ứng, chia sẻ chung `contracts/global_anti_slop.yaml` và `evidence_dir`.
3. Với chế độ `FIX`: bắt buộc backup vào `.anti-slop/backup/`, hiển thị bảng lỗi và chờ `@Người làm duyệt` trước khi ghi đè.
4. Chạy lại script kiểm tra + `core/score_engine.py`, xuất báo cáo Trước/Sau vào `.anti-slop/`.
