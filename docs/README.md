# Tài Liệu Dự Án — `anti-slop-kit` (`Ai_Slob-kit`)

> **Quy ước đặt tên tài liệu:** Tất cả thư mục và file dưới `docs/` dùng `lower_snake_case`, đánh số theo nhóm để dễ đọc và mở rộng lâu dài.

## Mục lục

- **01 — Kiến trúc (`01_architecture/`)**
  - [Style Router & Kiến trúc Skill](./01_architecture/router_and_skills.md)
  - [Thuật ngữ dùng chung (`glossary.md`)](./01_architecture/glossary.md)
- **02 — Kế hoạch tổng thể (`02_planning/`)**
  - [Master Schedule — Output giả định từng Sprint (`master_schedule.md`)](./02_planning/master_schedule.md)
  - [WBS tổng thể (`wbs.md`)](./02_planning/wbs.md)
  - [Kế hoạch 5 người — 3 Style + HTML Adapter (`team_plan.md`)](./02_planning/team_plan.md)
- **03 — Sprint (`03_sprints/`)**
  - [Sprint 1 — `slide-slop` (PPTX chính + HTML phụ)](./03_sprints/sprint_01.md)
- **04 — Quyết định kiến trúc (`04_decisions/`)**
  - [ADR 0001 — Declarative Zone-Based Layout cho `pptx_adapter.py`](./04_decisions/0001_declarative_zone_layout.md)
- **05 — Trực quan hóa (`05_showcase/`)**
  - [Trang mẫu Trước / Sau (`showcase.html`)](./05_showcase/showcase.html)

---

## Quy tắc viết Daily Note

Khi ghi Daily Note / overview task, **luôn kèm mô tả ngắn nội dung công việc** sau mã ticket, **không chỉ ghi mã ký hiệu rời rạc**:

- **Hạn chế:**
  > `Hôm nay làm: [x] [S1-01] ; [S1-02]`
- **Nên viết:**
  > `Hôm nay làm: [x] [S1-01] Dựng cấu trúc source repo & sync.py; [S1-02] Triển khai docs & khóa schema slide_spec.json`
