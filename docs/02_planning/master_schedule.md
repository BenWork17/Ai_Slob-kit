# Master Schedule — Lộ Trình & Output Giả Định Các Sprint (`anti-slop-kit`)

> **Mục đích:** Bức tranh tổng thể **từ Sprint 1 → Bàn giao (`28/12/2026 – 03/02/2027`)**, cho thấy **mỗi Sprint kết thúc sẽ cầm trên tay những file output giả định cụ thể nào**, đạt chỉ số gì, và ai giao phần nào.  
> **Chu kỳ Sprint:** **Thứ 3 → Thứ 2 tuần sau** *(riêng Sprint 1 bắt đầu `T2 28/12` làm bù cho `T6 01/01` nghỉ Tết Dương lịch → cả 5 Sprint đều đủ 5 ngày làm việc).*  
> **Phân vai mới (3 style chính + 1 HTML Adapter + 1 LEAD):**  
> • **Nguyễn Đình Huy (`LEAD`):** Điều phối, `style-router`, `core/`, `pptx_adapter.py` (ZonePlan), `standard-clean` (fallback), merge & demo  
> • **Nguyễn Bá Nam:** Làn **Doanh nghiệp Nhật (`jp-*`)**  
> • **Lê Minh:** Làn **Học thuật / Kỹ thuật (`academic-*`)**  
> • **Phan Gia Bảo:** Làn **Tối giản Âu–Mỹ / Keynote (`western-*`)**  
> • **Nguyễn Văn Chương:** Làn **HTML / Trực quan / Preview / FE** *(làm phần HTML cho **cả 3 phong cách** xuyên suốt 5 Sprint!)*  
> **Liên quan:** [WBS](./wbs.md) · [Kế hoạch 5 người](./team_plan.md) · [Sprint 1](../03_sprints/sprint_01.md) · [Kiến trúc](../01_architecture/router_and_skills.md)

---

## 1. Timeline Tổng Thể (Sơ Đồ Mốc Demo)

```mermaid
flowchart LR
    S1["S1: 28/12 - 04/01<br/>slide-slop (PPTX + HTML)<br/>Demo: T2 04/01"] --> S2["S2: 05/01 - 11/01<br/>report-slop (Report + Chart)<br/>Demo: T2 11/01"]
    S2 --> S3["S3: 12/01 - 18/01<br/>text-slop (Text VN/EN/JP)<br/>Demo: T2 18/01"]
    S3 --> S4["S4: 19/01 - 25/01<br/>code-slop (Code + PR)<br/>Demo: T2 25/01"]
    S4 --> S5["S5: 26/01 - 01/02<br/>frontend-slop (Web UI)<br/>Demo tổng: T2 01/02"]
    S5 --> END["02/02: Bàn giao<br/>03/02: Đánh giá"]
```

---

## 2. Output Giả Định Chi Tiết Theo Từng Sprint

> **Cách đọc bảng:** Cột **Output giả định** mô tả đúng những file/kết quả mà nhóm sẽ mở chiếu trực tiếp trong buổi Demo sáng/chiều **Thứ 2** cuối mỗi Sprint.

### Sprint 1 — `slide-slop` (`T2 28/12 – T2 04/01` · Demo `T2 04/01`)
- **Phiên bản:** `v0.1` · **Đầu vào giả định:** `sample_source.md` + `sample_results.csv` + `fixture_slop_slide.pptx` (8 lỗi).
- **Output giả định cầm trên tay:**
  - **`.pptx` chính (4 bộ):**
    - `jp_corporate_demo.pptx` *(Nam — bảng chi tiết, rủi ro, nguồn/ngày, Appendix)*
    - `academic_defense_demo.pptx` *(Minh — 2 cột công thức PNG 300 DPI + trực giác, ≥ 20pt, Backup slide)*
    - `western_keynote_demo.pptx` *(Bảo — ≤ 25 từ/slide, ≥ 30pt, tương phản cao + `notes_slide`)*
    - `standard_clean_demo.pptx` *(Huy — fallback mặc định)*
  - **`.html` preview phụ (Chương — đủ cho cả 3 style + fallback!):**
    - `jp_corporate_preview.html`, `academic_defense_preview.html`, `western_keynote_preview.html` + `speaker_notes.md`
  - **Kết quả `FIX` & Kiểm chứng:**
    - `fixture_slop_slide_fixed.pptx` (có `.bak`), `slop_findings.json` (bắt **8/8 lỗi**), `score_report.json` kèm `target_sha256`
    - **Chỉ số mục tiêu:** Router `≥ 12/13` case pass · Golden Pair (`slop < 55`, `clean ≥ 90`) · Mutation Test tụt `≤ 59` · `unrendered content` warning hoạt động đúng.

