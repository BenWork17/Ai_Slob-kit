# Canva Template Routing & Anti-Slop Workflow (`slide-slop`)

> Load khi `template_source` là `canva`/`auto`, khi Canva MCP tools khả dụng trong Antigravity, hoặc khi người dùng cung cấp URL/ID Canva/template.
> Tool names bên dưới không kèm host prefix; **mô tả và schema trực tiếp từ Canva MCP server là nguồn chuẩn cuối cùng**.

## 1. Triết lý cốt lõi

- **Anti-slop không phải là khóa mọi bài trình bày vào một template duy nhất.** Anti-slop bảo vệ sự thật, mạch lạc và kỷ luật thị giác (không bịa số/nguồn, không sáo rỗng, không gradient tím/3D/emoji spam, không tràn chữ, không placeholder sót).
- **Template phải được chọn theo nội dung** (domain, mục đích, khán giả, mật độ thông tin, ngôn ngữ, nhu cầu biểu đồ/sơ đồ). Hai brief khác nhau phải có xu hướng chọn template/archetype/Canva query khác nhau.
- **Canva-first + Dynamic `create-design` + Local fallback**:
  1. Có URL/ID Canva (`canva_url`, `canva_template_id`, `canva_design_id`) → dùng trực tiếp làm **template** (resolve shortlink nếu cần). URL/ID Canva **chỉ chốt template, không chốt style**: nếu `style_id=auto` và chưa có `style_id`/`layout_style_id` xác nhận hoặc `--use-default`, router trả `DISAMBIGUATE` (`resolution_source: "explicit_canva"`, giữ `resolved_canva_id`/`resolved_template_source`, `clarification_questions` field `style_id`) → hỏi người dùng chọn style rồi gọi lại router với `--style <style_id>` + giữ nguyên flag Canva. **Không bao giờ âm thầm gán `standard-clean`.** Khi người dùng yêu cầu hỏi set up trước khi làm (`hỏi set up trước khi làm`, `không tự set up`), truyền thêm `--require-style-confirmation` và hỏi đủ bộ câu hỏi set up (tối thiểu `style_id` + `surface_mode`) trước khi gọi bất kỳ tool tạo/copy/autofill Canva nào.
  2. Có Canva MCP → tìm Brand Templates / Designs / Brand Kits → chấm điểm bằng `template_matcher.py rank-canva` (chỉ sau khi router `ROUTED` với style đã chốt).
  3. Không có template sẵn khớp → dùng `create-design` (AI Canva tự sinh bố cục mới từ `outline` + `brand_kit_id` + `references`).
  4. Canva MCP không khả dụng hoặc người dùng cần file `.pptx`/`.html` offline → fallback local qua `template_matcher.py match-local` + `pptx_adapter.py`/`html/html_adapter.py`.

## 2. Bảng công cụ Canva MCP & vai trò

