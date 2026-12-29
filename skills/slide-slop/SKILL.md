---
name: slide-slop
description: Prevent (GUARD) and fix (FIX) AI slop in presentations — PPTX primary (python-pptx) with HTML preview, Mermaid-primary diagram IR + native diagram compiler, mid-process clarification gate, anti-fabrication enforcement, and 5 distinct styles via style-router.
---

# Slide Slop (`pptx` chính + `html` phụ)

> Quy ước đường dẫn: các đường dẫn trong file này tính từ **repo root** (trừ khi ghi rõ `skill dir`).

## Load Scope (Progressive Disclosure)
- **Chỉ đọc khi chạy:** `.anti-slop/routing_plan.json`, `skills/slide-slop/references/base_rules.yaml`, `contracts/global_anti_slop.yaml`, **đúng 1 file** `skills/slide-slop/styles/<style_id>.yaml` được chọn, và layout/adapter tương ứng (`skills/slide-slop/layouts/<layout>.py`, `skills/slide-slop/scripts/*.py`).
- **Đọc khi input độ phức tạp cao / yêu cầu vẽ biểu đồ-sơ đồ / chạy `diagram_planner.py` hoặc `mermaid_adapter.py`:** `skills/slide-slop/references/diagram_chart_rules.yaml` và `skills/slide-slop/references/diagram_kits_customization.md`.
- **Đọc khi chuyển PDF slide sang HTML:** `skills/slide-slop/references/pdf_to_html_rules.md`. Dùng nhánh PDF bên dưới, không dùng trình FIX `.pptx` hay tự tạo lại sơ đồ từ ảnh PDF.
- **Đọc khi xuất `html` / `both`:** `skills/slide-slop/references/html_preview_rules.md` để chọn visual, chia vùng 16:9 và kiểm tra anti-slop trước khi render.
- **Đọc khi xuất số liệu, biểu đồ, bảng, trích dẫn hoặc chạy `check_anti_fabrication.py`:** `skills/slide-slop/references/anti_fabrication_rules.yaml`.
- **Đọc khi phát hiện điểm chưa rõ / có câu hỏi trong `clarifications.json`:** `skills/slide-slop/references/clarification_protocol.md`.
- **Chỉ đọc khi có yêu cầu brand/logo:** `skills/slide-slop/brands/<company>.yaml` hoặc `brand_kit_path` trong request/`slide_spec.json` (kèm `brand` block).
- **Chỉ đọc khi `style_id == jp-corporate`:** `skills/slide-slop/references/jp_corporate_rules.md` và đúng 1 file profile tương ứng loại slide trong `skills/slide-slop/references/jp_profiles/` (`proposal_ringi.md`, `progress_report.md`, `data_report.md`, `company_intro.md`, `incident_report.md`, `self_intro.md`).
- **Khi làm task Sprint 1 của M4 (Bảo):** đọc `skills/slide-slop/references/m4_western_keynote_sprint.md` để kiểm tra phạm vi S1-15 → S1-19, layout `ndr_*`/`corp_*` và cổng hỏi `surface_mode` sáng/tối.
- **Không đọc** `docs/`, `evals/`, `.anti-slop/research*`, hoặc các `skills/slide-slop/styles/*.yaml` khác trừ khi người dùng yêu cầu đổi style / chạy eval.

## Pre-flight Check
1. **Cổng `style-router` bắt buộc (ưu tiên `prompt người dùng > layout > default`):**
   - Đọc `.anti-slop/routing_plan.json`. Nếu chưa có file, hoặc `status != "ROUTED"` (`NEEDS_INPUT` / `DISAMBIGUATE`), hoặc người dùng vừa đổi yêu cầu/phong cách → **gọi `skills/style-router/SKILL.md` trước** (`core/route_request.py --validate`).
   - Khi router trả `NEEDS_INPUT` hoặc `DISAMBIGUATE` (`retry_required: true`), dừng hỏi người dùng rồi **gọi lại router** với thông tin đã bổ sung; không tự chọn phong cách thay người dùng.
