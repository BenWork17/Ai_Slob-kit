# WBS — `anti-slop-kit`

> **Phạm vi:** Phòng ngừa (`GUARD`) và sửa an toàn (`FIX`) AI Slop trên 5 nhóm đầu ra.  
> **Thứ tự triển khai:** Slide → Báo cáo & Biểu đồ → Văn bản → Code & PR → Frontend / UI.  
> **Thời gian:** `28/12/2026 – 03/02/2027` · **Chu kỳ Sprint:** Thứ 3 → Thứ 2 tuần sau *(Sprint 1 bắt đầu `T2 28/12`, nghỉ `T6 01/01`)*.  
> **Liên quan:** [Master Schedule](./master_schedule.md) · [Kế hoạch 5 người](./team_plan.md) · [Sprint 1](../03_sprints/sprint_01.md) · [Kiến trúc](../01_architecture/router_and_skills.md)

---

## 1. Phân vai

| Thành viên | Vai trò | Phạm vi phụ trách |
|---|---|---|
| Nguyễn Đình Huy | Leader | Điều phối kỹ thuật, kiến trúc lõi (`style-router`, `core/`, `pptx_adapter`), phong cách fallback mặc định |
| Nguyễn Văn Chương | Dev | HTML preview, trực quan hóa, kiểm thử tổng hợp, phối hợp `score_engine` và chủ trì `frontend-slop` |
| Nguyễn Bá Nam | Dev | Làn phong cách doanh nghiệp Nhật (`jp-*`) |
| Lê Minh | Dev | Làn phong cách học thuật và kỹ thuật (`academic-*`) |
| Phan Gia Bảo | Dev | Làn phong cách tối giản Âu–Mỹ (`western-*`) |

---

## 2. Cấu trúc WBS tổng quan

```text
1.0 QUẢN TRỊ, KIẾN TRÚC LÕI & BỘ ĐIỀU HƯỚNG
├── 1.1 Repo, CI & đồng bộ công cụ (kit-factory)
├── 1.2 Hợp đồng dữ liệu & kiểm tra đầu vào
├── 1.3 Style Router
├── 1.4 Core Engine (score_engine, fact_grounder, fix_guard)
└── 1.5 Master Orchestrator (anti-slop)

2.0 SPRINT 1 — SLIDE (slide-slop)
3.0 SPRINT 2 — BÁO CÁO & BIỂU ĐỒ (report-slop)
4.0 SPRINT 3 — VĂN BẢN (text-slop)
5.0 SPRINT 4 — CODE & PR (code-slop)
6.0 SPRINT 5 — FRONTEND / UI (frontend-slop)
7.0 ĐÓNG DỰ ÁN & BÀN GIAO
```

---

## 3. Danh sách ticket theo từng Sprint

### Sprint 1 — `slide-slop` (`28/12/2026 – 04/01/2027`)