| Tool | Khi dùng | Lưu ý quan trọng |
|---|---|---|
| `list-brand-kits` | Người dùng cần on-brand hoặc cần chọn màu/font/logo | Trả về danh sách brand kit để truyền `brand_kit_id` |
| `search-brand-templates` | Tìm template trình bày có sẵn | `design_types: ["presentation"]`; dùng `dataset: "non_empty"` nếu muốn autofill, `"any"` để xem tất cả; `query` lấy từ `content_profile.canva_search_queries` |
| `search-designs` | Tìm Canva design có sẵn của user/shared để tham chiếu hoặc copy | `design_types: ["presentation"]`; nếu truyền `query` thì `sort_by: "relevance"` |
| `get-brand-template-dataset` | Đọc schema field chính xác của Brand Template trước khi autofill | Tuyệt đối không đoán tên field; tên field exact-match, phân biệt hoa thường |
| `get-design-dataset` | Đọc schema field của một design đã được gắn autofill field | Dùng khi autofill từ `design_id` |
| `create-design` | Tạo presentation mới theo brief/outline/nội dung khi không có template sẵn phù hợp | Hỗ trợ `brief`, `format` (`"Presentation (16:9)"` / `"Presentation (4:3)"`), `outline.sections[]`, `brand_kit_id`, `references[]` (tối đa 10 ID design/template/asset), `user_intent` |
| `get-create-design-async-job` | Poll job `create-design` khi không có UI widget | Tuân thủ `polling_policy.wait_seconds`; không poll nhanh hơn |
| `create-design-from-brand-template` | Tạo bản sao chỉnh sửa được từ Brand Template không cần autofill | Nhận `brand_template_id`, optional `page_numbers[]` |
| `autofill-design` | Điền dữ liệu đã xác minh vào Brand Template/design có dataset fields | Luôn tạo bản mới mặc định; chỉ dùng `update_in_place: true` khi user yêu cầu rõ; nhận đúng một trong `brand_template_id` hoặc `design_id` |
| `read-design` | Đọc nội dung text + thumbnails để hậu kiểm sau khi tạo/autofill | Có thể mở editing transaction với `open_transaction: true` |
| `edit-design` | Sửa text/lỗi phát hiện sau `verify` trong transaction | Phải `read-design(open_transaction: true)` trước, xem thumbnail cập nhật rồi commit/cancel |
| `get-export-formats` / `export-design` | Xuất PDF/PNG/PPTX/MV khi user yêu cầu file cục bộ | Một số format phụ thuộc gói tài khoản/connector; nếu không hỗ trợ thì bàn giao link Canva |
| `resolve-shortlink` | Phân giải link dạng `canva.link` trước khi đọc/sửa | Chỉ khi user đưa short link |
| `upload-asset-from-url` / `create-upload-url` | Đưa ảnh/video/logo vào tài khoản Canva trước khi điền field media | Field `image`/`video` chỉ nhận `asset_id`, không nhận URL text |
| `import-design-from-url` | Import từ URL public HTTPS | **Cấm** đẩy file nội bộ/private lên hosting công khai để lấy URL |
| `copy-design` / `merge-designs` | Sao chép design hoặc gộp trang từ nhiều design | Dùng khi cần nhánh từ design mẫu |

## 3. Quy trình 6 bước (Canva-first)

### Bước 1 — Content Profile
Chạy trước khi tìm template (kèm style confirmation gate nếu dùng explicit Canva hoặc người dùng yêu cầu hỏi set up):
```powershell
python skills/slide-slop/scripts/template_matcher.py profile `
  --brief "<brief người dùng>" --source-file <nguồn nếu có> `
  --lang vi --out .anti-slop/content_profile.json
```
Xuất ra `.anti-slop/content_profile.json` gồm `language`, `density`, `purposes`, `domains`, `audience`, `visual_needs`, `surface_mode_hint`, `canva_search_queries`, `archetype_hints`.
**Chốt style trước khi tạo/copy Canva:** chạy `core/route_request.py --validate` (thêm `--require-style-confirmation` nếu người dùng yêu cầu hỏi set up). Nếu `status != "ROUTED"` (kể cả explicit Canva mà `style_id=auto`) → dừng hỏi người dùng theo `clarification_questions` (`field: "style_id"`), rồi gọi lại router với `--style <style_id>` + giữ nguyên `--canva-template-id`/`--canva-design-id`/`--canva-url`. Style active: `standard-clean`, `jp-corporate`, `academic-defense`, `western-keynote`; `consulting-mbb` đang backlog (`backlog_styles`).

