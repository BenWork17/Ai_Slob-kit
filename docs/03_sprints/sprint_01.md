# Sprint 1 Chi Tiết (`T2 28/12/2026 – T2 04/01/2027`)

> **Số ngày làm việc:** **5 ngày đầy đủ** (`T2 28/12` làm bù cho `T6 01/01` nghỉ Tết Dương lịch)  
> **Output duy nhất:** **`slide-slop`** — **`.pptx` chính (`python-pptx` + Declarative ZonePlan)** + **`.html` phụ (cho cả 3 phong cách!)**  
> **Phân vai mới:** **`Nguyễn Văn Chương`** phụ trách **toàn bộ phần HTML cho cả 3 phong cách** (`jp-corporate`, `academic-defense`, `western-keynote` + `standard-clean`); style `consulting-mbb` đưa về backlog sau `v1.0`.  
> **Tài liệu liên quan:** [Master Schedule](../02_planning/master_schedule.md) · [Kế hoạch 5 người](../02_planning/team_plan.md) · [WBS](../02_planning/wbs.md) · [ADR 0001 — Zone Layout](../04_decisions/0001_declarative_zone_layout.md)

---

## 1. Sprint DoD
- [ ] Cài chạy trên cả **Claude Code · Codex · Antigravity** bằng `kit-factory/sync.py`.
- [ ] `route_request.py` pass **13/13** case trong `evals/router_cases.json` (3 style chính + các case mơ hồ).
- [ ] **4 file `.pptx`** (`jp-corporate`, `academic-defense`, `western-keynote` + `standard-clean` fallback) mở mượt trên PowerPoint / Google Slides (không vỡ dấu VN/JP, không tràn hộp chữ, 0 raw LaTeX).
- [ ] **4 file `.html` preview** do **Chương** dựng từ cùng `slide_spec.json` — đồng bộ bảng màu, typography và bố cục đúng 3 phong cách (+ fallback), mở trực tiếp trên trình duyệt không cần server.
- [ ] `check_slide_slop.py` bắt đủ **8/8 lỗi** trong `fixture_slop_slide.pptx`; `FIX` lưu `.bak`, giữ nguyên số liệu nguồn.
- [ ] **ZonePlan** báo cảnh báo `unrendered content` nếu slide có nội dung chưa được gán vào vùng.
- [ ] **Golden Pair** (`clean ≥ 90`, `slop < 55`) + **Mutation Test** (lệch 1 số / raw LaTeX → tụt **`≤ 59`**).

---

## 2. Phân Công Chi Tiết Sprint 1 (Theo Tên Thật)

| Thành viên | Phụ trách | Đầu việc cụ thể Sprint 1 | File được phép sửa |
|---|---|---|---|
| **Nguyễn Đình Huy** *(LEAD)* | Điều phối + **`standard-clean`** *(fallback)* | Repo/CODEOWNERS/docs · Thu phiếu & khóa schema · `route_request.py` (3 style + fallback) · `score_engine.py` v0.1 (`sha256`) · `pptx_adapter.py` (**ZonePlan Engine**) · `standard-clean` · Review/merge 5 PR & Demo | `.github/`, `schemas/`, `contracts/`, `core/`, `kit-factory/`, `scripts/pptx_adapter.py`, `styles/standard-clean.yaml`, `layouts/standard_clean.py`, `evals/run_evals.py` |
| **Nguyễn Bá Nam** | **`jp-corporate`** *(Doanh nghiệp Nhật)* | Phiếu `jp-corporate` · `jp-corporate.yaml` + `layouts/jp_corporate.py` (**ZonePlan**: bảng, rủi ro, nguồn/ngày, Appendix) · `check_slide_slop.py` & `fix_slide_inplace.py` (`.bak`) · Test bắt 8/8 lỗi & test chéo `academic-defense` | `skills/slide-slop/SKILL.md`, `styles/jp-corporate.yaml`, `layouts/jp_corporate.py`, `scripts/check_slide_slop.py`, `scripts/fix_slide_inplace.py` |
| **Lê Minh** | **`academic-defense`** *(Học thuật / Bảo vệ)* | Phiếu + `sample_source.md` & `sample_results.csv` · `render_math_png.py` (LaTeX → PNG 300 DPI) · `academic-defense.yaml` + `layouts/academic_defense.py` (**ZonePlan**: 2 cột math/trực giác, ≥ 20pt, Backup slide) · Check thật 4 `.pptx` & test chéo `western-keynote` | `styles/academic-defense.yaml`, `layouts/academic_defense.py`, `scripts/render_math_png.py`, `evals/slide-slop/sample_*` |
| **Phan Gia Bảo** | **`western-keynote`** *(Keynote / Pitch)* | Phiếu `western-keynote` · `western-keynote.yaml` + `layouts/western_keynote.py` (**ZonePlan**: 10/20/30, ≤ 25 từ, ≥ 30pt, `notes_slide`) · Xuất `speaker_notes.md` · Test `notes_slide` + test chéo HTML của **Chương** | `styles/western-keynote.yaml`, `layouts/western_keynote.py`, `evals/slide-slop/speaker_notes_sample.md` |
| **Nguyễn Văn Chương** | **HTML cho CẢ 3 PHONG CÁCH** + Fixture | Dựng **`html_adapter.py`** & **`templates/preview_base.html`** + **3 theme CSS/HTML riêng** khớp đúng **`jp-corporate`**, **`academic-defense`**, **`western-keynote`** *(+ fallback `standard-clean`)* từ `slide_spec.json` · Tạo **`fixture_slop_slide.pptx`** (8 lỗi) + `expected_findings.json` · Test cài `sync.py` 3 tool & test chéo `standard-clean` | `scripts/html_adapter.py`, `templates/`, `evals/slide-slop/fixture_slop_slide.pptx`, `evals/slide-slop/expected_findings.json`, `evals/router_cases.json` |

