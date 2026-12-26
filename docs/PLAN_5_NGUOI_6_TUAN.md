# Kế Hoạch 5 Người — Mô Hình `1 Tuần / 1 Output · Cả 5 Người Cùng Làm (Mỗi Người 1 Phong Cách)`

> **Ngày cập nhật:** `26/12/2026`  
> **Chu kỳ Sprint (cố định):** **Thứ 3 → Thứ 2 tuần sau** *(không tính theo T2–T6!)*  
> • **Sprint 1:** `T2 28/12 – T2 04/01` *(**đủ 5 ngày làm việc** — `T2 28/12` làm bù cho `T6 01/01` nghỉ Tết Dương lịch!)*  
> • **Sprint 2:** `T3 05/01 – T2 11/01` · **Sprint 3:** `T3 12/01 – T2 18/01` · **Sprint 4:** `T3 19/01 – T2 25/01` · **Sprint 5:** `T3 26/01 – T2 01/02` *(khớp Demo tổng `01/02`, bàn giao `02/02`, đánh giá `03/02`!)*  
> **Nguyên tắc vàng:** **Mỗi Sprint CẢ 5 NGƯỜI chỉ tập trung vào đúng 1 output** — **mỗi người giữ cố định 1 làn phong cách xuyên suốt 5 Sprint** (`Bạn/LEAD` kiêm điều phối, Style Router, Core & merge/demo).  
> **Thứ tự demo (đẩy Code & FE xuống cuối):** **Slide (`.pptx`) → Báo cáo & Chart → File Text → Code & PR → Code FE / UI**.

---

## 1. Ma Trận 5 × 5 (5 Sprint `T3 → T2` × 5 Người / Phong Cách)

| Thành viên *(điền tên thật)* | Làn phong cách cố định | **Sprint 1 · `28/12–04/01`**<br>Slide (`.pptx` + `.html`) | **Sprint 2 · `05/01–11/01`**<br>Báo cáo & Biểu đồ | **Sprint 3 · `12/01–18/01`**<br>File Text | **Sprint 4 · `19/01–25/01`**<br>Code & PR | **Sprint 5 · `26/01–01/02`**<br>Code FE / UI |
|---|---|---|---|---|---|---|
| **LEAD (Bạn)** | **Điều phối + Chuẩn mặc định (`standard-*`)** | `route_request` + `core/` + **`standard-clean`** *(fallback)* | `fact_grounder` + `score_engine` + **`standard-report`** | `anti-slop` + validator + **`vn-tech-direct`** | `fix_guard` + dùng thử 30' + **`standard-pr`** | `evals/` tổng + đóng gói `v1.0` + **`product-clean`** |
| **M1** | **Kiểu Nhật (`jp-*`)** | **`jp-corporate`** *(Ringi/Ho-Ren-So/Appendix)* | **`jp-horensou`** *(Kết luận → Rủi ro → Hành động)* | **`jp-keigo-business`** *(Keigo / Taigen-dome + VN–JP)* | **`jp-enterprise-strict`** *(Type chặt, log, tài liệu hóa rõ)* | **`jp-dense-portal`** *(Bảng dày kẻ lưới chuẩn, dễ tra cứu)* |
| **M2** | **Học thuật / Kỹ thuật (`academic-*`)** | **`academic-defense`** *(Beamer/LaTeX PNG/Backup)* | **`academic-vn`** *(Mục lục chương, chart tách trục)* | **`academic-paper`** *(Khách quan, trích dẫn nguồn rõ)* | **`academic-reproducible`** *(Seed, log thật, không bịa metric)* | **`academic-clean`** *(Nền trắng chữ đen, zero AI note)* |
| **M3** | **Tư vấn / Thực thi (`consulting-*` / `biz-*`)** | **`consulting-mbb`** *(Action Title/MECE/Citation)* | **`western-exec`** *(Exec Summary ≤ 1 trang)* | **`biz-direct`** *(Ngắn gọn, định lượng, email/proposal)* | **`oss-minimal`** *(Diff tối thiểu, PR checklist gọn)* | **`b2b-dashboard`** *(Data-first, bộ lọc & phân trang rõ)* |
| **M4** | **Tối giản Âu–Mỹ (`western-*`)** | **`western-keynote`** *(10-20-30, ≤ 25 từ, ≥ 30pt)* | **`visual-brief`** *(Ít chữ, ưu tiên biểu đồ/sơ đồ)* | **`en-plain-crisp`** *(Câu chủ động, cấm từ sáo EN)* | **`junior-clean`** *(Gọn, vừa đủ, không comment thừa)* | **`western-editorial`** *(Chữ lớn, thoáng, 1 màu nhấn)* |

> [!NOTE]
> Vì **LEAD (Bạn)** còn gánh thêm phần điều phối (`style-router`, `sync.py`, `score_engine`, merge PR), **phong cách của LEAD (`standard-*`) giữ vai trò bản chuẩn nhẹ/fallback mặc định** để tổng tải ngang bằng `M1–M4`.

