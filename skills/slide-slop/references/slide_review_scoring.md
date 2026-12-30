# Chấm chất lượng slide và template

Dùng khi chấm **cách trình bày** của một deck. Không thay thế checker, anti-fabrication hoặc bước duyệt dự án. Với lượt chấm mới, dùng **Layout-first** để lấy điểm chính: thiết kế chiếm phần lớn; chỉ tăng trọng số nội dung khi có tài liệu đầu vào thực sự được đối chiếu. Điểm Slop cũ và Template Score vẫn có thể báo riêng, không lấy trung bình hai điểm đó.

## Chuẩn bị bằng chứng

1. **Xét yêu cầu người dùng trước** → template/nhận diện đã chọn → preset. Không phạt vì sai preset nếu lựa chọn đó được yêu cầu. Nếu không có prompt tạo slide gốc, ghi `N/A`; không suy diễn. Nếu có yêu cầu không đạt, ghi `UNMET` và dẫn chứng. Mục bám prompt không tự trừ điểm; chỉ lập một lỗi có căn cứ nếu vấn đề cụ thể ảnh hưởng chất lượng trình bày.
2. **Hai vòng riêng:** đọc spec để chấm chữ/nhãn/mật độ; xem PPTX/HTML render ở cỡ xem đã thỏa thuận để kiểm thêm cỡ chữ, tương phản, tràn, che. Nếu chỉ có PPTX và dùng spec trích ngược, đánh dấu `extracted`. Chỉ lấy điểm vòng render để bàn giao; nếu xuất cả PPTX và HTML, chạy riêng từng file để gắn đúng SHA-256.
3. Ghi từng lỗi: ID, slide/vị trí, câu gốc hoặc phép đo, ảnh hưởng, mức trừ và gợi ý. **Một nguyên nhân = một ID và một tầng**; lỗi xuất hiện ở cả hai vòng vẫn nằm một dòng, liệt kê `rounds: ["spec", "render"]`. Không cho điểm Judge khi chưa đọc xong. Lỗi/quyết định nghiệp vụ, dữ kiện không thể kiểm chứng và câu có thể đã sai từ đầu vào để ở `source_notes` (không tính điểm).

## Điểm chính: Layout-first

CLI bắt buộc `--routing-plan` trạng thái `ROUTED`. Giữ lại plan từ lần dựng và `style_id` trong spec; khi có spec gốc, style trong plan phải khớp. Nếu chỉ có PPTX, xin người dùng xác nhận style và route trước; không tự suy style từ tên/file. `--benchmark` cho phép thử style khác, không xuất điểm bàn giao. Không dùng nhầm `western-keynote` corporate với 10/20/30: lấy biến thể từ spec gốc, hoặc xác nhận `--keynote-variant strict|corporate` khi không có spec.

