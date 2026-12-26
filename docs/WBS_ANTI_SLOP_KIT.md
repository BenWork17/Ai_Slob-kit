# WBS — Bộ Kit Chống & Sửa AI Slop (`anti-slop-kit`)

> **Phiên bản:** `v0.3` (Cập nhật ngày `26/12/2026` — sau Sprint 0)  
> **Phạm vi:** **Kép (`GUARD` + `FIX`)** — vừa **chống từ đầu** khi AI tạo mới, vừa **sửa an toàn** output đã có sẵn.  
> **Thứ tự ưu tiên mới (chuyển Code & FE xuống cuối):**  
> **1. Slide → 2. Báo cáo & Biểu đồ → 3. File Text → 4. Code & PR → 5. Code FE / UI**  
> **Lịch trình (chu kỳ `Thứ 3 → Thứ 2`):**  
> **S1** (`28/12–04/01`, `T2 28/12` làm bù cho `T6 01/01` nghỉ) · **S2** (`05/01–11/01`) · **S3** (`12/01–18/01`) · **S4** (`19/01–25/01`) · **S5** (`26/01–01/02`) — **mỗi Sprint demo 1 output**, tổng duyệt **T2 `01/02/2027`**, bàn giao **`02/02`**, đánh giá **`03/02`**.  
> **Tài liệu liên quan:** [ARCHITECTURE_ROUTER_AND_SKILLS.md](./ARCHITECTURE_ROUTER_AND_SKILLS.md) · [PLAN_5_NGUOI_6_TUAN.md](./PLAN_5_NGUOI_6_TUAN.md) · [anti_slop_kit_showcase.html](./anti_slop_kit_showcase.html)

---

## 1. Quy Ước Vai Trò Trong WBS

| Mã | Vai trò | Cách phối hợp xuyên suốt 5 tuần | Làn phong cách cố định *(mỗi tuần 1 output)* |
|---|---|---|---|
| **LEAD** | **Bạn (Điều phối & Kiến trúc lõi)** | Orchestrator, **Style Router**, Input Schema, `slop-core`, `kit-factory` (sync 3 tool), merge & demo | **Chuẩn mặc định nhẹ (`standard-*` / `product-clean`)** — fallback của Router |
| **M1** | Thành viên 1 | Cùng làm output của tuần đó (1 style + test chéo vòng tròn) | **Kiểu Nhật (`jp-*`)**: `jp-corporate` → `jp-horensou` → `jp-keigo-business` → `jp-enterprise-strict` → `jp-dense-portal` |
| **M2** | Thành viên 2 | Cùng làm output của tuần đó (1 style + test chéo vòng tròn) | **Học thuật / Kỹ thuật (`academic-*`)**: `academic-defense` → `academic-vn` → `academic-paper` → `academic-reproducible` → `academic-clean` |
| **M3** | Thành viên 3 | Cùng làm output của tuần đó (1 style + test chéo vòng tròn) | **Tư vấn / Thực thi (`consulting-*` / `biz-*`)**: `consulting-mbb` → `western-exec` → `biz-direct` → `oss-minimal` → `b2b-dashboard` |
| **M4** | Thành viên 4 | Cùng làm output của tuần đó (1 style + test chéo vòng tròn) | **Tối giản Âu–Mỹ (`western-*`)**: `western-keynote` → `visual-brief` → `en-plain-crisp` → `junior-clean` → `western-editorial` |

> [!NOTE]
> **Quy tắc vận hành 100% đồng bộ:** **1 tuần = 1 output duy nhất cho CẢ 5 NGƯỜI** — mỗi người làm đúng **1 phong cách** trong tuần đó, không ai nhảy cóc sang output của tuần khác. Xem lịch chi tiết từng ngày tại [PLAN_5_NGUOI_6_TUAN.md](./PLAN_5_NGUOI_6_TUAN.md).

---

## 2. Cây WBS Tổng Quan