### Bước 2 — Discovery & Ranking
> Chỉ chạy Discovery/Ranking/tạo Canva sau khi router trả `status: "ROUTED"` (style đã chốt) và không còn câu hỏi setup `blocking: true`.
1. (Tùy chọn on-brand) Gọi `list-brand-kits` lấy ID brand kit phù hợp.
2. Gọi `search-brand-templates` với `design_types: ["presentation"]`, `dataset: "non_empty"` (nếu ưu tiên autofill) hoặc `"any"`, `query` lần lượt theo `canva_search_queries` (hoặc bỏ trống `query` nếu brief còn rộng). Nếu kết quả rỗng với `non_empty`, thử lại `any`.
3. Gọi `search-designs` với `design_types: ["presentation"]` nếu muốn tham chiếu phong cách từ design có sẵn.
4. Lưu JSON trả về vào `.anti-slop/canva_brand_templates.json`, `.anti-slop/canva_designs.json`, `.anti-slop/canva_brand_kits.json` rồi chạy:
```powershell
python skills/slide-slop/scripts/template_matcher.py rank-canva `
  --profile .anti-slop/content_profile.json `
  --brand-templates-json .anti-slop/canva_brand_templates.json `
  --designs-json .anti-slop/canva_designs.json `
  --brand-kits-json .anti-slop/canva_brand_kits.json `
  --out .anti-slop/template_selection.json
```
**Rubric chấm điểm:** `semantic_overlap` (0.30), `purpose_audience` (0.20), `density_structure` (0.15), `capability_readiness` (0.15), `language_locale` (0.10), `brand_fit` (0.10).
**Quyết định:**
- `SELECTED` khi `top1 >= 0.70` và `margin >= 0.15` → kèm `recommended_action` (`autofill-design` | `create-design-from-brand-template` | `create-design`).
- `DISAMBIGUATE` khi `top1 >= 0.50` nhưng chưa đủ auto → dừng hỏi người dùng chọn 1 trong top 2–3.
- `NO_MATCH` khi `top1 < 0.50` hoặc chưa có template → dùng Canva AI `create-design` (brief + outline + `brand_kit_id` + `references` là các template/design sát nhất).

### Bước 3 — Anti-Slop Content Guard (trước khi gửi Canva)
- Vẫn chạy đầy đủ `diagram_planner.py` (nếu có số liệu/sơ đồ), `clarification_protocol.md`, lập `slide_spec.json`, và chạy `check_anti_fabrication.py`.
- Không đưa raw LaTeX chưa render hoặc placeholder `[cần bổ sung...]` ở bản final.
- Ghi block `template` vào `slide_spec.json`:
```json
"template": {
  "source": "canva_brand_template",
  "canva_template_id": "BT...",
  "canva_design_id": null,
  "brand_kit_id": null,
  "match_score": 0.85,
  "match_reasons": ["semantic=0.80", "readiness=1.00"],
  "surface_mode": "light"
}
```

### Bước 4 — Tạo Payload (offline, validate trước khi gọi MCP)
- Nhánh **Canva AI Create** (khi không có template sẵn khớp hoặc user chọn tạo mới):
```powershell
python skills/slide-slop/scripts/canva_bridge.py build-payload `
  --spec .anti-slop/slide_spec.json --mode create-design `
  --profile .anti-slop/content_profile.json `
  --selection .anti-slop/template_selection.json `
  --out .anti-slop/canva_payload.json
```
  → Gọi MCP `create-design` với đúng `payload` trong file. Nếu không có UI widget, poll `get-create-design-async-job` theo `polling_policy.wait_seconds`.
- Nhánh **Autofill Brand Template**:
  1. Gọi `get-brand-template-dataset` lưu JSON schema vào `.anti-slop/canva_template_dataset.json`.
  2. Chạy:
```powershell
python skills/slide-slop/scripts/canva_bridge.py build-payload `
  --spec .anti-slop/slide_spec.json --mode autofill `
  --dataset-schema .anti-slop/canva_template_dataset.json `
  --brand-template-id <BT_ID> --final `
  --out .anti-slop/canva_payload.json