Đo tự động theo preset đã khóa: cỡ chữ khai báo, mật độ có thể kiểm, notes và gradient/glow trực tiếp. Kiểm chưa đủ thì báo `PARTIAL`/`NOT_CHECKED`; không suy đoán font theo vai trò của academic, mật độ thân JP từ vị trí bất định, hay layout/tương phản raster. Khi có kiểm đo được, điểm thiết kế dùng Script /65 từ lỗi tự động + bằng chứng Script bổ sung; lỗi lặp −8/−12/−15 theo phạm vi, có giới hạn nhóm. Speaker notes vào Script bàn giao nhưng không vào điểm hình chiếu. Có thể khai báo `design_review` theo 5 tiêu chí Template dưới đây để có rubric bổ sung (và dùng làm căn cứ chính khi HTML chưa có checker tự động). Mỗi mức cần `evidence`, `rule_ids` đúng phạm vi. Không đưa lại cùng lỗi tự động vào sổ manual; dùng `check_id` riêng chỉ khi thực sự kiểm một nguyên nhân khác. Các liên kết dựa vào [luật chung](base_rules.yaml), [guardrail bố cục](html_preview_rules.md#guardrails-khi-ai-dựng-slide) và [quy tắc trực quan](design_kit_visual_rules.md#quy-tắc-nghiệm-thu), không phạt máy móc vì lệch preset.

| Tiêu chí | Mã áp dụng |
|---|---|
| `readability` | `SLIDE-FONT-04`, `SLIDE-VIS-03`: cỡ chữ thực và tương phản |
| `hierarchy` | `VIS-LAYOUT-03`: tiêu đề, điểm nhìn, một visual chính |
| `usable_space` | `SLIDE-OVER-08`, `SLIDE-WORD-05`, `VIS-LAYOUT-03`: tràn, mật độ và khoảng trống kéo nhóm nội dung ra xa |
| `layout_fit` | `VIS-LAYOUT-03`, `VIS-FLOW-04`, `VIS-CHART-02`: chọn bảng/biểu đồ/flow đúng mục đích, có quan hệ và trục rõ |
| `brand_consistency` | `VIS-LAYOUT-03`, `SLIDE-VIS-03`: căn lề, nhịp lặp, vai trò màu |

- **Thiếu nội dung nguồn: thiết kế 95%, nội dung/câu chữ 5%.** Phần 5% chỉ xét cách diễn đạt trực tiếp thấy được, không suy diễn slide làm sai nguồn.
- **Có nguồn đã đối chiếu: thiết kế 75%, nội dung 25%.** Truyền `--source` là tệp đầu vào độc lập (ví dụ Markdown gốc) và ghi `content_source_review` nêu đoạn đã so. PPTX đang chấm và sổ review không phải nguồn độc lập. Chấm khả năng diễn đạt và bám đầu vào, không đánh giá bản thân đề tài/giả định là đúng hay sai.
- Điểm chính = điểm thiết kế **chưa làm tròn** × trọng số + điểm Judge quy về /100 × trọng số. Dùng `routed_score` cho điểm theo preset; điểm Slop cũ vẫn là chẩn đoán và không cộng/trừ lần thứ hai. Không dùng cùng ID nguyên nhân ở thiết kế lẫn Judge cho layout-first. `design_review` chưa đủ 5 tiêu chí hoặc Judge chưa xong → `PENDING`; spec đủ bằng chứng → `PROVISIONAL_SPEC`, không thay điểm render. `delivery_score` chỉ chốt từ vòng render. Template Score chính thức lấy cùng `design_review` đã hoàn tất trên render, không điền song song `template_review`.
- Tương phản tính từ màu đã khai báo, hộp chữ và khoảng cách đo từ PPTX chỉ là **bằng chứng cấu trúc**. Không gọi đó là kiểm thử hiển thị: chữ bị che, ngắt dòng, font thay thế và tương phản trên nền/ảnh thực tế cần xem bản render.

## Slop Score /100 (chẩn đoán và tương thích báo cáo cũ)

- **Script /65:** lỗi có phép đo hoặc bằng chứng nhìn thấy được, như mật độ, tương phản, chữ bị che. Tùy ảnh hưởng mà gán `penalty` rõ ràng bằng điểm nguyên; không tự trừ 8 chỉ vì vi phạm preset. Thường dùng −1 cho chỉnh nhẹ, −2 cho đọc lướt vướng, −3 cho lỗi dễ đọc đo được; mức khác phải giải thích. Giới hạn nhóm theo engine; có thể ghi đè trong `category_caps` khi có căn cứ.
- **Judge /35:** trừ lỗi câu chữ/chú thích trong ngữ cảnh. Ví dụ `So What` (−1), dấu `※` không giải thích đối tượng được xác nhận (−2). Không coi thông tin nguồn, đơn vị, cỡ mẫu hay `要確認` là slop chỉ vì ngắn hoặc lặp theo quy chuẩn. Không chấm nguồn sai hoặc thiếu như lỗi của slide nếu chưa biết nó phát sinh khi dựng hay đã nằm trong nguồn.
- **Ngưỡng:** 90+ `READY`, 75–89 `ACCEPTABLE`, 60–74 `NEEDS_FIX`, dưới 60 `BLOCKED` trong phạm vi trình bày. Nếu Judge chưa hoàn tất, trả `PENDING_JUDGE`, không cộng điểm mặc định. Các Hard Gate nghiệp vụ vẫn xử lý ở audit riêng; không chuyển vào ledger slop-only.

## Template Score /100

So tại cùng kích thước render (mặc định 1280×720) và trang cùng vai trò. Điểm phản ánh template khi áp dụng lên **deck được kiểm**, không phải xếp hạng thương hiệu.

| Key | Trọng số | Điều cần nhìn hoặc đo |
|---|---:|---|
| `readability` | 25 | Tương phản chữ–nền, cỡ chữ/nhãn/chú thích thực, có cần zoom không. |
| `hierarchy` | 25 | Đọc lướt 3–5 giây có thấy ý và visual chính hay bị ảnh/logo kéo mắt. |
| `usable_space` | 20 | Header/footer thực sự có nén bảng hoặc biểu đồ không; không trừ chỉ vì có dải nhận diện. |
| `layout_fit` | 20 | Bìa, bảng, biểu đồ, Gantt và phụ lục có bố cục phù hợp riêng không. |
| `brand_consistency` | 10 | Căn lề, vai trò màu, logo, đánh số có nhất quán không; không chấm theo gu màu. |

Mức `4` tốt xuyên suốt, `3` vướng nhẹ, `2` ảnh hưởng rõ, `1` khó dùng lặp lại, `0` không đọc/tìm được phần quan trọng. Điểm = trọng số × mức / 4, làm tròn nửa lên ở tổng. Dùng cùng ID nếu một nguyên nhân được nhắc lại; không hạ hai tiêu chí vì cùng nguyên nhân. Mỗi tiêu chí dưới 4 phải chỉ ra `cause_ids`; bỏ trống hoặc đặt `null` nếu chưa xem, khi đó không chốt tổng. Chỉ tiêu này **không** bị cộng/trừ lần nữa vào Slop Score.

## Chạy bộ tính điểm

```powershell
python skills/slide-slop/scripts/score_slide_review.py --routing-plan .anti-slop/routing_plan.json --spec .anti-slop/slide_spec.json --review .anti-slop/review.json --render .anti-slop/output.pptx --out .anti-slop/slide_review_score.json
```

Chỉ truyền `--render` khi đã xem đúng file hiển thị; checker cấu trúc không thay kiểm render. Nếu chỉ đọc đối tượng PPTX, dùng `--structure-pptx` và vòng spec `extracted` để lấy điểm tạm. Ví dụ sổ bằng chứng tối thiểu cho deck chỉ có bản trích + đã xem render (bỏ `--spec` nếu không có spec gốc):

```json
{
  "prompt_review": {"status": "N/A"},
  "rounds": {
    "spec": {"provenance": "extracted", "judge_complete": true},
    "render": {"judge_complete": true}
  },
  "issues": [{
    "id": "J01", "scope": "presentation", "layer": "judge", "rounds": ["spec", "render"],
    "location": "Slide 5 — ô nhận xét", "evidence": "So What",
    "impact": "Nhãn khung soạn slide, không nói lên nội dung ô", "penalty": 1,
    "fix": "Đổi thành tên ý chính đang nêu"
  }],
  "source_notes": ["Mức chi chưa chốt; không tính vào điểm trình bày"],
  "template_review": {
    "readability": {"level": 3, "evidence": "Slide 8: chữ nhỏ trên nền nhạt, 3,7:1", "cause_ids": ["T01"]}
  }
}
```

Có thể bỏ `template_review` khi không chấm template. Để khai báo rubric thiết kế theo từng vòng, chuyển nó thành `rounds.spec.design_review` hoặc `rounds.render.design_review` (cho mỗi vòng cần chấm), bổ sung `rule_ids`, ví dụ `"rule_ids": ["SLIDE-FONT-04", "SLIDE-VIS-03"]` cho `readability`. Từng finding phải chọn `script` hoặc `judge`; finding Script cần `category` (ví dụ `visual`, `density`). Spec-only thì không truyền `--render` và không có điểm bàn giao. Khi có nguồn đã đối chiếu, bổ sung `"content_source_review": "So đoạn 2–4 của brief với slide 3–6"` vào ledger và `--source .anti-slop/source.md` vào lệnh.
