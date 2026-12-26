# Sprint 1 Chi Tiết (`T2 28/12/2026 – T2 04/01/2027`)

> **Số ngày làm việc:** **5 ngày đầy đủ** (`T2 28/12` làm bù cho `T6 01/01` nghỉ Tết Dương lịch)  
> **Thứ tự ngày:** `T2 28/12` → `T3 29/12` → `T4 30/12` → `T5 31/12` → *(nghỉ `T6 01/01`)* → `T2 04/01`  
> **Output duy nhất của Sprint 1:** **`slide-slop`** — **`.pptx` chính (`python-pptx`) + `.html` preview phụ**  
> **Mô hình:** **Cả 5 người cùng làm Slide — mỗi người 1 phong cách**, dùng chung **`slide_spec.json`**.  
> **Tài liệu gốc:** [PLAN_5_NGUOI_6_TUAN.md](./PLAN_5_NGUOI_6_TUAN.md) · [WBS_ANTI_SLOP_KIT.md](./WBS_ANTI_SLOP_KIT.md) · [ARCHITECTURE_ROUTER_AND_SKILLS.md](./ARCHITECTURE_ROUTER_AND_SKILLS.md)

---

## 1. Mục Tiêu & Tiêu Chí Hoàn Thành Sprint 1 (Sprint DoD)

**Sprint Goal:** Đưa 1 nội dung gốc (`sample_source.md` + `sample_results.csv`) qua **`style-router`** để xuất ra **5 file `.pptx` khác hẳn phong cách** (mở thật bằng PowerPoint / Google Slides, kèm preview `.html`), đồng thời chạy **`FIX` in-place** trên file lỗi **`fixture_slop_slide.pptx`** (8 lỗi) và chấm **`Slop Score`** khách quan.

**Sprint DoD (bắt buộc đạt trước Demo `T2 04/01`):**
- [ ] Cài đặt được skill sang cả **3 công cụ** (**Claude Code · Codex · Antigravity**) bằng 1 lệnh `sync.py`.
- [ ] **`route_request.py`** pass **≥ 15/16 case** (tốt nhất **18/20**) trong `evals/router_cases.json` (gồm cả case mơ hồ phải dừng hỏi lại).
- [ ] **5 file `.pptx`** từ cùng `sample_source.md` mở mượt trên PowerPoint / Google Slides: **không vỡ dấu VN/JP, không tràn hộp chữ, 0 raw LaTeX**.
- [ ] **`check_slide_slop.py`** bắt đủ **8/8 lỗi** trong `fixture_slop_slide.pptx`; chế độ **`FIX`** lưu `.bak`, sửa xong không làm sai số liệu nguồn.
- [ ] **Golden Pair** đạt (`clean ≥ 90`, `slop < 55`) + **Mutation Test** (sửa lệch 1 con số / chèn 1 raw LaTeX → điểm tụt **`≤ 59` / `BLOCKED`**).
- [ ] Đã merge sạch **5 PR** vào nhánh `main` và lưu sẵn **1 bộ `.pptx` dự phòng** trước giờ demo.

---

## 2. Danh Sách Ticket Sẵn Sàng Đưa Lên Jira (`S1-01` → `S1-18`)

### Nhóm `LEAD` (Bạn) — Nhánh: `feat/s1-core-lead`

