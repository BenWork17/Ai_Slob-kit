---
name: report-slop
description: Prevent (GUARD) and fix (FIX) AI slop in technical and academic reports, charts, Mermaid diagrams, and executable runbooks. (Sprint 2)
---

# Report Slop (Sprint 2 — `05/01–11/01`)

Stub sẵn sàng cho Sprint 2. Bắt buộc gọi `style-router` trước và chỉ chạy khi `.anti-slop/routing_plan.json` có `status == "ROUTED"` (nếu `NEEDS_INPUT`/`DISAMBIGUATE` phải hỏi lại và gọi lại router; ưu tiên `prompt người dùng > layout > default`).