```text
1.0 QUẢN TRỊ, KIẾN TRÚC LÕI & BỘ ĐIỀU HƯỚNG (LEAD)
├── 1.1 Kit Factory & Đồng bộ 3 công cụ (Claude Code / Codex / Antigravity)
├── 1.2 Input Contract & Validator chuẩn hóa
├── 1.3 Style Router (Bộ điều hướng phong cách trước khi gọi Skill)
├── 1.4 Core Engine (slop-core: scanner, fact-grounder, score-engine, fix-guard)
└── 1.5 Master Orchestrator (anti-slop)

2.0 OUTPUT 1 — SLIDE (slide-slop · PPTX chính + HTML phụ) [Demo S1 · T2 04/01]
├── 2.1 Hợp đồng trung gian slide_spec.json + SKILL.md + Input Schema
├── 2.2 Adapters xuất PPTX (python-pptx) & HTML + Parser kiểm tra kép (pptx/html)
├── 2.3 Đủ 5 Style Packs (standard / jp-corporate / academic-defense / consulting-mbb / western-keynote)
└── 2.4 Fixture slop (.pptx + .html), speaker_notes.md, In-place FIX & Demo Eval

3.0 OUTPUT 2 — BÁO CÁO & BIỂU ĐỒ (report-slop)         [Demo S2 · T2 11/01]
├── 3.1 Kiến trúc Skill & Input Schema riêng cho Báo cáo & Chart
├── 3.2 Script kiểm chứng dữ kiện (ảnh/CSV/link) & kiểm tra Biểu đồ/Mermaid
├── 3.3 Style Packs cho Báo cáo (5 phong cách của 5 người)
└── 3.4 Template HTML Report & Runbook (Runme) + Demo Eval

4.0 OUTPUT 3 — FILE TEXT (text-slop)                   [Demo S3 · T2 18/01]
├── 4.1 Kiến trúc Skill & Input Schema riêng cho Text
├── 4.2 Script bắt văn mẫu (VN/EN/JP), mật độ emoji & cross-check Glossary/số liệu
├── 4.3 Style Packs & Profiles (5 phong cách của 5 người)
└── 4.4 Bộ test Bảo toàn dữ kiện (Preserve Invariants) + Demo Eval

5.0 OUTPUT 4 — CODE & PR (code-slop)                   [Demo S4 · T2 25/01]
├── 5.1 Kiến trúc Skill & Input Schema riêng cho Code Diff & PR
├── 5.2 Script quét tĩnh (secret, dead code, comment thừa, file rác, mock giả)
├── 5.3 Style Packs cho Code/PR (5 phong cách của 5 người)
└── 5.4 Cổng duyệt sửa + Chạy test hồi quy + PR Description & Demo Eval

6.0 OUTPUT 5 — CODE FE / UI (frontend-slop)            [Demo S5 · T2 01/02]
├── 6.1 Kiến trúc Skill & Input Schema riêng cho Frontend
├── 6.2 Script quét tĩnh CSS/Tailwind/JSX (token, gradient, SVG, pagination, mobile)
├── 6.3 Style Packs cho FE (5 phong cách của 5 người)
└── 6.4 Kiểm tra trực quan viewport (Desktop/Mobile) + Demo Eval

7.0 KIỂM THỬ TỔNG HỢP, DÙNG THỬ & BÀN GIAO                [01/02 – 03/02]
├── 7.1 Bộ Eval tự động toàn hệ thống (evals/run_evals.py)
├── 7.2 Dùng thử 30 phút với đồng nghiệp & tối ưu UX
├── 7.3 Tài liệu cài đặt, hướng dẫn sử dụng & security audit nội bộ
└── 7.4 Tổng duyệt & Demo cuối khóa (01/02), bàn giao (02/02)
```

---

## 3. Bảng WBS Chi Tiết (Deliverables · Chế độ · Tiêu chí nghiệm thu)

### 1.0 Quản Trị, Kiến Trúc Lõi & Bộ Điều Hướng (`LEAD`)