| Mã | Ticket | Phụ thuộc | Hạn xong | File được phép sửa | DoD |
|---|---|---|---|---|---|
| **S1-01** | Khởi tạo repo `anti-slop-kit`, khóa nhánh `main` (PR-only) & **`sync.py` bản gọn** | — | `T2 28/12` (15:00) | `README.md`, `.gitignore`, `kit-factory/sync.py` | Chạy `python kit-factory/sync.py --scope project` chép skill sang `.claude/`, `.codex/`, `.agents/`; chạy lặp không trùng |
| **S1-02** | **Interface Freeze:** chốt `request.schema.json`, `slide_spec.schema.json`, `slop_findings.schema.json`, `style_registry.yaml` | Thu 5 phiếu T2 | `T2 28/12` (17:00) | `schemas/*.json`, `contracts/style_registry.yaml`, `contracts/global_anti_slop.yaml` | Đủ trường `mode`, `output_format`, `style_id`, `max_chars`, `severity`, `evidence`; cả nhóm pull về code không phải đổi tên key |
| **S1-03** | Viết `core/validate_input.py` + **`core/route_request.py`** + `skills/style-router/SKILL.md` | S1-02 | `T3 29/12` (17:00) | `core/validate_input.py`, `core/route_request.py`, `skills/style-router/SKILL.md` | Hỗ trợ 5 style; `confidence < 0.70` dừng hỏi Top 2–3 style; xuất `.anti-slop/routing_plan.json` rõ lý do chọn |
| **S1-04** | Viết **`core/score_engine.py` v0.1** (Hard Gate `≤ 59` + Script Checks có `category_cap`) + style **`standard-clean`** | S1-02 | `T4 30/12` (16:00) | `core/score_engine.py`, `skills/slide-slop/styles/standard-clean.yaml`, `layouts/standard_clean.py` | Chấm ra `READY / ACCEPTABLE / NEEDS FIX / BLOCKED`; đạt **Mutation Test** |
| **S1-05** | Test Router, Mutation Test, rà Draft PR, merge `main` & tổng duyệt Demo | All | `T5 31/12` → `T2 04/01` | `main` (chỉ merge PR) | Dry-run mượt 1 lượt 15–20 phút trước giờ demo `T2 04/01` |

---

### Nhóm `M1` — Phong cách Nhật (`jp-corporate`) — Nhánh: `feat/s1-jp-m1`

| Mã | Ticket | Phụ thuộc | Hạn xong | File được phép sửa | DoD |
|---|---|---|---|---|---|
| **S1-06** | Nộp phiếu T2 **`jp-corporate`** + dựng **`pptx_adapter.py` khung base** (16:9, helper vẽ header/footer/table/chart/font an toàn VN–JP) | S1-02 | `T2 28/12` (17:00) | `skills/slide-slop/SKILL.md`, `scripts/pptx_adapter.py` | Cả 4 thành viên khác gọi được `pptx_adapter` để gắn layout riêng mà không sửa file base |
| **S1-07** | Tạo **`jp-corporate.yaml`** + layout PPTX Nhật (*bảng chi tiết, rủi ro, nguồn/ngày, Appendix*) | S1-06 | `T3 29/12` (17:00) | `styles/jp-corporate.yaml`, `layouts/jp_corporate.py`, `evals/jp_corporate/` | Mở PowerPoint/Google Slides đúng chất *Ringi/Ho-Ren-So*, không vỡ chữ Nhật/Việt |
| **S1-08** | Viết **`check_slide_slop.py`** (`pptx_reader` sâu + `html_reader` cơ bản) + **`FIX` in-place (`.bak`)** | S1-02, S1-12 | `T4 30/12` (17:00) | `scripts/check_slide_slop.py`, `scripts/fix_slide_inplace.py` | Bắt đủ **8/8 lỗi** trên `fixture_slop_slide.pptx`; `FIX` tạo `.bak`, sửa xong `0` raw LaTeX, khớp `sample_results.csv` |

---

### Nhóm `M2` — Phong cách Học thuật (`academic-defense`) — Nhánh: `feat/s1-academic-m2`