---

## 3. Đặc Tả 8 Lỗi Cài Sẵn Trong `fixture_slop_slide.pptx` (`Chương` tạo · `Nam` bắt)

| # | Mã lỗi | Tầng | Mô tả |
|---:|---|---|---|
| 1 | `SLIDE-FACT-01` | **Hard Gate** | Số liệu `92.4%` lệch với `sample_results.csv` (`88.7%`) |
| 2 | `SLIDE-MATH-02` | **Hard Gate** | Công thức để dạng raw LaTeX (`\sum_{i \in N_u} ...`) |
| 3 | `SLIDE-VIS-03` | Script | Shape nền dùng gradient tím–hồng (`<a:gradFill>`) |
| 4 | `SLIDE-FONT-04` | Script | Có đoạn body cỡ chữ `9.5pt` (dưới ngưỡng min của style) |
| 5 | `SLIDE-WORD-05` | Script | 1 slide nhồi 120+ từ (đoạn văn dài) |
| 6 | `SLIDE-COPY-06` | Script | Câu văn mẫu AI + 4 emoji trên tiêu đề |
| 7 | `SLIDE-CITE-07` | Script | Slide có bảng/số liệu nhưng thiếu dòng nguồn/ngày |
| 8 | `SLIDE-OVER-08` | Script | 1 textbox tràn mép phải/dưới slide |

## 4. Kịch Bản Demo Chung `T2 04/01` (20 Phút)
- **`00–03'` (Huy):** Tổng quan `Style Router → slide_spec.json → PPTX + HTML` + ZonePlan Engine.
- **`03–06'` (Huy):** Demo `style-router` (prompt rõ + prompt mơ hồ → Disambiguation Gate).
- **`06–12'` (Nam, Minh, Bảo):** Mở song song **3 file `.pptx` thật** từ cùng `sample_source.md` (`jp-corporate`, `academic-defense`, `western-keynote`).
- **`12–16'` (Chương):** Mở song song **3 bản `.html` preview** do `html_adapter.py` sinh tự động từ đúng `slide_spec.json` đó.
- **`16–20'` (Nam + Huy):** Chạy `FIX` live trên `fixture_slop_slide.pptx` (bắt **8/8 lỗi**, lưu `.bak`, **Mutation Test** tụt `≤ 59`) & chốt 3 feedback sang **Sprint 2 (`report-slop`)**.

*(Nhắc lại quy tắc Daily Note: luôn ghi mô tả task sau mã ticket, VD: `[x] [S1-01] Dựng cấu trúc source; [S1-02] Chuẩn hóa docs & khóa schema`.)*