| WBS | Hạng mục công việc | Đầu ra cụ thể | Phụ thuộc | Sprint | Tiêu chí hoàn thành (DoD) |
|---|---|---|---|---|---|
| **1.1.1** | Khởi tạo repo & quy chuẩn nhánh `main` (PR-only) | Repo `anti-slop-kit`, `.gitignore`, CI lint | — | S1 | Push trực tiếp lên `main` bị chặn; CI chạy pass trên PR mẫu |
| **1.1.2** | `kit-factory/sync.py` đa công cụ | CLI cài 1 lệnh `--scope project\|global` | 1.1.1 | S1 | Cài chạy được trên **Claude Code, Codex, Antigravity**, chạy lặp không trùng, hỏi trước khi ghi đè |
| **1.1.3** | `kit-factory/validate_kits.py` | Script kiểm tra schema `SKILL.md`, JSON/YAML & quét bảo mật nội bộ | 1.2.1 | S2 | Bắt lỗi thiếu trường bắt buộc, đường dẫn sai, script chứa lệnh nguy hiểm |
| **1.2.1** | Định nghĩa Input Contract chung | `schemas/request.schema.json` + `schemas/style_pack.schema.json` | 1.1.1 | S1 | Validate đủ các trường: `output_type`, `mode`, `target`, `style_id`, `language`, `evidence`, `protected_rules` |
| **1.2.2** | Input Validator & Gate hỏi lại khi thiếu thông tin | `core/validate_input.py` | 1.2.1 | S1 | Thiếu trường bắt buộc trả lỗi rõ ràng + gợi ý điền, **không tự đoán bừa** |
| **1.3.1** | Đăng ký danh mục phong cách (`Style Registry`) | `contracts/style_registry.yaml` | 1.2.1 | S1 | Khai báo đủ từ khóa kích hoạt, ngôn ngữ, output hỗ trợ, mặc định fallback cho từng style |
| **1.3.2** | **Style Router** (bộ điều hướng trước khi gọi Skill) | `core/route_request.py` + `skills/style-router/SKILL.md` | 1.3.1 | S1 | Nhận input → xác định `output_type` + `mode` (`GUARD`/`FIX`) + `style_id`; nếu mơ hồ đề xuất Top 2–3 style để người dùng chọn |
| **1.4.1** | `core/slop_scanner.py` (khung plugin rule tĩnh) | Engine nạp rule JSON/YAML & xuất `slop_findings.json` | 1.2.1 | S1 | Hỗ trợ chuẩn vị trí (`file:dòng`, `slide #`, `CSS selector`) & 3 mức `CRITICAL/WARNING/POLISH` |
| **1.4.2** | `core/fact_grounder.py` (chống bịa dữ kiện) | Script đối chiếu đường dẫn, URL, số liệu, ngày tháng, tiền tệ | 1.4.1 | S2 | Trả đúng 3 trạng thái: `PASS / MISMATCH / UNVERIFIED` kèm trích dẫn nguồn thật |
| **1.4.3** | `core/score_engine.py` + `core/fix_guard.py` | Chấm **Slop Score 0–100 theo 3 tầng**: Hard Gate (`≤ 59` / `BLOCKED`) · Script Checks (~65 điểm, có `category_cap`) · Blind AI-Judge `0/1/2` (~35 điểm, bắt buộc dẫn chứng); kèm backup `.anti-slop/backup/` & kiểm tra `Preserve Invariants` | 1.4.1 | S1 *(bản gọn)* / S2 *(đầy đủ)* | Đạt Golden Pair Test (`clean ≥ 90`, `slop < 55`), Mutation Test (sửa lệch 1 số → tụt `≤ 59`), `FIX` luôn có backup + diff |
| **1.5.1** | Master Orchestrator (`anti-slop/SKILL.md`) | Skill cha điều phối **Router → Core → Skill con → Verify → Report** | 1.3.2, 1.4.3 | S2–S3 | Chạy xuyên suốt được 1 dự án chứa nhiều loại output mà dùng chung 1 bảng màu/từ điển |

---

### 2.0 Output 1 — Slide (`slide-slop` · **PPTX chính + HTML phụ**) — **Demo S1 (`T2 04/01`)**

