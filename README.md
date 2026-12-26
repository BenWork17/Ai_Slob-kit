# anti-slop-kit

Bộ **Skill + Script kiểm chứng nội bộ** giúp **chống (`GUARD`)** và **sửa an toàn (`FIX`)** AI Slop trên cả 5 loại đầu ra, chạy đồng nhất trên **Claude Code · Codex · Antigravity**.

**Thứ tự phát triển (1 Sprint = 1 Output, cả 5 người cùng làm — mỗi người 1 style):**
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
- [WBS tổng thể](docs/WBS_ANTI_SLOP_KIT.md)
- [Kiến trúc Style Router & Skills](docs/ARCHITECTURE_ROUTER_AND_SKILLS.md)
- [Kế hoạch 5 người (ma trận 5×5, chu kỳ T3 → T2)](docs/PLAN_5_NGUOI_6_TUAN.md)
- [Sprint 1 chi tiết — `slide-slop` (PPTX chính + HTML phụ)](docs/SPRINT_1_DETAIL.md)
- [Trang mẫu trực quan Trước / Sau (`anti_slop_kit_showcase.html`)](docs/anti_slop_kit_showcase.html)