```
  3. Kiểm tra `filled_fields`, `unfilled_fields`, `placeholder_risk_fields`. **Không** tự bịa giá trị field thiếu; nếu field quan trọng trống → hỏi người dùng.
  4. Với field `image`/`video`: nếu chưa có `asset_id` từ Canva, gọi `upload-asset-from-url` hoặc `create-upload-url` trước.
  5. Gọi `autofill-design` với `brand_template_id`, `title`, `data`, `user_intent`. Mặc định tạo design mới (không `update_in_place` trừ khi người dùng yêu cầu rõ và đã xác nhận).
- Nhánh **Copy từ Brand Template** (không cần autofill): gọi `create-design-from-brand-template` với `brand_template_id`.

### Bước 5 — Hậu kiểm `read-design` & `verify`
Canva AI hoặc autofill có thể rút gọn/làm đổi số liệu hoặc sót placeholder. Bắt buộc:
1. Gọi `read-design` với `design_id` (kèm nội dung text + thumbnails) và lưu JSON vào `.anti-slop/canva_read_design.json`.
2. Chạy:
```powershell
python skills/slide-slop/scripts/canva_bridge.py verify `
  --spec .anti-slop/slide_spec.json `
  --canva-read .anti-slop/canva_read_design.json `
  --source <nguồn nếu có> --evidence <evidence_dir nếu có> `
  --out .anti-slop/canva_verify_report.json `
  --findings-out .anti-slop/slop_findings.json --strict
```
3. Xem kết quả:
   - `SLIDE-CANVA-01` (CRITICAL / hard_gate): số liệu quan trọng bị mất/biến đổi hoặc số lạ không nguồn xuất hiện trên Canva → **BLOCKED**.
   - `SLIDE-CANVA-02` (WARNING): placeholder sót (`[cần bổ sung...]`, `Lorem ipsum`, `Click to add...`).
   - `SLIDE-CANVA-03` (WARNING): banned AI phrase hoặc emoji vượt ngưỡng.
   - `SLIDE-CANVA-04` (WARNING): thiếu trang, tiêu đề bị đổi, thiếu citation bắt buộc.

### Bước 6 — Sửa (Fix) & Bàn giao / Export
- Nếu có lỗi: mở editing transaction (`read-design(open_transaction=true)`), sửa text/số liệu qua `edit-design` (theo hướng dẫn `canva-edit-design`), xem lại thumbnail, commit, rồi `read-design` + `verify` lại. Không ghi đè bản gốc khi chưa có xác nhận của người dùng.
- Nếu người dùng cần file cục bộ: gọi `get-export-formats` rồi `export-design` (PDF/PNG/PPTX nếu được hỗ trợ); nếu không hỗ trợ, bàn giao link Canva và gợi ý render bản `.pptx`/`.html` cục bộ song song nếu cần.
- Báo cáo cuối gồm: link Canva, template/archetype đã chọn + lý do match, field đã điền/bỏ trống, kết quả `canva_verify_report.json` (Slop Score), và việc gì không thực hiện được (nếu có).

## 4. Xử lý sự cố & Fallback

| Tình huống | Xử lý |
|---|---|
| Không thấy Canva MCP tools trong session | Thông báo Canva connector chưa bật/kết nối; nếu người dùng không yêu cầu bắt buộc Canva → fallback local (`match-local` + `pptx_adapter.py`/`html/html_adapter.py`), ghi rõ trong báo cáo |
| Lỗi thiếu scope / auth (`MISSING_SCOPE`, 401/403) | Nhắc người dùng kết nối lại Canva connector trong Antigravity, thử lại 1 lần; không retry mù |
| `search-brand-templates` rỗng hoặc template không có `dataset` fields | Chuyển sang `generate` bằng `create-design` kèm `outline` + `references` (hoặc `create-design-from-brand-template` nếu user muốn tự điền tay) |
| `autofill-design` báo lỗi unknown field / field type | Đọc lại `get-brand-template-dataset`, đối chiếu exact key/type; không đoán field |
| Field `image`/`video` bị reject | Upload ảnh/video lấy `asset_id` rồi truyền `asset_id`; không truyền URL |
| Design bị lỗi số liệu sau khi tạo/autofill | `verify` đánh `SLIDE-CANVA-01` → sửa `slide_spec`/payload hoặc `edit-design` transaction trước khi bàn giao |
| Tài khoản chưa có Brand Template nào | Vẫn hoạt động đầy đủ qua nhánh `create-design` (AI sinh layout theo nội dung + `brand_kit_id` + `references`) hoặc local archetypes; không ép về `standard-clean` |
