# Kế Hoạch 5 Người — Mô Hình `1 Sprint / 1 Output · 3 Phong Cách Chính + 1 HTML Adapter + 1 LEAD`

> **Chu kỳ Sprint (cố định):** **Thứ 3 → Thứ 2 tuần sau**  
> • **Sprint 1:** `T2 28/12 – T2 04/01` *(đủ 5 ngày làm việc — `T2 28/12` làm bù cho `T6 01/01` nghỉ Tết Dương lịch)*  
> • **Sprint 2:** `T3 05/01 – T2 11/01` · **Sprint 3:** `T3 12/01 – T2 18/01` · **Sprint 4:** `T3 19/01 – T2 25/01` · **Sprint 5:** `T3 26/01 – T2 01/02`  
> **Cập nhật phân vai:** **Nguyễn Văn Chương** chuyển từ style `consulting-mbb` (đưa về backlog sau `v1.0`) sang **phụ trách HTML / Trực quan / Preview / FE cho CẢ 3 PHONG CÁCH** xuyên suốt 5 Sprint!  
> **Liên quan:** [Master Schedule](./master_schedule.md) · [WBS](./wbs.md) · [Sprint 1 chi tiết](../03_sprints/sprint_01.md) · [Router & Kiến trúc](../01_architecture/router_and_skills.md)

---

## 1. Ma Trận Phân Vai Xuyên Suốt 5 Sprint

| Thành viên | Vai trò cố định | **S1 · `28/12–04/01`**<br>Slide (`.pptx` + `.html`) | **S2 · `05/01–11/01`**<br>Báo cáo & Chart | **S3 · `12/01–18/01`**<br>File Text | **S4 · `19/01–25/01`**<br>Code & PR | **S5 · `26/01–01/02`**<br>Code FE / UI |
|---|---|---|---|---|---|---|
| **Nguyễn Đình Huy** *(LEAD)* | Điều phối + Router + Core + **chuẩn mặc định** | `route_request`, `score_engine`, **`pptx_adapter`** (ZonePlan) + **`standard-clean`** | `fact_grounder`, `score_engine` + **`standard-report`** | `anti-slop` + **`vn-tech-direct`** | `fix_guard` + **`standard-pr`** | `evals/` tổng + **`product-clean`** |
| **Nguyễn Bá Nam** *(M1)* | **Phong cách Nhật (`jp-*`)** | **`jp-corporate`** (PPTX + YAML + `check_slide_slop` / `FIX`) | **`jp-horensou`** | **`jp-keigo-business`** | **`jp-enterprise-strict`** | **`jp-dense-portal`** |
| **Lê Minh** *(M2)* | **Phong cách Học thuật (`academic-*`)** | **`academic-defense`** (PPTX + YAML + `render_math_png`) | **`academic-vn`** | **`academic-paper`** | **`academic-reproducible`** | **`academic-clean`** |
| **Phan Gia Bảo** *(M4)* | **Phong cách Keynote / Âu–Mỹ (`western-*`)** | **`western-keynote`** (PPTX + YAML + `speaker_notes.md`) | **`visual-brief`** | **`en-plain-crisp`** | **`junior-clean`** | **`western-editorial`** |
| **Nguyễn Văn Chương** *(M3)* | **HTML / Preview / Trực quan / FE** *(làm cho cả 3 phong cách!)* | **`html_adapter.py`** + `preview_base.html` cho **cả 3 style** (`jp`, `academic`, `western` + `standard`) + **`fixture_slop_slide.pptx`** | **`report.html`** + template chart SVG/HTML cho **cả 3 style** | **`text_diff.html`** (so sánh Trước/Sau cả 3 style) | **`audit_report.html`** (báo cáo PR trực quan + dùng thử 30') | **Chủ trì Frontend `frontend-slop`** (build & verify **cả 3 style** trên Desktop/Mobile) |

---

## 2. Nhịp Cố Định Mỗi Sprint

- **Ngày 1 (`T2 28/12` ở S1; `T3` ở S2–S5):** 3 bạn style (`Nam`, `Minh`, `Bảo`) nộp I/O mẫu + Define *Slop* & *Feature* riêng; **Chương** chốt wireframe/template HTML cho cả 3 style; **Huy** khóa schema & bắt đầu làm.
- **Ngày 2–3 (`T3–T4` ở S1; `T4–T5` ở S2–S5):** **LÀM** song song trên nhánh riêng (dùng **ZonePlan** — [ADR 0001](../04_decisions/0001_declarative_zone_layout.md)).
- **Ngày 4 (`T5 31/12` ở S1; `T6` ở S2–S5):** **TEST** chéo vòng tròn (`Nam → Minh → Bảo → Chương → Huy → Nam`) + mở **Draft PR**.
- **Ngày 5 (`T2` tuần sau):** **MERGE & DEMO CHUNG** (sáng merge + dry-run; chiều demo đủ 3 style chính + fallback trên cả **`.pptx`** lẫn **`.html`**!).

## 3. Quy Tắc Daily Note (Theo Review Team)
- Luôn ghi **mô tả ngắn sau mã ticket**, không chỉ ghi `[S1-01] ; [S1-02]`:
  - Đúng: `Hôm nay làm: [x] [S1-01] Dựng cấu trúc source; [S1-02] Chuẩn hóa docs & khóa schema`