---

## 2. Nhịp Cố Định Mỗi Sprint (`Thứ 3 → Thứ 2`)

- **Sprint 1 (`đủ 5 ngày làm việc` — `T2 28/12` làm bù cho `T6 01/01` nghỉ lễ):**
  - **T2 `28/12` *(ngày làm bù)*:** Cả 5 người nộp **Input/Output mẫu + Define Slop & Feature riêng của phong cách mình** cho Slide + LEAD khóa schema & dựng repo/stub → chiều bắt đầu làm.
  - **T3 `29/12` – T4 `30/12`:** **LÀM** — cả 5 người cùng làm Slide (mỗi người 1 nhánh riêng cho 1 style + script dùng chung).
  - **T5 `31/12`:** **TEST** — test chéo vòng tròn (`M1 → M2 → M3 → M4 → LEAD → M1`) + sửa lỗi + mở **Draft PR** trước kỳ nghỉ.
  - *(T6 `01/01` nghỉ Tết Dương lịch)*
  - **T2 `04/01`:** **MERGE & DEMO CHUNG** Sprint 1 — sáng merge sớm + dry-run 12 phút; chiều demo đủ **5 phong cách Slide `.pptx`** trên cùng 1 nội dung gốc!
- **Sprint 2–5 (`5 ngày làm việc: T3 → T2`):**
  - **T3:** Cả 5 người nộp I/O mẫu + Define Slop & Feature cho phong cách mình (trên output Sprint đó) → LEAD khóa schema.
  - **T4–T5:** **LÀM** song song 5 phong cách + script kiểm tra.
  - **T6:** **TEST** chéo vòng tròn + sửa lỗi + mở **Draft PR**.
  - **T2 tuần sau:** **MERGE & DEMO CHUNG** output Sprint đó trên cả **Claude Code / Codex / Antigravity**.
- **Kết thúc:** **Demo Tổng `T2 01/02`**, bàn giao **`T3 02/02`**, đánh giá thành viên **`T4 03/02`**.

---

## 3. Lịch Chi Tiết Sprint 1 (`T2 28/12 – T2 04/01` · **5 Ngày Đầy Đủ** · Cả 5 Người Làm **SLIDE `.pptx`!**)

- **Mục tiêu duy nhất Sprint 1:** **1 nội dung gốc (`sample_source.md`)** → qua **`style-router`** → xuất ra **5 file `.pptx` khác hẳn phong cách** *(mở thật bằng PowerPoint / Google Slides, kèm `.html` preview phụ)* + **`FIX` 1 file `fixture_slop_slide.pptx` (8 lỗi)** + **Slop Score 3 tầng**.
- **Hạng mục hỗ trợ dùng chung cho `slide-slop`:**
  - `LEAD`: repo + `slide_spec.schema.json` + **`route_request.py`** + **`sync.py` tối thiểu** (copy sang 3 tool) + `score_engine.py` v0.1 (`Hard Gate ≤ 59` + Script Checks).
  - `M1`: giữ **`pptx_adapter` khung base** (cả nhóm dùng chung để gắn layout style mình vào) + `jp-corporate`.
  - `M2`: tạo **`sample_source.md`** chung (số liệu + 1 công thức LaTeX + 1 chart) + test LaTeX → PNG 300 DPI + `academic-defense`.
  - `M3`: tạo **`fixture_slop_slide.pptx`** (8 lỗi) + **`router_cases.json`** (15–20 case rõ & mơ hồ) + `consulting-mbb`.
  - `M4`: giữ **`html_adapter` preview phụ** + `western-keynote`.

### Bảng từng ngày Sprint 1 (`T2 28/12` làm bù → `T2 04/01` Demo)