| WBS | Hạng mục công việc | Phụ thuộc | Chủ trì | Sprint | Tiêu chí hoàn thành (DoD) |
|---|---|---|---|---|---|
| **2.1** | Chốt `slide_spec.json` (lõi trung gian) + `input_schema.json` + `SKILL.md` (`GUARD` & `FIX`) | 1.2.1 | LEAD + M1 | S1 | Ghi rõ input (`source_content` / file `.pptx`/`.html`, `mode`, `output_format: pptx\|html\|both`, `style_id`, `max_slides`, `duration_min`, `evidence_dir`) |
| **2.2** | **`pptx_adapter.py`** (`python-pptx`, đầu ra **chính**, layout cứng 16:9, LaTeX → PNG 300 DPI qua `matplotlib` mathtext) + `html_adapter.py` (phụ/preview) + **`check_slide_slop.py`** *(2 parser: `pptx_reader` + `html_reader`)* | 2.1, 1.4.1 | M1 + M4 | S1 | Đọc & bắt lỗi được trên cả **`.pptx`** lẫn `.html`: vượt số từ theo style, cỡ chữ min, **raw LaTeX**, gradient (`<a:gradFill>` / CSS), thiếu citation/notes, lệch số liệu CSV, cảnh báo tràn hộp chữ theo ước lượng ký tự |
| **2.3** | Đóng gói **5 Style Packs thực tế cho Slide** *(cả 5 người cùng làm 1 output!)*:<br>• `standard-clean` (LEAD — *bản chuẩn nhẹ / fallback của Router*)<br>• `jp-corporate` (M1 — *Nhật: Ringi/Ho-Ren-So, bảng/rủi ro/Appendix*)<br>• `academic-defense` (M2 — *Học thuật: Beamer/2 cột/LaTeX PNG/Backup*)<br>• `consulting-mbb` (M3 — *Tư vấn: Action Title + Flip Test + MECE + citation*)<br>• `western-keynote` (M4 — *Keynote: 10/20/30, ≤ 25 từ, font ≥ 30pt, notes*) | 1.3.1 | Cả 5 người (mỗi người 1 style) | S1 | **Cùng 1 `sample_source.md`** chạy qua Router → xuất ra **5 file `.pptx` khác hẳn nhau** (mở thật bằng PowerPoint / Google Slides) |
| **2.4** | **`fixture_slop_slide.pptx`** (chính, cài sẵn 8 lỗi) + bản `.html` đối chiếu + `FIX` in-place (chữ/số/font/màu/gradient/`notes_slide` + `.bak`) + Demo Eval | 2.2, 2.3 | M3 *(fixture)* + M1 *(FIX & demo)* | S1 | Demo `T2 04/01`: bắt đủ **8/8 lỗi** trên `.pptx`, sửa xong `0` raw LaTeX, khớp số liệu nguồn, Slop Score đạt Golden Pair (`slop < 55`, `clean ≥ 90`) |

> [!NOTE]
> **Hạng mục nâng cao của PPTX đẩy sang Tuần 2 (`S2`):** kiểm tra tràn chữ tự động bằng **LibreOffice headless → PDF → PNG** (tạm gắn `UNVERIFIED` cho phần render nếu máy chưa cài LibreOffice) và công thức **OMML** (sửa trực tiếp trong PowerPoint).

---

### 3.0 Output 2 — Báo Cáo & Biểu Đồ (`report-slop`) — **Demo S2 (`T2 11/01`)**

| WBS | Hạng mục công việc | Phụ thuộc | Chủ trì | Sprint | Tiêu chí hoàn thành (DoD) |
|---|---|---|---|---|---|
| **3.1** | Định nghĩa `input_schema.json` + `SKILL.md` chuẩn (`GUARD` & `FIX`) | 1.2.1 | M2 | S2 | Khai báo rõ `report_source`, `outline_or_spec`, `evidence_dir`, `style_id`, `chart_files`, `include_runbook` |
| **3.2** | `scripts/check_report_slop.py` + `scripts/check_figure.py` + `scripts/verify_runbook.py` | 1.4.2 | M2 | S2 | Bắt: link/path ảo, số lệch CSV/JSON, ảnh/chú thích lệch ngữ cảnh (đối chiếu metadata/nhãn), biểu đồ gộp 2 thang đo/thiếu đơn vị/chồng chữ, Mermaid lỗi cú pháp, lệnh runbook phá hoại |
| **3.3** | Đóng gói **3 Style Packs cho Báo cáo**:<br>• `academic-vn` (mục lục chương 1–5, trích dẫn nguồn)<br>• `jp-horensou` (kết luận trước, bảng so sánh rõ, tách việc đã xong/rủi ro)<br>• `western-exec` (Executive Summary 1 trang, bullet định lượng) | 1.3.1 | M2 *(chủ trì `academic`)*, M1 *(`jp`)*, M4 *(`exec`)* | S2 | Router tự chọn đúng style; báo cáo xuất ra gắn bảng `PASS / MISMATCH / UNVERIFIED` |
| **3.4** | Template `report.html` + `runbook.md` (chuẩn Runme 2 làn CLI/Portal) + bộ mẫu lỗi | 3.2, 3.3 | M2 | S2 | Demo S2 (`T2 11/01`): bắt đúng 100% số bịa & biểu đồ lỗi trong mẫu, không tự bịa bù khi thiếu log |