---

### Sprint 2 — `report-slop` (`T3 05/01 – T2 11/01` · Demo `T2 11/01`)
- **Phiên bản:** `v0.2` · **Đầu vào giả định:** `sample_report_slop.md` (cài lỗi lệch OS ảnh vs chữ, số bịa, biểu đồ chồng chữ lệch scale) + `evidence_dir/` (CSV/log/ảnh).
- **Output giả định cầm trên tay:**
  - **Báo cáo sạch 3 phong cách:**
    - `report_jp_horensou.md` *(Nam — Kết luận → Hiện trạng → Rủi ro → Hành động)*
    - `report_academic_vn.md` *(Minh — Mục lục chương chuẩn, bảng `Đạt/Lệch/Thiếu căn cứ`, dẫn chứng file:dòng)*
    - `report_visual_brief.md` *(Bảo — Ngắn gọn, ưu tiên chart/sơ đồ)*
  - **Bản HTML trực quan + Biểu đồ sạch (Chương):**
    - `report_jp_horensou.html`, `report_academic_vn.html`, `report_visual_brief.html` (render sơ đồ Mermaid + tách 2 khung chart riêng theo đơn vị)
  - **Runbook & Kiểm chứng:**
    - `runbook.md` (chuẩn 2 làn CLI vs Portal Click + Verify/Rollback), `report_audit.json`, `figure_checks.json`
    - **Nâng cấp Slide từ S1:** thêm `thumbnail.py` (LibreOffice PDF → ảnh lưới thumbnail nếu máy có cài)
    - **Chỉ số mục tiêu:** Bắt **100%** số bịa & link ảo · **0** tự bịa bù khi thiếu log (gắn `UNVERIFIED`) · Slop Score `≤ 45 → ≥ 92`.

---

### Sprint 3 — `text-slop` (`T3 12/01 – T2 18/01` · Demo `T2 18/01`)
- **Phiên bản:** `v0.3` · **Đầu vào giả định:** `README_slop.md`, `email_vn_slop.txt`, `proposal_vn_jp_slop.md` (cố tình lệch ngày `15/01` vs `18/01` và số tiền `450,000` vs `420,000`).
- **Output giả định cầm trên tay:**
  - **Bản text sạch 3 phong cách (+ fallback `vn-tech-direct` của Huy):**
    - `clean_proposal_jp.md` *(Nam — `jp-keigo-business`: Keigo / Taigen-dome, khớp `glossary_vn_en_jp.yaml`)*
    - `clean_academic_paper.md` *(Minh — `academic-paper`: khách quan, trích dẫn rõ)*
    - `clean_en_readme.md` *(Bảo — `en-plain-crisp`: câu chủ động, bỏ `delve/tapestry/leverage`)*
  - **Trang so sánh Trước/Sau HTML (Chương):**
    - `text_diff_preview.html` (highlight cụm từ AI bị bắt + hiển thị 3 style song song)
  - **Kiểm chứng:**
    - `text_slop_report.json`, `cross_lang_audit.json`, `invariants_check.json`
    - **Chỉ số mục tiêu:** **100%** giữ nguyên số liệu, ngày tháng, tiền tệ, tên riêng, phủ định · bắt được 2 lỗi lệch VN–JP · Slop Score `≤ 40 → ≥ 90`.

---