| Mã | Chủ trì | Tiêu đề | Chi tiết | Phụ thuộc | Hạn | File được phép sửa | DoD |
|---|---|---|---|---|---|---|---|
| **S1-01** | Huy | Khởi tạo repo & đồng bộ công cụ | Dựng cấu trúc repo, khóa nhánh `main`, cấu hình CI, tài liệu dự án và viết `kit-factory/sync.py` | — | `T2 28/12` | `README.md`, `.gitignore`, `.github/`, `kit-factory/sync.py`, `docs/` | Repo hoạt động ổn định, CI pass; `sync.py` chạy lặp không trùng trên các công cụ |
| **S1-02** | Huy | Khóa schema & style registry | Chốt `request.schema.json`, `slide_spec.schema.json`, `slop_findings.schema.json` và `contracts/style_registry.yaml` | — | `T2 28/12` | `schemas/*.json`, `contracts/*.yaml` | Schema hợp lệ, thống nhất cấu trúc dữ liệu dùng chung cho cả nhóm |
| **S1-03** | Minh | Định nghĩa I/O `academic-defense` | Đặc tả I/O, tiêu chí slop/feature cho phong cách học thuật và tạo `sample_source.md`, `sample_results.csv` dùng chung | — | `T2 28/12` | `evals/academic_defense/`, `evals/slide-slop/sample_source.md`, `evals/slide-slop/sample_results.csv` | Đủ đặc tả I/O rõ ràng; dữ liệu nguồn nhất quán giữa `.md` và `.csv` |
| **S1-04** | Nam | Định nghĩa I/O `jp-corporate` | Đặc tả I/O, bộ tiêu chí slop và feature cho phong cách doanh nghiệp Nhật | — | `T2 28/12` | `evals/jp_corporate/` | Đủ đặc tả đầu vào/đầu ra, trigger router và tiêu chí chống slop cho `jp-corporate` |
| **S1-05** | Bảo | Định nghĩa I/O `western-keynote` | Đặc tả I/O, bộ tiêu chí slop và feature cho phong cách tối giản keynote (`io_style_definition.yaml`) | — | `T2 28/12` | `evals/western_keynote/` | Đủ đặc tả đầu vào/đầu ra, trigger router và tiêu chí chống slop cho `western-keynote` |
| **S1-06** | Chương | Định nghĩa I/O preview HTML | Đặc tả I/O cho `html_adapter.py` và chốt khung wireframe hiển thị cho 3 phong cách cùng bản fallback | — | `T2 28/12` | `skills/slide-slop/templates/`, `evals/slide-slop/` | Thống nhất cấu trúc đầu vào/đầu ra HTML preview dùng chung từ `slide_spec.json` |
| **S1-07** | Huy | Xây dựng Style Router | Viết `core/validate_input.py`, `core/route_request.py` và `skills/style-router/SKILL.md` | S1-02 | `T3 29/12` | `core/validate_input.py`, `core/route_request.py`, `skills/style-router/SKILL.md` | Chọn đúng phong cách khi yêu cầu rõ ràng và hỏi lại khi mơ hồ |
| **S1-08** | Minh | Render công thức LaTeX sang PNG | Viết `render_math_png.py` dùng `matplotlib` xuất ảnh nền trong suốt | S1-03 | `T3 29/12` | `scripts/render_math_png.py` | Ảnh rõ nét, đầy đủ ký hiệu, không cần cài TeX đầy đủ |
| **S1-09** | Nam | Đóng gói `jp-corporate` | Cập nhật `skills/slide-slop/SKILL.md`, viết `jp-corporate.yaml` và `layouts/jp_corporate.py` | S1-02, S1-04 | `T3 29/12` | `skills/slide-slop/SKILL.md`, `styles/jp-corporate.yaml`, `layouts/jp_corporate.py` | Đúng phong cách doanh nghiệp Nhật, đủ thông tin nguồn/ngày/rủi ro, không vỡ chữ VN/JP |
| **S1-10** | Bảo | Đóng gói `western-keynote` | Viết `western-keynote.yaml` và `layouts/western_keynote.py` theo chuẩn tối giản keynote | S1-02, S1-05 | `T3 29/12` | `styles/western-keynote.yaml`, `layouts/western_keynote.py`, `evals/western_keynote/` | Ngăn slide nhồi chữ và cỡ chữ nhỏ; mở `.pptx` sạch, có `notes_slide` |
| **S1-11** | Chương | Tạo fixture lỗi & rà soát router | Tạo `fixture_slop_slide.pptx` cài sẵn các lỗi slop tiêu biểu, `expected_findings.json` và rà soát `router_cases.json` | S1-03 | `T3 29/12` | `evals/slide-slop/fixture_slop_slide.pptx`, `evals/slide-slop/expected_findings.json`, `evals/router_cases.json` | Mở PowerPoint thấy rõ các lỗi đã cài; dữ liệu kỳ vọng khớp fixture |
| **S1-12** | Huy | Xây dựng `pptx_adapter` & fallback | Triển khai `scripts/pptx_adapter.py` và phong cách mặc định `standard-clean` | S1-02 | `T4 30/12` | `scripts/pptx_adapter.py`, `styles/standard-clean.yaml`, `layouts/standard_clean.py` | Xuất `.pptx` fallback mở ổn định; cảnh báo khi có nội dung chưa được bố trí |
| **S1-13** | Minh | Đóng gói `academic-defense` | Viết `academic-defense.yaml` và `layouts/academic_defense.py` theo chuẩn học thuật | S1-08, S1-12 | `T4 30/12` | `styles/academic-defense.yaml`, `layouts/academic_defense.py`, `evals/academic_defense/` | Ngăn tràn chữ và công thức LaTeX thô; có slide phụ lục bảo vệ |
| **S1-14** | Nam | Kiểm tra & sửa lỗi slide | Viết `check_slide_slop.py` và `fix_slide_inplace.py` có tạo bản sao lưu `.bak` | S1-02, S1-11 | `T4 30/12` | `scripts/check_slide_slop.py`, `scripts/fix_slide_inplace.py` | Phát hiện lỗi slop trong fixture; khi sửa tạo `.bak` và giữ nguyên số liệu nguồn |
| **S1-15** | Bảo | Xuất file `speaker_notes.md` | Sinh file lời dẫn đồng bộ với `notes_slide` của bộ slide keynote | S1-10 | `T4 30/12` | `evals/slide-slop/speaker_notes_sample.md` | Nội dung lời dẫn khớp giữa `.pptx` và `.md` |
| **S1-16** | Chương | Xây dựng HTML Adapter & kiểm thử 3 tool | Hoàn thiện `html_adapter.py`, `templates/preview_base.html` cho các phong cách và kiểm thử `sync.py` trên 3 công cụ | S1-06, S1-12 | `T4 30/12` | `scripts/html_adapter.py`, `templates/preview_base.html`, `evals/sync_check_note.md` | Xuất preview `.html` ngoại tuyến bám sát từng phong cách; xác nhận chạy trên cả 3 công cụ |
| **S1-17** | Huy + Chương | Hoàn thiện `score_engine.py` | Xây dựng chấm điểm 3 tầng, gắn `sha256`, `category_cap`, Hard Gate và kiểm thử phân biệt bản sạch/bản lỗi | S1-14, S1-16 | `T5 31/12` | `core/score_engine.py`, `evals/run_evals.py`, `evals/score_cases/` | Phân biệt rõ bản sạch và bản lỗi; kích hoạt Hard Gate khi sai dữ kiện hoặc còn LaTeX thô |
| **S1-18** | Cả nhóm | Kiểm thử chéo & mở Draft PR | Kiểm thử chéo giữa các thành viên, rà lỗi hiển thị và mở Draft PR | S1-13..17 | `T5 31/12` | Nhánh riêng, PR | Đã khắc phục lỗi nghiêm trọng; `.pptx` và `.html` mở ổn định |
| **S1-19** | Huy + Cả nhóm | Merge & Demo Sprint 1 | Merge PR vào `main`, tổng duyệt và demo các phong cách `.pptx`, `.html` cùng luồng `FIX` | S1-18 | `T2 04/01` | `main` | Demo hoàn chỉnh, chốt nhận xét chuyển sang Sprint 2 |

