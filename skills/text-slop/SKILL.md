---
name: text-slop
description: Prevent (GUARD) and fix (FIX) AI slop in Markdown, README, emails, proposals, and multilingual VN/EN/JP documents while preserving facts. (Sprint 3)
---

# Text Slop (Sprint 3 — `12/01–18/01`)

Stub sẵn sàng cho Sprint 3. Bắt buộc gọi `style-router` trước và chỉ chạy khi `.anti-slop/routing_plan.json` có `status == "ROUTED"` (nếu `NEEDS_INPUT`/`DISAMBIGUATE` phải hỏi lại và gọi lại router; ưu tiên `prompt người dùng > layout > default`).