### Sprint 4 — `code-slop` (`T3 19/01 – T2 25/01` · Demo `T2 25/01` + Dùng thử 30 phút)
- **Phiên bản:** `v0.4` · **Đầu vào giả định:** Repo mẫu cài sẵn **10 lỗi** (lộ secret/API key, comment giáo trình thừa, biến chết, mock giả, bug escape CSV, file rác, PR description sáo rỗng) + **1 đồng nghiệp dùng thử 30 phút**.
- **Output giả định cầm trên tay:**
  - **Bộ quy tắc Code & PR 3 phong cách (+ `standard-pr` của Huy):**
    - `jp_enterprise_strict` *(Nam — type chặt, log an toàn, doc rõ)*
    - `academic_reproducible` *(Minh — seed, log thực nghiệm thật, không hardcode metric)*
    - `junior_clean` *(Bảo — gọn, vừa đủ, không comment thừa, không over-engineer)*
  - **Trang Audit HTML & PR sẵn sàng copy (Chương):**
    - `audit_report.html` (phân mức `CRITICAL/WARNING/POLISH`, dẫn chứng `file:dòng`, rollback hint) + `pr_description.md` (trích output test thật)
  - **Bằng chứng dùng thử 30 phút:** `user_trial_notes.md` + `fix_guard.py` (Allowlist/Denylist + `audit.jsonl`)
  - **Chỉ số mục tiêu:** Bắt **≥ 9/10** lỗi cài sẵn · Test/build pass **100%** sau sửa · **0** sửa ngoài Allowlist · **0** secret leak.

---

### Sprint 5 — `frontend-slop` (`T3 26/01 – T2 01/02` · Demo Tổng `T2 01/02`)
- **Phiên bản:** `v1.0` · **Đầu vào giả định:** 1 màn hình Dashboard *slop* (gradient tím, glow, 3 màu nút khác nhau, thiếu pagination, vỡ scroll ngang `390×844`, note AI thừa).
- **Output giả định cầm trên tay:**
  - **3+1 giao diện sạch theo style (Chương phối hợp dựng & kiểm trực quan cho cả 3 style!):**
    - `jp_dense_portal/` *(Nam — bảng dày kẻ lưới chuẩn, độ tương phản cao)*
    - `academic_clean/` *(Minh — nền trắng chữ đen, zero AI note/badge thừa)*
    - `western_editorial/` *(Bảo — chữ lớn, thoáng, 1 màu nhấn)*
    - `product_clean/` *(Huy — SaaS chuẩn mặc định)*
  - **Tổng hợp Demo cuối khóa (`01/02`):**
    - `ui_slop_report.json` + ảnh chụp Desktop (`1440×900`) & Mobile (`390×844`)
    - **1 bộ dự án mẫu duy nhất** chạy qua `anti-slop` (đủ cả **Slide `.pptx`/`.html` + Báo cáo + README/Email + Code/PR + Frontend**) trên **Claude Code · Codex · Antigravity**
    - **Chỉ số mục tiêu:** **0** gradient cấm · **0** vỡ scroll ngang mobile · đủ `loading/empty/error` + pagination · Slop Score `≤ 35 → ≥ 92`.

---

## 3. Cột Mốc Bàn Giao Cuối Khóa

| Ngày | Mốc | Đầu ra bàn giao |
|---|---|---|
| **T2 `01/02/2027`** | **Demo Tổng** | Trình chiếu đủ 5 output × 3 style chính (+ fallback) trên 3 công cụ AI |
| **T3 `02/02/2027`** | **Bàn giao** | Repo `Ai_Slob-kit` tag **`v1.0.0`**, `README.md` cài ≤ 5 phút, `evals/run_evals.py` pass 100%, `docs/` đầy đủ |
| **T4 `03/02/2027`** | **Đánh giá** | Tổng kết đóng góp từng thành viên theo ticket & PR trên nhánh `main` |

> **Backlog sau `v1.0` (chưa ép vào 5 Sprint):** style `consulting-mbb` (Tư vấn McKinsey/BCG), `html2pptx` (Chromium đo bounding box), OMML (công thức PowerPoint sửa trực tiếp), Figma/Canva API.