---

### Sprint 2 — `report-slop` (`05/01/2027 – 11/01/2027`)

| Mã | Chủ trì | Tiêu đề | Chi tiết | Phụ thuộc | Hạn | File được phép sửa | DoD |
|---|---|---|---|---|---|---|---|
| **S2-01** | Huy | Khóa schema báo cáo | Định nghĩa `report_spec.schema.json` và cập nhật `style_registry.yaml` cho đầu ra báo cáo | S1-19 | `T3 05/01` | `schemas/report_spec.schema.json`, `contracts/style_registry.yaml` | Đủ trường dữ liệu nguồn, phong cách, biểu đồ và runbook |
| **S2-02** | Huy | Kiểm chứng dữ kiện & thumbnail | Viết `core/fact_grounder.py`, phong cách `standard-report` và `thumbnail.py` qua LibreOffice | S2-01 | `T5 07/01` | `core/fact_grounder.py`, `styles/standard-report.yaml`, `skills/slide-slop/scripts/thumbnail.py` | Trả trạng thái `PASS / MISMATCH / UNVERIFIED`; không lỗi khi thiếu LibreOffice |
| **S2-03** | Huy + Chương | Mở rộng `score_engine.py` | Bổ sung luật chấm điểm, `category_cap` và Hard Gate chống bịa dữ kiện cho báo cáo | S2-01, S2-06 | `T5 07/01` | `core/score_engine.py`, `evals/report-slop/score_cases/` | Bắt lỗi bịa số liệu hoặc liên kết ảo rõ ràng |
| **S2-04** | Chương | Xây dựng báo cáo HTML | Tạo `report_base.html` và `render_report_html.py` cho cả 3 phong cách và fallback | S2-01 | `T5 07/01` | `skills/report-slop/templates/report_base.html`, `scripts/render_report_html.py` | Hiển thị báo cáo ngoại tuyến, tách riêng khung biểu đồ theo đơn vị đo |
| **S2-05** | Minh | Tạo spec & mẫu báo cáo lỗi | Soạn `skills/report-slop/SKILL.md`, `sample_report_slop.md` và thư mục `evidence_dir/` | — | `T3 05/01` | `skills/report-slop/SKILL.md`, `evals/report-slop/sample_*` | Có đủ dữ liệu đối chiếu và các lỗi slop báo cáo điển hình |
| **S2-06** | Minh | Kiểm tra báo cáo & `academic-vn` | Viết `check_report_slop.py`, `check_figure.py` và đóng gói `academic-vn` | S2-02, S2-05 | `T5 07/01` | `scripts/check_report_slop.py`, `scripts/check_figure.py`, `styles/academic-vn.yaml` | Phát hiện số liệu lệch nguồn, liên kết ảo, biểu đồ sai thang đo/chồng chữ; gắn `UNVERIFIED` khi thiếu bằng chứng |
| **S2-07** | Nam | Đóng gói `jp-horensou` & runbook | Tạo `jp-horensou.yaml`, viết `verify_runbook.py` và mẫu `runbook.md` | S2-01 | `T5 07/01` | `styles/jp-horensou.yaml`, `scripts/verify_runbook.py`, `evals/report-slop/runbook.md` | Đúng cấu trúc Ho-Ren-So; phát hiện lệnh nguy hiểm thiếu cảnh báo và thiếu bước xác minh/hoàn tác |
| **S2-08** | Bảo | Module Mermaid & `visual-brief` | Triển khai `mermaid_adapter.py`, `diagram_planner.py` và đóng gói `visual-brief` | S2-01 | `T5 07/01` | `scripts/mermaid_adapter.py`, `scripts/diagram_planner.py`, `styles/visual-brief.yaml`, `evals/diagram_gate/` | Kiểm tra cú pháp và đối chiếu nguồn cho sơ đồ báo cáo |
| **S2-09** | Cả nhóm | Kiểm thử chéo & mở Draft PR | Kiểm thử chéo, chạy `evals/run_evals.py` và mở Draft PR | S2-02..08 | `T6 08/01` | Nhánh riêng, PR | Đã xử lý các lỗi nghiêm trọng, không tự bịa bù dữ kiện |
| **S2-10** | Huy + Cả nhóm | Merge & Demo Sprint 2 | Merge PR và demo các báo cáo `.md/.html`, `runbook.md` và sơ đồ | S2-09 | `T2 11/01` | `main` | Demo hoàn chỉnh, sẵn sàng sang Sprint 3 |

