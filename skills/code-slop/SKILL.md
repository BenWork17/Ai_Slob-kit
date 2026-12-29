---
name: code-slop
description: Prevent (GUARD) and fix (FIX) AI slop in backend code diffs, comments, dead code, secrets, and PR descriptions. (Sprint 4)
---

# Code Slop (Sprint 4 — `19/01–25/01`)

Stub sẵn sàng cho Sprint 4. Bắt buộc gọi `style-router` trước và chỉ chạy khi `.anti-slop/routing_plan.json` có `status == "ROUTED"` (nếu `NEEDS_INPUT`/`DISAMBIGUATE` phải hỏi lại và gọi lại router; ưu tiên `prompt người dùng > layout > default`).
