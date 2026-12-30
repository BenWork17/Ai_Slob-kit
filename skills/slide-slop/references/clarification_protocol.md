# Clarification Protocol — Báo Lại Trong Quá Trình Làm Khi Còn Chưa Rõ (slide-slop)

> **Mục tiêu:** Trong suốt quá trình làm slide (từ pre-flight, đánh giá độ phức tạp, chọn/vẽ sơ đồ, kiểm tra chống bịa đến khi render), nếu gặp thông tin thiếu, mơ hồ, mâu thuẫn hoặc không đủ căn cứ thì **dừng lại báo lại người dùng** thay vì tự đoán hoặc bịa dữ liệu.

## 1. Các Điểm Dừng Kiểm Tra (Mid-Process Stages)

| Stage | Thời điểm | Nội dung kiểm tra |
|---|---|---|
| `preflight` | Trước khi lập `slide_spec.json` | `style_id` (Router trả `DISAMBIGUATE` / `requires_style_confirmation: true`, kể cả khi có URL/ID Canva mà `style_id=auto`), `mode`, `output_format`, bộ câu hỏi set up nếu người dùng yêu cầu hỏi trước khi làm, `surface_mode` khi set up brand/deck mới, `brand_kit_path`/logo |
| `template_selection` | Sau `template_matcher.py` / Canva discovery | Ứng viên template Canva/local sát điểm (`DISAMBIGUATE`), điểm `< 0.50`, xung đột template với nội dung, hoặc yêu cầu Canva nhưng connector chưa khả dụng |
| `complexity_gate` | Sau khi đo độ phức tạp input | Điểm >= 45? Có cấu trúc số liệu/bước/mốc/vòng lặp/ma trận không? |
| `diagram_gate` | Chọn loại biểu đồ/sơ đồ | Thiếu số liệu/đơn vị/trục/thứ tự quan hệ? Trùng điểm 2 loại hình? > 6 mục? |
| `anti_fabrication` | Trước và sau khi dựng `slide_spec.json` | Số mâu thuẫn input vs evidence, số không có nguồn, tự chuyển %, tự nối mũi tên, placeholder sót |
| `render` | Trước khi ghi đè `.pptx`/`.html` chính thức | Còn câu hỏi `blocking=true` chưa trả lời? Thiếu file ảnh/logo/citation? |

## 2. Khi Nào Phải Dừng Hỏi (`blocking: true` — `NEEDS_CLARIFICATION`)

Kích hoạt khi gặp bất kỳ điều kiện nào:
1. `style_id` mơ hồ (Router trả `DISAMBIGUATE` / `requires_style_confirmation: true`) hoặc thiếu `mode` / `output_format`. **Đặc biệt:** người dùng có thể đưa URL/ID/template Canva nhưng chưa chốt style — template Canva đã rõ **không** thay thế câu trả lời style; khi `style_id=auto`, router trả `DISAMBIGUATE` kèm `clarification_questions` có `field: "style_id"` (`blocking: true`) và `recommended_style_id` chỉ là gợi ý. Dừng hỏi người dùng chọn style trong danh sách active (`standard-clean`, `jp-corporate`, `academic-defense`, `western-keynote`; `consulting-mbb` đang backlog, ghi chú trong `backlog_styles`) rồi **gọi lại router** với `--style <style_id>` + giữ nguyên các flag Canva. **Không bao giờ tự gán `standard-clean`** khi chưa có lựa chọn/xác nhận rõ (`--use-default` sau khi hỏi hoặc `style_id` trực tiếp).
2. Tạo brand/deck mới (`brand_kit_path`, `corporate_theme`, `logo_variants`) mà thiếu `surface_mode` (chưa rõ **nền sáng `light`**, **nền tối `dark`**, hay **kết hợp `mixed`**).
3. Input độ phức tạp cao nhưng **thiếu số liệu/đơn vị/nguồn** để quyết định có vẽ biểu đồ hay không.
4. Người dùng yêu cầu rõ biểu đồ số nhưng input/evidence **không có số liệu** → không tự bịa số.
5. Số liệu **mâu thuẫn** giữa input, bảng, chart, CSV hoặc giữa 2 nguồn (`NO_SILENT_CONFLICT_RESOLUTION`).
6. Cần **vẽ quan hệ/mũi tên/thứ tự/vòng lặp** nhưng input không nêu rõ quan hệ đó (`NO_INVENTED_RELATIONSHIPS`).
7. `brand_kit_path` không tồn tại hoặc thiếu file logo/company name/logo alt.
8. Hai loại biểu đồ/sơ đồ **đều phù hợp và điểm gần nhau** (chênh < `tie_break.min_margin` = 12) → hỏi người dùng chọn Top 2.
9. Thiếu trường bắt buộc của loại hình: biểu đồ số thiếu `unit`; `matrix_2x2` thiếu `x_low/x_high/y_low/y_high` hoặc phân vị đối tượng; `flywheel` thiếu nhãn trung tâm; `funnel` thiếu giá trị tầng hoặc tầng tăng dần trái quy luật.
10. Có **> 6 hạng mục** nhưng chưa rõ nên tách 2 slide, dùng bảng đầy đủ, hay giữ Top 6 + Other.
11. Tài liệu nguồn chưa có/không đọc được trong khi người dùng kỳ vọng số liệu chính xác.
12. Còn placeholder `[cần bổ sung: ...]` ở bước render bản final (`--final`).
13. **Template selection mơ hồ hoặc ngang điểm** (`stage: template_selection`): `template_matcher.py match-local` hoặc `rank-canva` trả `DISAMBIGUATE` (điểm top 2–3 sát nhau < `0.15` hoặc điểm `< 0.50`), hoặc nội dung quá ngắn/mơ hồ để chọn template. **Không** tự ý gán `standard-clean` hoặc template đầu tiên.
14. **Người dùng yêu cầu Canva nhưng Canva MCP chưa khả dụng** (thiếu connector/scope auth) và chưa xác nhận fallback sang local `.pptx`/`.html`.
15. **Kết quả hậu kiểm Canva có `SLIDE-CANVA-01` (hard_gate)** hoặc Canva AI làm đổi/rơi số liệu hay để sót placeholder ở bản final → dừng báo lỗi và hỏi cách xử lý (sửa qua `edit-design` hay tạo lại bản mới).
16. **Người dùng yêu cầu hỏi set up trước khi làm** (`hỏi set up trước khi làm`, `không tự set up`, `xác nhận setup trước khi làm`, ...): truyền `require_style_confirmation: true` (`--require-style-confirmation`) và hỏi đủ bộ câu hỏi set up trong **một lượt blocking** trước khi tạo/sửa/render hoặc gọi Canva (`copy-design`, `create-design`, `autofill-design`): tối thiểu `style_id` + `surface_mode` (`light` | `dark` | `mixed`), kèm template/hybrid level, output format, số slide và cách xử lý hình/bảng nếu chưa rõ. Nếu người dùng chưa trả lời → chưa được tự set up; sau khi trả lời, gọi lại router với `style_id` đã chọn (và `surface_mode` ghi vào spec/brand kit).