---

### Sprint 3 — `text-slop` (`12/01/2027 – 18/01/2027`)

| Mã | Chủ trì | Tiêu đề | Chi tiết | Phụ thuộc | Hạn | File được phép sửa | DoD |
|---|---|---|---|---|---|---|---|
| **S3-01** | Huy | Khóa schema text & `fix_guard` | Chốt `text_spec.schema.json`, cập nhật `style_registry.yaml`, viết `core/fix_guard.py` và `vn-tech-direct` | S2-10 | `T4 13/01` | `schemas/text_spec.schema.json`, `contracts/style_registry.yaml`, `core/fix_guard.py`, `styles/vn-tech-direct.yaml` | Đủ cấu trúc ngôn ngữ/loại văn bản; có cơ chế sao lưu và bảo toàn dữ kiện |
| **S3-02** | Huy + Chương | Mở rộng `score_engine.py` | Bổ sung luật chấm văn mẫu, mật độ emoji và Hard Gate bảo toàn thông tin | S3-01, S3-05 | `T5 14/01` | `core/score_engine.py`, `evals/text-slop/score_cases/` | Kích hoạt Hard Gate khi làm sai lệch số liệu, ngày tháng, tiền tệ hoặc phủ định |
| **S3-03** | Chương | Trang so sánh `text_diff.html` | Xây dựng giao diện đánh dấu cụm từ AI và so sánh Trước/Sau giữa các phong cách | S3-05 | `T5 14/01` | `skills/text-slop/templates/text_diff.html`, `scripts/render_text_diff.py` | Mở ngoại tuyến, thể hiện rõ phần đã phát hiện và chỉnh sửa |
| **S3-04** | Bảo | Tạo spec & mẫu văn bản lỗi | Viết `skills/text-slop/SKILL.md` và chuẩn bị mẫu `README`, email VN, proposal VN–JP có lỗi slop | — | `T3 12/01` | `skills/text-slop/SKILL.md`, `evals/text-slop/sample_*` | Đủ ngữ liệu tiếng Việt, Anh, Nhật và lỗi lệch dữ kiện song ngữ |
| **S3-05** | Bảo | Kiểm tra văn mẫu & `en-plain-crisp` | Viết `check_text_slop.py`, đóng gói `en-plain-crisp` và bộ test bảo toàn dữ kiện | S3-01, S3-04 | `T5 14/01` | `scripts/check_text_slop.py`, `styles/en-plain-crisp.yaml`, `evals/text-slop/test_invariants.py` | Giảm văn mẫu sáo rỗng và bảo toàn thông tin bất biến khi viết lại |
| **S3-06** | Nam | Đối chiếu VN–JP & `jp-keigo-business` | Viết `cross_lang_audit.py`, `glossary_vn_en_jp.yaml` và đóng gói `jp-keigo-business` | S3-01, S3-04 | `T5 14/01` | `scripts/cross_lang_audit.py`, `contracts/glossary_vn_en_jp.yaml`, `styles/jp-keigo-business.yaml` | Phát hiện lệch thuật ngữ, ngày tháng, số liệu giữa bản dịch VN–JP |
| **S3-07** | Minh | Đóng gói `academic-paper` | Viết `academic-paper.yaml` và mẫu đối chiếu giọng văn học thuật | S3-01 | `T5 14/01` | `styles/academic-paper.yaml`, `evals/text-slop/academic_paper/` | Văn phong khách quan, loại bỏ tính từ phóng đại và thiếu dẫn chứng |
| **S3-08** | Cả nhóm | Kiểm thử chéo & mở Draft PR | Kiểm thử chéo, chạy `evals/run_evals.py` và mở Draft PR | S3-02..07 | `T6 15/01` | Nhánh riêng, PR | Đạt yêu cầu khử giọng AI và bảo toàn dữ kiện |
| **S3-09** | Huy + Cả nhóm | Merge & Demo Sprint 3 | Merge PR và demo 3 phong cách văn bản, đối chiếu VN–JP và `text_diff.html` | S3-08 | `T2 18/01` | `main` | Demo hoàn chỉnh, chuyển sang Sprint 4 |