| Mã | Ticket | Phụ thuộc | Hạn xong | File được phép sửa | DoD |
|---|---|---|---|---|---|
| **S1-09** | Nộp phiếu T2 **`academic-defense`** + tạo **`sample_source.md`** & **`sample_results.csv`** dùng chung | — | `T2 28/12` (12:00) | `skills/slide-slop/evals/sample_source.md`, `evals/sample_results.csv` | Có đủ: 4–5 ý chính, bảng 3 mô hình có số liệu thật, **1 công thức LaTeX**, 1 đoạn kết luận & ghi chú nguồn |
| **S1-10** | Script render **LaTeX → PNG 300 DPI** (bằng `matplotlib` mathtext, không cần cài TeX full) | S1-09 | `T3 29/12` (12:00) | `scripts/render_math_png.py` | Xuất ảnh trong suốt sắc nét cho mọi công thức trong `sample_source.md`; không cắt mất dấu mũ/chỉ số dưới |
| **S1-11** | Tạo **`academic-defense.yaml`** + layout PPTX Học thuật (*nền sáng, body ≥ 20pt, 2 cột công thức ↔ trực giác, caption + Backup slide*) | S1-06, S1-10 | `T4 30/12` (16:00) | `styles/academic-defense.yaml`, `layouts/academic_defense.py`, `evals/academic_defense/` | Mở thật không tràn chữ, có ít nhất 1 slide Appendix/Backup sau slide cảm ơn |

---

### Nhóm `M3` — Phong cách Tư vấn (`consulting-mbb`) — Nhánh: `feat/s1-mbb-m3`

| Mã | Ticket | Phụ thuộc | Hạn xong | File được phép sửa | DoD |
|---|---|---|---|---|---|
| **S1-12** | Nộp phiếu T2 **`consulting-mbb`** + tạo **`fixture_slop_slide.pptx`** (cài đúng **8 lỗi** ở mục 3) + `expected_findings.json` | S1-09 | `T3 29/12` (15:00) | `evals/fixture_slop_slide.pptx`, `evals/expected_findings.json` | Đủ 8 lỗi thật, mở kiểm tra bằng PowerPoint thấy rõ từng lỗi |
| **S1-13** | Tạo **`consulting-mbb.yaml`** + layout PPTX Tư vấn (*Action Title câu kết luận, MECE 2–3 cột, chart có callout, citation ở đáy mọi chart*) | S1-06 | `T4 30/12` (15:00) | `styles/consulting-mbb.yaml`, `layouts/consulting_mbb.py`, `evals/consulting_mbb/` | Đạt **Flip Test** (đọc riêng các tiêu đề từ đầu → cuối ra trọn câu chuyện) |
| **S1-14** | Tạo **`evals/router_cases.json`** (**16–20 case**: ≥ 3 case/style + 4–5 case mơ hồ) + test cài `sync.py` trên **3 tool** | S1-01, S1-02 | `T4 30/12` (17:00) | `evals/router_cases.json`, `evals/sync_check_note.md` | Có cả case tiếng Việt, tiếng Anh, tiếng Nhật & case gài bẫy từ khóa ngược nhau |

---

### Nhóm `M4` — Phong cách Keynote (`western-keynote`) — Nhánh: `feat/s1-keynote-m4`

| Mã | Ticket | Phụ thuộc | Hạn xong | File được phép sửa | DoD |
|---|---|---|---|---|---|
| **S1-15** | Nộp phiếu T2 **`western-keynote`** + dựng **`html_adapter.py`** khung base (preview 16:9 tự chứa 1 file) | S1-02 | `T2 28/12` (17:00) | `scripts/html_adapter.py`, `templates/preview_base.html` | Xuất được HTML preview từ `slide_spec.json` không cần internet |
| **S1-16** | Tạo **`western-keynote.yaml`** + layout PPTX Keynote (*1 ý/slide, ≤ 25 từ, font ≥ 30pt, tương phản cao, đẩy lời dẫn sang `notes_slide`*) | S1-06 | `T3 29/12` (17:00) | `styles/western-keynote.yaml`, `layouts/western_keynote.py`, `evals/western_keynote/` | Đạt chuẩn **10/20/30** tối thiểu về chữ (≥ 30pt) và ≤ 25 từ/slide; đủ `notes_slide` |
| **S1-17** | Nối `html_adapter.py` xuất preview **cả 5 style** + xuất file **`speaker_notes.md`** | S1-15, S1-16 | `T4 30/12` (17:00) | `scripts/html_adapter.py` | 1 lệnh sinh được file preview `.html` + `speaker_notes.md` sạch cho mọi style |