---

### 4.0 Output 3 — File Text (`text-slop`) — **Demo S3 (`T2 18/01`)**

| WBS | Hạng mục công việc | Phụ thuộc | Chủ trì | Sprint | Tiêu chí hoàn thành (DoD) |
|---|---|---|---|---|---|
| **4.1** | Định nghĩa `input_schema.json` + `SKILL.md` chuẩn (`GUARD` & `FIX`) | 1.2.1 | M3 | S3 | Hỗ trợ `.md`, `.txt`, đoạn văn thô; khai báo `profile` (`readme`/`email`/`proposal`/`weekly-report`), `language` (`vi`/`en`/`ja`), `glossary` |
| **4.2** | `scripts/check_text_slop.py` + `scripts/cross_lang_audit.py` | 1.4.2, 1.4.3 | M3 | S3 | Bắt mẫu câu AI (VN/EN/JP), mật độ emoji/bold, câu quá dài, lệch glossary; **kiểm tra khớp 100% số liệu, ngày, tiền tệ giữa các bản dịch** |
| **4.3** | Đóng gói **Style Packs & Profiles**:<br>• `vn-tech-direct` (ngắn gọn, giữ đúng thuật ngữ kỹ thuật)<br>• `en-plain-crisp` (câu chủ động, bỏ từ sáo *delve/tapestry/leverage*)<br>• `jp-keigo-business` (chuẩn Keigo cho Email/Proposal, *Taigen-dome* cho Tech Spec) | 1.3.1 | M3 *(chủ trì `vn-tech` & `en-plain`)*, M1 *(`jp-keigo`)* | S3 | Có ví dụ `README`, `Email VN`, `Proposal VN–JP` rõ sự khác biệt giữa 3 style |
| **4.4** | Bộ test **Preserve Invariants** + bộ mẫu *slop* cài sẵn 15 câu/lỗi | 4.2, 4.3 | M3 | S3 | Demo S3 (`T2 18/01`): sửa sạch giọng AI nhưng giữ nguyên **100% số tiền, ngày tháng, tên riêng, phủ định** |

---

### 5.0 Output 4 — Code & PR (`code-slop`) — **Demo S4 (`T2 25/01`)**

| WBS | Hạng mục công việc | Phụ thuộc | Chủ trì | Sprint | Tiêu chí hoàn thành (DoD) |
|---|---|---|---|---|---|
| **5.1** | Định nghĩa `input_schema.json` + `SKILL.md` chuẩn (`GUARD` & `FIX`) | 1.2.1 | M4 | S4 | Khai báo `git_diff` / `target_files`, `scope_policy`, `style_id`, `verify_cmd`, `ticket_context` |
| **5.2** | `scripts/check_code_slop.py` (tích hợp `scope_guard` + secret scan) | 1.4.1, 1.4.3 | M4 + LEAD | S4 | Bắt: lộ API key/secret, lệnh nguy hiểm (`git push --force`, `rm -rf`), comment giáo trình thừa, biến chết/file rác, `any`/hardcode mock, PR description rỗng bằng chứng |
| **5.3** | Đóng gói **3 Style Packs cho Code & PR**:<br>• `junior-clean` (gọn, vừa đủ, không over-engineer)<br>• `enterprise-strict` (type chặt, ADR khi refactor lớn, log an toàn)<br>• `oss-minimal` (diff tối thiểu, PR checklist súc tích) | 1.3.1 | M4 *(chủ trì)*, M2, M3 | S4 | PR description bắt buộc trích kết quả lệnh test thật (`exit_code = 0`), không tick khống |
| **5.4** | Cổng duyệt sửa + chạy lại test hồi quy + Repo mẫu 10 lỗi | 5.2, 5.3 | M4 + M1/M2/M3 | S4 | Demo S4 (`T2 25/01`): bắt ≥ 9/10 lỗi cài sẵn, sửa xong test pass 100%, không chạm file ngoài Allowlist |

---

### 6.0 Output 5 — Code FE / UI (`frontend-slop`) — **Demo S5 (`T2 01/02`)**