---

### Sprint 4 — `code-slop` (`19/01/2027 – 25/01/2027`)

| Mã | Chủ trì | Tiêu đề | Chi tiết | Phụ thuộc | Hạn | File được phép sửa | DoD |
|---|---|---|---|---|---|---|---|
| **S4-01** | Huy | Khóa schema code & Allowlist Guard | Chốt `code_spec.schema.json`, hoàn thiện Allowlist/Denylist trong `core/fix_guard.py` và `standard-pr` | S3-09 | `T4 20/01` | `schemas/code_spec.schema.json`, `core/fix_guard.py`, `styles/standard-pr.yaml` | Ngăn chặn sửa file ngoài phạm vi cho phép và ghi nhật ký thao tác |
| **S4-02** | Huy + Chương | Mở rộng `score_engine.py` | Bổ sung luật chấm điểm và Hard Gate cho lộ secret, lệnh nguy hiểm và vượt Allowlist | S4-01, S4-05 | `T5 21/01` | `core/score_engine.py`, `evals/code-slop/score_cases/` | Kích hoạt Hard Gate khi gặp lỗi bảo mật hoặc vi phạm phạm vi |
| **S4-03** | Chương | Báo cáo `audit_report.html` & mẫu PR | Render danh sách lỗi theo mức độ kèm vị trí `file:dòng`, hướng hoàn tác và mẫu `pr_description.md` | S4-01 | `T5 21/01` | `skills/code-slop/templates/audit_report.html`, `scripts/render_audit_html.py` | Trình bày rõ bằng chứng kiểm thử thật, không đánh dấu khống |
| **S4-04** | Chương + Huy | Dùng thử thực tế | Tổ chức phiên dùng thử trên bài toán thực tế, ghi nhận `user_trial_notes.md` và chỉnh sửa các bất tiện | S4-02, S4-03 | `T6 22/01` | `evals/code-slop/user_trial_notes.md` | Ghi nhận phản hồi và xử lý các cảnh báo sai gây phiền |
| **S4-05** | Bảo | Quét lỗi code & `junior-clean` | Viết `skills/code-slop/SKILL.md`, `check_code_slop.py` và đóng gói `junior-clean` | S4-01 | `T5 21/01` | `skills/code-slop/SKILL.md`, `scripts/check_code_slop.py`, `styles/junior-clean.yaml` | Phát hiện lộ secret, lệnh nguy hiểm, mã chết, file rác, chú thích thừa và mock giả |
| **S4-06** | Nam | `jp-enterprise-strict` & fixture repo | Viết `jp-enterprise-strict.yaml` và phối hợp dựng repo mẫu cài lỗi | S4-01 | `T5 21/01` | `styles/jp-enterprise-strict.yaml`, `evals/code-slop/fixture_repo/` | Kiểm soát chặt kiểu dữ liệu và log an toàn; repo mẫu có unit test |
| **S4-07** | Minh | `academic-reproducible` & fixture repo | Viết `academic-reproducible.yaml` và phối hợp dựng repo mẫu cài lỗi | S4-01 | `T5 21/01` | `styles/academic-reproducible.yaml`, `evals/code-slop/fixture_repo/` | Ngăn hardcode metric và thiếu thông tin tái lập kết quả |
| **S4-08** | Cả nhóm | Kiểm thử chéo & mở Draft PR | Kiểm thử chéo, chạy bộ test hồi quy trên repo mẫu và mở Draft PR | S4-02..07 | `T6 22/01` | Nhánh riêng, PR | Phát hiện tốt lỗi slop, test pass sau khi sửa, tuân thủ Allowlist |
| **S4-09** | Huy + Cả nhóm | Merge & Demo Sprint 4 | Merge PR và demo quét/sửa repo mẫu, `audit_report.html` và phản hồi dùng thử | S4-08 | `T2 25/01` | `main` | Demo hoàn chỉnh, chuyển sang Sprint 5 |