2. Chỉ sau khi `status == "ROUTED"`: nạp `skills/slide-slop/references/base_rules.yaml` và đúng 1 `style_file` được chọn trong `skills/slide-slop/styles/`. Khi render, giữ đúng thứ tự ưu tiên cấu hình: **prompt người dùng / `spec` override > layout (`style_file`) > default**.
3. Kiểm tra output phiên trước (nếu có): `.anti-slop/diagram_plan.json`, `.anti-slop/clarifications.json`, `.anti-slop/anti_fab_report.json`.
4. **Hỏi nền khi set up brand/deck mới (bắt buộc nếu chưa có `surface_mode`):** hỏi rõ người dùng muốn **nền sáng (`light`)**, **nền tối (`dark`)**, hay **kết hợp (`mixed`: cover/closing tối, nội dung sáng)** — không tự đoán; ghi câu trả lời vào `surface_mode` trong `brand_kit.yaml` / `brand` block (hoặc dùng `/ask_question`). Nếu người dùng chưa yêu cầu đổi màu nền khi chạy `western-keynote` thuần, giữ mặc định nền tối `#0B0D10`.

## Input bắt buộc
- `mode`: `GUARD` (tạo mới từ `source_content` / `brief`) hoặc `FIX` (sửa `target_path` `.pptx`/`.html`).
- `source_content` / `brief` / `target_path`: nội dung nguồn để trích dữ liệu (tuyệt đối không tự thêm số ngoài nguồn). Có thể chứa block ` ```mermaid ` hoặc là file `.mmd` (kit chính Mermaid IR).
- `output_format`: mặc định `pptx` (tùy chọn `html` hoặc `both`).
- `evidence_dir`: tùy chọn (nếu có sẽ đối chiếu số liệu thật; không có gắn `UNVERIFIED`, cấm giả làm `VERIFIED`).
- `diagram_policy`: tùy chọn `auto` (mặc định: input điểm >= 45 tự xét vẽ biểu đồ/sơ đồ) | `off` | `force`.
- `requested_visual` / `want_chart`: tùy chọn khi người dùng yêu cầu rõ loại hình (vd `horizontal_bar`, `vertical_bar`, `timeline`, `pipeline`, `funnel`, `matrix_2x2`, `flywheel`, `pillars`, `table`).
- `brand` / `brand_kit_path`: tùy chọn (mở khóa `brands/<company>.yaml` cho slide doanh nghiệp có logo).
- `template_source` / `template_pptx` + `template_mode`: tùy chọn khi người dùng cung cấp file template mẫu (`.pptx`, `.potx`, `.pdf`, `.png`/`.jpg`) — chọn 1 trong 3 chế độ `exact` (giữ nguyên Slide Master / nền gốc) | `hybrid` *(mặc định: giữ khung nhận diện & vùng an toàn, dựng thân nội dung anti-slop)* | `tokens_only` (chỉ trích màu/font, không sao chép nền/logo bản quyền).
- `surface_mode`: tùy chọn `light` | `dark` | `mixed` | `auto` (khi set up brand/deck mới mà thiếu → **hỏi người dùng chọn nền sáng hay nền tối trước khi render**; giá trị `ask` trong template nghĩa là chưa hỏi).

## Workflow PDF → HTML
1. Nhận PDF cục bộ; ưu tiên ghép với `slide_spec.json` gốc nếu có. Chạy `python skills/slide-slop/html/pdf_to_html.py --pdf <file.pdf>` và thêm `--style <style-id>` khi người dùng đã chỉ định, hoặc `--hint` / `--audience` khi có brief.
2. Converter gọi router. Khi `DISAMBIGUATE` hoặc `NEEDS_INPUT`, dùng danh sách trong báo cáo để hỏi; không tự chọn fallback. Chỉ nạp style pack được router chọn và tôn trọng luật của chủ pack đó.
3. Đọc `.anti-slop/pdf-html/report.json` trước khi bàn giao. `structured_html` dùng luật HTML đã ánh xạ từ style pack; `source_page` giữ hình trang PDF khi cấu trúc hoặc nội dung chưa đủ căn cứ. Không dùng lại template gallery làm thiết kế slide đầu ra.

## Workflow `GUARD`
0. **Template Extraction Gate (bắt buộc khi người dùng đưa file mẫu `.pptx`/`.potx`/`.pdf`/ảnh):**
   - Chạy `extract_template.py` trước khi lập `slide_spec.json` để trích thật Slide Master, layout vai trò (`cover`/`divider`/`content`/`closing`), bảng màu, và vùng an toàn `safe_zones` (tránh AI tự vẽ lại bản na ná):
     ```powershell
     python skills/slide-slop/scripts/extract_template.py `
       --input <template_file> --mode <exact|hybrid|tokens_only> `
       --out-profile .anti-slop/template_profile.json
     ```
   - Nếu người dùng chưa nêu rõ mức giữ template → hỏi chọn `hybrid` (khuyên dùng), `exact`, hay `tokens_only`. Truyền `brand.template_profile` (hoặc dùng `--inject-spec`) vào `slide_spec.json`.
1. **Complexity & Diagram Gate (input độ phức tạp cao — kit chính Mermaid IR):**
   ```powershell
   python skills/slide-slop/scripts/diagram_planner.py `
     --input <source_file> --evidence <evidence_dir> `
     --out-plan .anti-slop/diagram_plan.json `
     --out-clarifications .anti-slop/clarifications.json
   ```
   - **Kit chính (`mermaid_adapter.py`):** nếu input có block ` ```mermaid ` / `.mmd` → parse trực tiếp bằng `parse_mermaid()` thành AST `MermaidDocument` (flowchart/graph, timeline, quadrantChart, xychart-beta; loại khác báo lỗi và hỏi). Nếu input chỉ là text/bảng → trích cấu trúc có kiểm chứng rồi xuất canonical `mermaid_source` vào `diagram_draft` + `mermaid_ir` trong `diagram_plan.json`.
   - Chấm điểm 7 tín hiệu theo `diagram_chart_rules.yaml` (`numbers`, `steps`, `categories`, `milestones`, `cycle`, `matrix`, `dense_text`; ngưỡng `min_score: 45`); block Mermaid hợp lệ được coi là yêu cầu trực quan hóa rõ ràng.
   - Nếu `suitable_for_diagram == true` → lấy `diagram_draft` (`diagram_flowchart`, `diagram_horizontal_bar`, `diagram_vertical_bar`, `diagram_timeline`, `diagram_pipeline`, `diagram_funnel`, `diagram_matrix`, `diagram_flywheel`, `diagram_pillars`, `diagram_table`) đưa vào `slide_spec.json` (có thể dùng `--inject-into <spec.json> --out-spec <spec_out.json>`).
   - Nếu không phù hợp → dùng `fallback_mode` (`hero_metric`, `statement/bullets`, `table`, `split_across_slides`) — không ép vẽ biểu đồ khi dữ liệu không hợp.
   - Màu `classDef`/`style`/`themeVariables` của Mermaid bị map sang palette brand/NDR (chặn tím gradient/x100 theo `diagram_kits_customization.md`).
2. **Mid-process Clarification Gate (báo lại khi chưa rõ):**
   - Đọc `.anti-slop/clarifications.json` (và trường `clarifications` trong `diagram_plan.json`).
   - Nếu có bất kỳ câu hỏi nào `blocking: true` → **DỪNG**, báo người dùng theo mẫu `CẦN XÁC NHẬN TRƯỚC KHI RENDER` trong `references/clarification_protocol.md`; **không tự đoán số/đơn vị/trục/quan hệ/nền**, không ghi đè `.pptx` chính thức.
   - Nếu chỉ có câu hỏi `blocking: false` (vd thiếu `evidence_dir` → gắn `UNVERIFIED`) → tiếp tục vẽ nhưng báo `LƯU Ý KIỂM CHỨNG` rõ ràng.
3. Lập **`slide_spec.json`** khớp `schemas/slide_spec.schema.json` (nếu có diagram thì kèm `diagram_provenance`/`evidence_state`/`source_citation`).
4. **Anti-Fabrication Gate (trước khi render):**
   ```powershell
   python skills/slide-slop/scripts/check_anti_fabrication.py `
     --spec .anti-slop/slide_spec.json --source <source_file> --evidence <evidence_dir> `
     --plan .anti-slop/diagram_plan.json --strict
   ```
   - Đọc `.anti-slop/anti_fab_report.json` và `.anti-slop/slop_findings.json`.
   - Có finding `hard_gate` (`SLIDE-FACT-01`, `SLIDE-FACT-10`, `SLIDE-FACT-14`, `SLIDE-FACT-15`, `SLIDE-FACT-16`, `SLIDE-DIAG-01`) → **BLOCKED**: sửa theo nguồn hoặc dừng hỏi người dùng; không được bỏ qua.
   - Không có `evidence_dir` → số liệu từ input phải gắn nhãn `UNVERIFIED`, không được ghi `VERIFIED`.
5. Gọi `skills/slide-slop/scripts/pptx_adapter.py` (chính) và `skills/slide-slop/html/html_adapter.py` (nếu yêu cầu preview). Layout `diagram_*` được render native bởi `skills/slide-slop/layouts/diagram_engine.py` (lưới 4pt/8pt, nối 0-gap, ARC mượt cho flywheel, tương phản >= 4.5:1, 0 gradient).
6. Chạy `skills/slide-slop/scripts/check_slide_slop.py` + `core/score_engine.py` và nhắc chạy thêm `check_anti_fabrication.py --pptx <out.pptx>` để xác nhận đạt ngưỡng `READY` / `ACCEPTABLE` và 0 vi phạm chống bịa.

## Workflow `FIX`
1. Lưu bản gốc `.bak` vào `.anti-slop/backup/`.
2. Chạy `skills/slide-slop/scripts/check_slide_slop.py` → xuất `slop_findings.json` & **Slop Score (Trước)**.
3. **Điểm dừng `@Người làm duyệt`:** xác nhận danh sách lỗi cần sửa.
4. Nếu slide có số liệu/biểu đồ/bảng không rõ nguồn hoặc thiếu đơn vị → chạy `check_anti_fabrication.py --pptx <target>` và hỏi người dùng theo `clarification_protocol.md` trước khi sửa; cấm tự bịa số thay thế.
5. Chạy `skills/slide-slop/scripts/fix_slide_inplace.py` (chỉ sửa mục đã duyệt, bảo toàn số liệu/nguồn thật).
6. Re-scan `check_slide_slop.py` + `check_anti_fabrication.py` + báo **Slop Score (Sau)** & diff tóm tắt.

## Mid-Process Clarification & Anti-Fabrication Outputs
- `.anti-slop/diagram_plan.json` — bắt buộc đủ khóa `complexity`, `suitable_for_diagram`, `recommended_visual`, `reason`, `diagram_draft`, `clarifications`; kèm `mermaid_ir` (`primary_kit: mermaid`, `diagram_type`, `source`, `directives`, `diagnostics`).
- `.anti-slop/clarifications.json` — `status: NEEDS_CLARIFICATION | CLEAR`, `blocking`, danh sách câu hỏi từng `stage` (`preflight | complexity_gate | diagram_gate | anti_fabrication | render`).
- `.anti-slop/anti_fab_report.json` + `.anti-slop/slop_findings.json` — kết quả kiểm tra `SLIDE-FACT-01..18`, `SLIDE-DIAG-01..04` (bao gồm Mermaid syntax `SLIDE-DIAG-03` và style override `SLIDE-DIAG-04`) và Slop Score khóa theo SHA-256 file đích.
- Quy tắc chống bịa cốt lõi: `NO_INVENTED_NUMBERS`, `NO_INVENTED_CHART_DATA`, `NO_INVENTED_SOURCES`, `NO_INVENTED_RELATIONSHIPS`, `NO_INVENTED_DIAGRAM_STRUCTURE`, `NO_SILENT_CONFLICT_RESOLUTION`, `NO_INVENTED_UNITS_OR_AXES`, `NO_UNSUPPORTED_PERCENTAGE`, `NO_EXTRAPOLATION`, `NO_SILENT_UNVERIFIED_UPGRADE`.

## Owner M4 (Bảo) — Sprint 1 Checklist
- **S1-15:** `html/html_adapter.py` + `html/templates/preview_base.html` xuất HTML 16:9 offline tự chứa.
- **S1-16:** `styles/western-keynote.yaml` + `layouts/western_keynote.py` (+ `brand_logo_engine.py`) đủ 10/20/30, `notes_slide` 100%, layout `corp_*` & `ndr_*` cho slide doanh nghiệp có logo.
- **S1-17:** 1 lệnh xuất `.html` offline + `speaker_notes.md` cho cả 5 style.
- **S1-18:** Test chéo `standard-clean`, kiểm tra preview `.html` và mở thật `.pptx` trên PowerPoint/Google Slides.
- **S1-19:** Duy trì phiếu I/O, 8 lỗi Slop & Feature riêng `western-keynote`.
- Chi tiết đầy đủ: `skills/slide-slop/references/m4_western_keynote_sprint.md`.