---

### Nhiệm vụ Chung — Ngày Test (`T5 31/12`) & Merge/Demo (`T2 04/01`)

| Mã | Ticket | Chủ trì | Hạn | DoD |
|---|---|---|---|---|
| **S1-18** | **Test chéo vòng tròn + Golden Pair + Mutation Test + Mở Draft PR (`ready-to-merge`)**:<br>• `M1` test **`academic-defense`** (`M2`)<br>• `M2` test **`consulting-mbb`** (`M3`) + mở kiểm tra thật cả **5 `.pptx`**<br>• `M3` test **`western-keynote`** (`M4`) + chạy Golden Pair<br>• `M4` test **`standard-clean`** (`LEAD`) + kiểm tra preview `.html`<br>• `LEAD` test **`jp-corporate`** (`M1`) + chạy Mutation Test + Router 16–20 case | Cả 5 người | `T5 31/12` (17:00) | Mọi lỗi `CRITICAL` đã sửa; 5 Draft PR gắn nhãn `ready-to-merge` trước khi nghỉ `01/01` |

---

## 3. Đặc Tả Đúng 8 Lỗi Cài Sẵn Trong `fixture_slop_slide.pptx` (`M3` tạo · `M1` bắt)

| # | Mã lỗi | Tầng | Mô tả lỗi cài vào file | Cách `check_slide_slop.py` bắt |
|---:|---|---|---|---|
| **1** | `SLIDE-FACT-01` | **Hard Gate** | Số liệu `92.4%` lệch với `sample_results.csv` (`88.7%`) | So khớp số phần trăm với CSV nguồn |
| **2** | `SLIDE-MATH-02` | **Hard Gate** | Công thức để dạng raw LaTeX (`\sum_{i \in N_u} \frac{1}{\sqrt{...}}`) | Regex ký hiệu LaTeX chưa render |
| **3** | `SLIDE-VIS-03` | Script | Shape nền dùng **gradient tím–hồng** (`<a:gradFill>`) | Đọc XML shape fill `<a:gradFill>` |
| **4** | `SLIDE-FONT-04` | Script | Có đoạn body đặt cỡ chữ **`9.5pt`** (nhỏ hơn ngưỡng min của style) | Đọc `run.font.size` từng textbox |
| **5** | `SLIDE-WORD-05` | Script | 1 slide nhồi **120+ từ** (đoạn văn dài) | Đếm tổng từ trong `text_frame` |
| **6** | `SLIDE-COPY-06` | Script | Chứa câu văn mẫu AI + **4 emoji** trên tiêu đề (*"Trong bối cảnh..."*, `🚀🔥✨`) | So khớp `global_anti_slop.yaml` + regex emoji |
| **7** | `SLIDE-CITE-07` | Script | Slide có bảng/số liệu nhưng **không có dòng nguồn citation / ngày** | Kiểm tra textbox footer/citation |
| **8** | `SLIDE-OVER-08` | Script | 1 textbox đặt tràn mép phải/dưới slide (hoặc quá `max_chars`) | So `shape.left + shape.width > prs.slide_width` |

---

## 4. Quy Ước Chia File (Tránh 100% Merge Conflict Khi 5 Người Cùng Làm Slide)

- **File chung (KHÓA từ `17:00 T2 28/12`, muốn sửa phải báo `LEAD`):**
  - `schemas/*.json`, `contracts/*.yaml`, `core/*.py`, `scripts/pptx_adapter.py` (base).