| WBS | Hạng mục công việc | Phụ thuộc | Chủ trì | Sprint | Tiêu chí hoàn thành (DoD) |
|---|---|---|---|---|---|
| **6.1** | Định nghĩa `input_schema.json` + `SKILL.md` chuẩn (`GUARD` & `FIX`) | 1.2.1 | M4 | S5 | Khai báo `frontend_path`, `stack` (HTML/CSS/Tailwind/React/Streamlit), `style_id`, `viewports` |
| **6.2** | `scripts/check_ui_slop.py` | 1.4.1, 1.4.3 | M4 + M2 | S5 | Bắt: màu ngoài token, `linear-gradient`/glow cấm, nút lệch style, SVG tự sinh lỗi, thiếu `loading/empty/error`, thiếu pagination cho danh sách dài, thiếu breakpoint mobile (`390×844` / `412×915`), microcopy AI thừa |
| **6.3** | Đóng gói **4 Style Packs cho FE**:<br>• `product-clean` (SaaS gọn gàng, token đồng bộ)<br>• `academic-clean` (nền trắng chữ đen, zero AI note/badge)<br>• `jp-dense-portal` (nhiều thông tin nhưng có lưới rõ, dễ tra cứu)<br>• `western-editorial` (typography mạnh, nhiều khoảng thở) | 1.3.1 | M4 + M1 + M2 + M3 | S5 | Cùng 1 màn hình Danh sách đơn hàng render ra đúng quy tắc của style được Router chọn |
| **6.4** | Chụp ảnh đối chiếu viewport (nếu có Playwright) + Bộ mẫu UI lỗi | 6.2, 6.3 | M4 + LEAD | S5 | Demo S5 (`T2 01/02`): so sánh trực quan Trước/Sau trên Desktop & Mobile, 0 vỡ scroll ngang, logic nút/state giữ nguyên |

---

### 7.0 Kiểm Thử Tổng Hợp, Dùng Thử & Bàn Giao (`01/02 – 03/02`)

| WBS | Hạng mục công việc | Chủ trì | Sprint | Tiêu chí hoàn thành (DoD) |
|---|---|---|---|---|
| **7.1** | `evals/run_evals.py` chạy tự động cả 5 output + Router test | LEAD + Cả nhóm | S3–S5 | 1 lệnh duy nhất chấm đủ: độ chính xác Router (%), lỗi bắt đúng (%), Slop Score Trước/Sau, 0 vi phạm `Preserve Invariants` |
| **7.2** | Mời 1–2 đồng nghiệp dùng thử 30 phút trên bài toán thật | LEAD + M3/M4 | S4–S5 | Ghi nhận log ma sát thực tế, sửa các câu hỏi disambiguation hoặc false-positive gây phiền |
| **7.3** | Hoàn thiện `README.md`, hướng dẫn thêm Style Pack mới trong 10 phút, rà soát bảo mật chuỗi cung ứng | LEAD + M1/M2 | S5 | 100% code nội bộ, không cài skill cộng đồng chưa kiểm duyệt; người mới cài chạy được trong ≤ 5 phút |
| **7.4** | Kịch bản Demo tổng `01/02`, bàn giao `02/02`, đánh giá `03/02` | Cả nhóm | Kết thúc | Demo chạy trực tiếp trên cả **Claude Code, Codex và Antigravity** (1 dự án chạy trọn 5 output + đổi style qua Router) |

---

## 4. Phạm Vi KHÔNG Làm (Để Bảo Vệ Tiến Độ 5 Tuần)

- Không gọi trực tiếp Figma API / Canva API để đọc/sửa thiết kế gốc.
- Không tự động `git push --force` hay tự merge vào nhánh `main`.
- Không tự viết bộ compiler XML/OOXML thủ công từ đầu cho `.pptx`/`.docx` (Slide dùng thư viện chuẩn **`python-pptx`** + layout cứng 16:9; không đẩy LibreOffice visual diff & công thức OMML vào MVP Tuần 1).
- Không nhồi thêm Quiz trắc nghiệm, video/animation, hoặc hệ thống Web Ops Portal riêng vào MVP `v1.0`.
- Không sửa ngầm hàng loạt khi chưa hiển thị diff hoặc chưa qua bước `@Người làm duyệt`.