---

### Sprint 5 — `frontend-slop` (`26/01/2027 – 01/02/2027`)

| Mã | Chủ trì | Tiêu đề | Chi tiết | Phụ thuộc | Hạn | File được phép sửa | DoD |
|---|---|---|---|---|---|---|---|
| **S5-01** | Chương | Khóa schema UI & màn hình lỗi mẫu | Chốt `ui_spec.schema.json`, `skills/frontend-slop/SKILL.md` và dựng giao diện mẫu chứa lỗi slop | S4-09 | `T3 26/01` | `schemas/ui_spec.schema.json`, `skills/frontend-slop/SKILL.md`, `evals/frontend-slop/dashboard_slop/` | Tái hiện rõ các lỗi giao diện AI thường gặp |
| **S5-02** | Chương | Viết `check_ui_slop.py` | Quét màu ngoài token, hiệu ứng cấm, SVG lỗi, trạng thái tải/rỗng/lỗi, phân trang và bố cục mobile | S5-01 | `T4 27/01` | `skills/frontend-slop/scripts/check_ui_slop.py` | Phát hiện chính xác lỗi trên HTML/CSS/Tailwind/React |
| **S5-03** | Huy + Chương | Hoàn thiện `score_engine` & evals tổng | Chốt chấm điểm `frontend-slop`, hợp nhất `evals/run_evals.py` cho cả 5 đầu ra và đóng gói `product-clean` | S5-02 | `T5 28/01` | `core/score_engine.py`, `evals/run_evals.py`, `styles/product-clean.yaml` | Một lệnh chạy kiểm thử toàn hệ thống; giao diện chuẩn token và không vỡ mobile |
| **S5-04** | Nam | Đóng gói `jp-dense-portal` | Tạo `jp-dense-portal.yaml` và giao diện mẫu nhiều thông tin có lưới rõ ràng | S5-01, S5-02 | `T5 28/01` | `styles/jp-dense-portal.yaml`, `evals/frontend-slop/jp_dense_portal/` | Dễ tra cứu, độ tương phản tốt, giữ nguyên logic nghiệp vụ |
| **S5-05** | Minh | Đóng gói `academic-clean` | Tạo `academic-clean.yaml` và giao diện mẫu tối giản không nhãn thừa | S5-01, S5-02 | `T5 28/01` | `styles/academic-clean.yaml`, `evals/frontend-slop/academic_clean/` | Loại bỏ badge/ghi chú AI dư thừa, phân cấp chữ rõ ràng |
| **S5-06** | Bảo | Đóng gói `western-editorial` | Tạo `western-editorial.yaml` và giao diện mẫu ưu tiên typography và khoảng thở | S5-01, S5-02 | `T5 28/01` | `styles/western-editorial.yaml`, `evals/frontend-slop/western_editorial/` | Đúng quy tắc màu nhấn và hiển thị ổn định trên mobile |
| **S5-07** | Cả nhóm | Kiểm thử tổng hợp trên 3 công cụ | Chạy một dự án mẫu qua toàn bộ 5 nhóm đầu ra trên Claude Code, Codex và Antigravity | S5-03..06 | `T6 29/01` | Nhánh riêng, PR | Luồng chống slop vận hành xuyên suốt trên cả 3 công cụ |
| **S5-08** | Huy + Cả nhóm | Merge & Demo tổng | Merge PR, tổng duyệt và trình chiếu toàn bộ sản phẩm | S5-07 | `T2 01/02` | `main` | Demo thành công cả 5 nhóm đầu ra và các phong cách |