- **Vùng riêng từng người (sửa thoải mái trên nhánh riêng):**
  - `LEAD`: `core/`, `kit-factory/`, `styles/standard-clean.yaml`, `layouts/standard_clean.py`
  - `M1`: `styles/jp-corporate.yaml`, `layouts/jp_corporate.py`, `scripts/check_slide_slop.py`, `scripts/fix_slide_inplace.py`
  - `M2`: `styles/academic-defense.yaml`, `layouts/academic_defense.py`, `scripts/render_math_png.py`, `evals/sample_*`
  - `M3`: `styles/consulting-mbb.yaml`, `layouts/consulting_mbb.py`, `evals/fixture_slop_slide.pptx`, `evals/router_cases.json`
  - `M4`: `styles/western-keynote.yaml`, `layouts/western_keynote.py`, `scripts/html_adapter.py`, `templates/`

---

## 5. Kịch Bản Demo Chung `T2 04/01` (20 Phút)

| Thời gian | Phần trình bày | Người dẫn | Điều cần cho người xem thấy |
|---:|---|---|---|
| `00–03'` | Mở đầu: Bài toán & Kiến trúc `Router → slide_spec → PPTX/HTML` | **LEAD** | Giải thích ngắn 1 lõi – 2 adapter – chấm 3 tầng |
| `03–06'` | Demo **`style-router`**: prompt mơ hồ → hỏi chọn; prompt rõ → chọn đúng | **LEAD** | Hiện `.anti-slop/routing_plan.json` + tỷ lệ pass **≥ 15/16** |
| `06–14'` | Mở song song **5 file `.pptx` thật** từ cùng `sample_source.md` (1.5'/style):<br>`standard-clean` · `jp-corporate` · `academic-defense` · `consulting-mbb` · `western-keynote` | **Cả 5 người** (mỗi người nói style mình) | Khác hẳn bố cục, cỡ chữ, mật độ, LaTeX PNG, Action Title, `notes_slide`, backup slide |
| `14–18'` | Demo **`FIX` live** trên `fixture_slop_slide.pptx`: bắt **8/8 lỗi** → sửa in-place (`.bak`) → **Mutation Test** | **M1 + LEAD** | Điểm **Slop Score** nhảy thật (Trước `< 55` → Sau `≥ 90`); lệch 1 số bị khóa `≤ 59` |
| `18–20'` | Ghi 3 góp ý ưu tiên để mang sang **Sprint 2 (`Báo cáo & Biểu đồ`, `05/01–11/01`)** | **M3** *(thư ký)* | Chốt action items rõ ràng |

*(Backup phòng sự cố live: lưu sẵn thư mục `demo_backup/` chứa đủ 5 `.pptx`, 1 `fixture_fixed.pptx`, 5 `.html` và file log JSON kết quả chạy trước giờ họp.)*

---

## 6. Tin Nhắn Kick-Off Sáng `T2 28/12` (Copy Gửi Nhóm Ngay)

```text
[KICK-OFF SPRINT 1 — slide-slop (PPTX chính + HTML phụ)]
Thời gian: T2 28/12 (làm bù T6 01/01) -> Demo T2 04/01 (đủ 5 ngày làm việc)
Mục tiêu: Cả 5 người cùng làm Slide — 1 nội dung gốc ra 5 file .pptx khác hẳn phong cách + FIX file lỗi 8 mục.

Sáng T2 28/12 (trước 12:00) mỗi bạn nộp giúp mình Phiếu I/O & Define phong cách của mình:
- style_id (LEAD: standard-clean | M1: jp-corporate | M2: academic-defense | M3: consulting-mbb | M4: western-keynote)
- Ngôn ngữ & đối tượng đọc + 5 từ khóa triggers cho Router
- 1 input/output mẫu (phác thảo 16:9, cỡ chữ min, số từ max)
- 5–8 lỗi SLOP bắt buộc bắt + 3–5 Feature RIÊNG của style

Thư viện cần cài sẵn: pip install python-pptx matplotlib pyyaml jsonschema
Hạn mở Draft PR (ready-to-merge): 17:00 T5 31/12 (trước khi nghỉ Tết Dương lịch).
```