| Ngày | **LEAD (`standard-clean` + Điều phối)** | **M1 (`jp-corporate`)** | **M2 (`academic-defense`)** | **M3 (`consulting-mbb`)** | **M4 (`western-keynote`)** |
|---|---|---|---|---|---|
| **T2 `28/12`** *(làm bù T6)*<br>*Chốt I/O & Khởi động* | Thu 5 phiếu → khóa `slide_spec.json`, `style_registry.yaml`, 2 JSON mẫu; dựng repo + `sync.py` bản gọn & 5 nhánh | Nộp phiếu **`jp-corporate`** → dựng khung `pptx_adapter` base (16:9, font an toàn VN/JP) | Nộp phiếu **`academic-defense`** + **`sample_source.md`** chung → cài & test `matplotlib` | Nộp phiếu **`consulting-mbb`** → lập danh sách 8 lỗi cho **`fixture_slop_slide.pptx`** | Nộp phiếu **`western-keynote`** → dựng khung `html_adapter` preview base |
| **T3 `29/12`**<br>*LÀM (Phần 1)* | `validate_input.py` + **`route_request.py`** (5 style + Disambiguation Gate) | `jp-corporate.yaml` + layout PPTX Nhật (*bảng, rủi ro, nguồn, Appendix*) | `academic-defense.yaml` + script **LaTeX → PNG 300 DPI** | `consulting-mbb.yaml` + hoàn thành **`fixture_slop_slide.pptx`** (8 lỗi) | `western-keynote.yaml` + layout PPTX Keynote (*≤ 25 từ, font ≥ 30pt, `notes_slide`*) |
| **T4 `30/12`**<br>*LÀM (Phần 2)* | **`score_engine.py` v0.1** (Hard Gate `≤ 59` + Script Checks) + style `standard-clean` | **`check_slide_slop.py`** (`pptx_reader` + `html_reader` cơ bản) + `FIX` in-place (`.bak`) | Hoàn thiện layout PPTX Học thuật (*2 cột, math PNG, caption, backup slide*) | Hoàn thiện layout PPTX Tư vấn (*Action Title, MECE, chart, citation*) + **`router_cases.json` (15–20 case)** | Hoàn thiện **`html_adapter.py`** xuất preview 4–5 style + `speaker_notes.md` |
| **T5 `31/12`**<br>*TEST chéo & Draft PR* | Test Router (**≥ 90% pass**) + **Mutation Test** + test chéo `jp-corporate` (`M1`) + rà Draft PR trước nghỉ lễ | Test `check_slide_slop` bắt **8/8 lỗi** + chạy `FIX` (`.bak`) + test chéo `academic-defense` (`M2`) | Mở thật 5 `.pptx` (check dấu VN/JP & tràn chữ) + test chéo `consulting-mbb` (`M3`) | Chạy **Golden Pair** (`clean ≥ 90`, `slop < 55`) + test cài 3 tool + test chéo `western-keynote` (`M4`) | Test `html_adapter` + `notes_slide` + test chéo `standard-clean` (`LEAD`) |
| **T2 `04/01`**<br>*MERGE & DEMO* | **Sáng:** Merge 5 PR vào `main` + dry-run 12' + lưu bản dự phòng. **Chiều:** Demo Router + `standard-clean` | Demo **`jp-corporate.pptx`** + live **`FIX`** `fixture_slop_slide.pptx` (Slop Score Trước → Sau) | Demo **`academic-defense.pptx`** (math PNG + backup slide) | Demo **`consulting-mbb.pptx`** (Flip Test Action Title + citation) + ghi feedback sang Sprint 2 | Demo **`western-keynote.pptx`** (10/20/30 + `notes_slide`) + preview HTML |

> [!TIP]
> **Mẫu Phiếu Nộp Sáng T2 (`28/12`)** *(dùng lại cho ngày đầu mỗi Sprint 1–5!)*:
> `style_id` · `Người phụ trách` · `Ngôn ngữ & Đối tượng` · `Từ khóa Router (triggers)` · `Input mẫu` · `Output mẫu mong muốn` · `5–8 lỗi SLOP bắt buộc bắt` · `3–5 Feature RIÊNG của phong cách`.

---

## 4. Tiêu Chí Chốt Chung Cho Mỗi Sprint Demo

- [ ] **Đủ 5 file output** từ cùng 1 nội dung gốc — đặt cạnh nhau thấy rõ khác biệt phong cách.
- [ ] **Router** chọn đúng style ≥ 90% case mẫu và biết dừng hỏi lại khi prompt mơ hồ.
- [ ] **Chế độ `FIX`** bắt đủ lỗi trên file fixture, có backup `.bak`, và đạt **Golden Pair** (`clean ≥ 90`, `slop < 55`) + **Mutation Test** (lệch 1 dữ kiện → tụt `≤ 59`).
- [ ] **Cài chạy được trên cả 3 công cụ:** Claude Code, Codex, Antigravity.
- [ ] **Mở Draft PR từ cuối ngày TEST (`T5` ở S1, `T6` ở S2–S5)**, sáng **Thứ 2** merge xong sớm để kịp dry-run trước giờ demo.

---

## 5. Rủi Ro Chính & Cách Giảm Nhẹ

| Rủi ro | Mức độ | Cách phòng tránh |
|---|---|---|
| Tràn chữ VN/JP & lệch font trên `.pptx` | Cao | Khóa font phổ thông (`Arial`/`Noto Sans` & `Yu Gothic`/`Meiryo`), đặt `max_chars` + lề an toàn `10–15%`, mở thử ngay chiều T3 |
| Conflict khi 5 người cùng sửa `slide-slop/` | Cao | Mỗi người chỉ sửa file trong `styles/<style_id>.yaml`, `layouts/<style_id>.py` và `evals/<style_id>/`; file chung (`slide_spec.json`, `pptx_adapter` base) khóa từ sáng T2 |
| `LEAD` vừa làm điều phối vừa làm `style #5` bị nặng | Trung bình | Giữ `standard-*` cực gọn (chỉ làm bản chuẩn tối thiểu/fallback cho Router) |
| Chế độ `FIX` làm mất số liệu/ý gốc | Cao | Luôn tạo backup `.bak` (tuần 1) → nâng lên `fix_guard.py` + `Preserve Invariants` tự động (tuần 2) |