---

### Đóng dự án (`02/02/2027 – 03/02/2027`)

| Mã | Chủ trì | Tiêu đề | Chi tiết | Hạn | DoD |
|---|---|---|---|---|---|
| **F-01** | Huy + Chương | Hoàn thiện tài liệu & rà soát bảo mật | Cập nhật `README.md`, hướng dẫn bổ sung phong cách mới và kiểm tra an toàn mã nguồn nội bộ | `T3 02/02` | Người dùng mới có thể cài đặt và sử dụng theo tài liệu |
| **F-02** | Huy | Phát hành phiên bản `v1.0.0` | Tạo tag `v1.0.0`, dọn nhánh cũ và kiểm tra CI xanh | `T3 02/02` | Repo bàn giao sạch và ổn định |
| **F-03** | Cả nhóm | Tổng kết & đánh giá | Tổng hợp kết quả theo ticket/PR trên `main` và chốt backlog `v1.1` | `T4 03/02` | Hoàn tất báo cáo đánh giá cuối khóa |

---

## 4. Backlog sau `v1.0`

- Phong cách `consulting-mbb`
- Bộ brand kits mở rộng
- Xuất slide qua Chromium (`html2pptx`)
- Công thức PowerPoint dạng chỉnh sửa trực tiếp (OMML)
- Tích hợp API Figma/Canva
