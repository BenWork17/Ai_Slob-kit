# WBS — Bộ Kit Chống & Sửa AI Slop (`anti-slop-kit`)

> **Phạm vi:** Kép (`GUARD` + `FIX`) — vừa **chống từ đầu**, vừa **sửa an toàn** output đã có sẵn.  
> **Thứ tự ưu tiên (đẩy Code & FE xuống cuối):** **1. Slide → 2. Báo cáo & Biểu đồ → 3. File Text → 4. Code & PR → 5. Code FE / UI**  
> **Chu kỳ Sprint (`Thứ 3 → Thứ 2`):** **S1** (`28/12–04/01`, `T2 28/12` làm bù `T6 01/01`) · **S2** (`05/01–11/01`) · **S3** (`12/01–18/01`) · **S4** (`19/01–25/01`) · **S5** (`26/01–01/02`) · Bàn giao `02/02`, đánh giá `03/02`.  
> **Liên quan:** [Master Schedule](./master_schedule.md) · [Kế hoạch 5 người](./team_plan.md) · [Sprint 1](../03_sprints/sprint_01.md) · [Router & Kiến trúc](../01_architecture/router_and_skills.md)

---

## 1. Vai Trò Thành Viên (Đã Điều Chỉnh)

| Mã | Thành viên | Vai trò cố định *(mỗi Sprint 1 output, cả 5 người cùng làm)* |
|---|---|---|
| **LEAD** | **Nguyễn Đình Huy** | Điều phối (`style-router`, `core/`, `kit-factory`, `pptx_adapter` ZonePlan, merge) + **`standard-*` / `product-clean`** *(fallback)* |
| **M1** | **Nguyễn Bá Nam** | **Kiểu Nhật (`jp-*`)**: `jp-corporate` → `jp-horensou` → `jp-keigo-business` → `jp-enterprise-strict` → `jp-dense-portal` |
| **M2** | **Lê Minh** | **Học thuật (`academic-*`)**: `academic-defense` → `academic-vn` → `academic-paper` → `academic-reproducible` → `academic-clean` |
| **M3** | **Nguyễn Văn Chương** | **HTML / Preview / Trực quan / FE** cho **cả 3 phong cách** (`html_adapter` → `report.html` → `text_diff.html` → `audit_report.html` → `frontend-slop`) |
| **M4** | **Phan Gia Bảo** | **Tối giản Âu–Mỹ (`western-*`)**: `western-keynote` → `visual-brief` → `en-plain-crisp` → `junior-clean` → `western-editorial` |

*(Ghi chú: style `consulting-mbb` đã đưa về **backlog sau `v1.0`**.)*

---

## 2. Cây WBS Tổng Quan

```text
1.0 QUẢN TRỊ, KIẾN TRÚC LÕI & BỘ ĐIỀU HƯỚNG (LEAD - Huy)
├── 1.1 Kit Factory & Đồng bộ 3 công cụ (Claude Code / Codex / Antigravity)
├── 1.2 Input Contract & Validator chuẩn hóa
├── 1.3 Style Router (bộ điều hướng 3 style chính + fallback)
├── 1.4 Core Engine (score_engine 3 tầng + sha256, fact_grounder, fix_guard)
└── 1.5 Master Orchestrator (anti-slop)

2.0 OUTPUT 1 — SLIDE (slide-slop · PPTX chính + HTML phụ)  [Demo S1 · T2 04/01]
├── 2.1 Hợp đồng slide_spec.json + SKILL.md + Input Schema
├── 2.2 Declarative Zone Engine (pptx_adapter.py) — LEAD (Huy)
├── 2.3 HTML Adapter cho CẢ 3 phong cách (+ standard) — Chương
├── 2.4 3 Style Packs PPTX (jp-corporate: Nam / academic-defense: Minh / western-keynote: Bảo) + fallback (Huy)
└── 2.5 Check/FIX in-place (Nam), Math PNG (Minh), Fixture 8 lỗi (Chương), Speaker notes (Bảo)

3.0 OUTPUT 2 — BÁO CÁO & BIỂU ĐỒ (report-slop)             [Demo S2 · T2 11/01]
4.0 OUTPUT 3 — FILE TEXT (text-slop)                       [Demo S3 · T2 18/01]
5.0 OUTPUT 4 — CODE & PR (code-slop)                       [Demo S4 · T2 25/01]
6.0 OUTPUT 5 — CODE FE / UI (frontend-slop)                [Demo S5 · T2 01/02]
7.0 KIỂM THỬ TỔNG HỢP, DÙNG THỬ & BÀN GIAO                 [01/02 – 03/02]
```

---

## 3. Đầu Ra Trọng Tâm & Tiêu Chí Hoàn Thành (DoD) Theo Sprint

| WBS | Sprint | Mục tiêu chính | DoD bắt buộc |
|---|---|---|---|
| **1.0** | S1–S5 | Repo chuẩn, `sync.py` 3 tool, `route_request.py`, `score_engine.py` 3 tầng (`sha256`), `validate_kits.py` | CI pass; Router `≥ 90%`; Mutation Test tụt `≤ 59` |
| **2.0** | **S1 (`28/12–04/01`)** | `slide-slop` (`.pptx` chính + `.html` cả 3 phong cách) — **ZonePlan** ([ADR 0001](../04_decisions/0001_declarative_zone_layout.md)) | **4 `.pptx` + 4 `.html`** (3 style chính + fallback) mở mượt VN/JP; bắt **8/8 lỗi** fixture; cảnh báo `unrendered content`; Golden Pair đạt |
| **3.0** | **S2 (`05/01–11/01`)** | `report-slop` + `report.html` (Chương) + `check_figure.py` + `verify_runbook.py` | Bắt 100% số bịa/link ảo; tách chart lỗi; có `runbook.md` |
| **4.0** | **S3 (`12/01–18/01`)** | `text-slop` + `text_diff.html` (Chương) + `cross_lang_audit.py` + Preserve Invariants | Khử văn mẫu VN/EN/JP, giữ nguyên 100% số/ngày/tiền/tên riêng |
| **5.0** | **S4 (`19/01–25/01`)** | `code-slop` + `audit_report.html` (Chương) + repo mẫu 10 lỗi + dùng thử 30 phút | Bắt ≥ 9/10 lỗi, test pass 100%, không vượt Allowlist |
| **6.0** | **S5 (`26/01–01/02`)** | `frontend-slop` (Chương chủ trì 3+1 style UI) + kiểm tra trực quan Desktop/Mobile | Đủ token, pagination, `loading/empty/error`, không vỡ `390×844` |
| **7.0** | `01/02–03/02` | `run_evals.py` tổng + Demo cuối khóa (`01/02`) + bàn giao (`02/02`) | Chạy trực tiếp trên cả Claude Code, Codex, Antigravity |

## 4. Phạm Vi KHÔNG Làm / Backlog Sau `v1.0`
- Đưa **`consulting-mbb`** vào backlog sau `v1.0` (chỉ làm khi có thêm nhân lực/thời gian).
- Không gọi trực tiếp Figma API / Canva API.
- Không tự `git push --force` hoặc tự merge vào `main`.
- Không tự viết compiler XML/OOXML thủ công (Slide dùng `python-pptx`; LibreOffice PDF check & OMML đẩy sang S2).
- Không sửa ngầm hàng loạt khi chưa hiển thị diff hoặc chưa qua `@Người làm duyệt`.