## 3. Khi Nào Chỉ Ghi Chú Không Chặn (`blocking: false`)

- Chi tiết thẩm mỹ nhỏ không ảnh hưởng nội dung/số liệu (khoảng cách thừa, cắt tiêu đề đúng nghĩa).
- Người dùng nói rõ `"tự quyết"` / `"auto"` hoặc đã truyền đủ `brief`, `style_id`, `surface_mode`, `evidence_dir`.
- Số liệu đã có sẵn trong `evidence_dir` khớp 100% — chỉ ghi nguồn rõ ràng, không hỏi thừa.
- **Thiếu `evidence_dir`** nhưng số liệu lấy nguyên văn từ input: được phép tiếp tục vẽ với nhãn `UNVERIFIED` + nguồn `User-provided input`, nhưng vẫn ghi câu hỏi `blocking: false` để người dùng biết có thể bổ sung file đối chiếu.

## 4. Định Dạng Báo Lại Chuẩn

Ghi file `.anti-slop/clarifications.json` (không ghi đè `output.pptx` chính thức khi còn câu hỏi `blocking=true`):

```json
{
  "status": "NEEDS_CLARIFICATION",
  "stage": "template_selection | preflight | complexity_gate | diagram_gate | anti_fabrication | render",
  "blocking": true,
  "generated_at": "2026-12-28T08:00:00+00:00",
  "source_plan": ".anti-slop/template_selection.json",
  "questions": [
    {
      "id": "Q1",
      "stage": "template_selection",
      "field": "style_id | template_selection | canva_connector | surface_mode | chart_type | evidence_metric | unit | relationship_order | matrix_axes | flywheel_center | too_many_categories | brand_asset",
      "blocking": true,
      "question": "Câu hỏi cụ thể, ngắn gọn?",
      "options": ["Lựa chọn A", "Lựa chọn B"],
      "suggested_default": "Lựa chọn gợi ý (chỉ khi an toàn)",
      "why_blocking": "Lý do vì sao chưa thể vẽ tiếp nếu không xác nhận"
    }
  ],
  "resolved": []
}
```

- Khi không có câu hỏi nào: ghi `"status": "CLEAR"`, `"blocking": false`, `"questions": []`.
- Khi chỉ có câu hỏi `blocking=false`: `"status": "NEEDS_CLARIFICATION"`, `"blocking": false` → được phép render theo `suggested_default` nhưng phải báo lại cho người dùng trong phản hồi.

## 5. Cách Trình Bày Với Người Dùng

- Mở đầu bằng: **`CẦN XÁC NHẬN TRƯỚC KHI RENDER`** (nếu `blocking: true`) hoặc **`LƯU Ý KIỂM CHỨNG`** (nếu chỉ có cảnh báo không chặn).
- Liệt kê câu hỏi đánh số, gợi ý mặc định (nếu có), nêu rõ dữ liệu nào đang thiếu/mâu thuẫn và file nào chứa nó (`.anti-slop/clarifications.json`).
- **Không tự đoán số liệu, nguồn, quan hệ sơ đồ hay nền sáng/tối** khi chưa được trả lời.
- Sau khi người dùng trả lời:
  1. Cập nhật câu trả lời vào `slide_spec.json` / `template_selection.json` / `diagram_plan.json` / `brand_kit.yaml`.
  2. Ghi lại mục đã xử lý vào `resolved[]` trong `clarifications.json` (kèm câu trả lời người dùng).
  3. Chạy lại `template_matcher.py` (nếu đổi template), `diagram_planner.py`, `check_anti_fabrication.py` và `canva_bridge.py verify` (nếu dùng Canva) rồi tiếp tục workflow `GUARD`/`FIX`.
