# anti-slop-kit

Bộ **Skill + Script kiểm chứng nội bộ** giúp **chống (`GUARD`)** và **sửa an toàn (`FIX`)** AI Slop trên cả 5 loại đầu ra, chạy đồng nhất trên **Claude Code · Codex · Antigravity**.

**Thứ tự phát triển (1 Sprint = 1 Output · 3 style chính + 1 HTML/FE + 1 LEAD):**
1. **Slide** (`slide-slop` — **`.pptx` chính** + `.html` phụ) — Sprint 1 (`28/12–04/01`)
2. **Báo cáo & Biểu đồ** (`report-slop`) — Sprint 2 (`05/01–11/01`)
3. **File Text** (`text-slop`) — Sprint 3 (`12/01–18/01`)
4. **Code & PR** (`code-slop`) — Sprint 4 (`19/01–25/01`)
5. **Code FE / UI** (`frontend-slop`) — Sprint 5 (`26/01–01/02`)

## Cài đặt nhanh
```bash
pip install -e .
python kit-factory/validate_kits.py
python kit-factory/sync.py --scope project --target <path-to-your-project>
```

## Chạy thử Bộ điều hướng phong cách (Style Router)
```bash
python core/route_request.py --output slide --mode GUARD --lang ja --hint "Khách hàng Nhật, Ho-Ren-So, bảng biểu"
```

## Kiểm thử nhanh
```bash
python evals/run_evals.py
```

## Tài liệu dự án (`docs/`)
- [Mục lục & quy tắc Daily Note](docs/README.md)
- [Kiến trúc Style Router & Skills](docs/01_architecture/router_and_skills.md) · [Glossary](docs/01_architecture/glossary.md)
- [Master Schedule — Output giả định từng Sprint](docs/02_planning/master_schedule.md)
- [WBS tổng thể](docs/02_planning/wbs.md) · [Kế hoạch 5 người (3 style + HTML Adapter)](docs/02_planning/team_plan.md)
- [Sprint 1 — `slide-slop` (PPTX chính + HTML phụ)](docs/03_sprints/sprint_01.md)
- [ADR 0001 — Declarative Zone-Based Layout](docs/04_decisions/0001_declarative_zone_layout.md)
- [Trang mẫu trực quan Trước / Sau (`showcase.html`)](docs/05_showcase/showcase.html)
