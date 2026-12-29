# Sprint 1 — `slide-slop` (`28/12/2026 – 04/01/2027`)

> **Số ngày làm việc:** 5 ngày (`T2 28/12` làm bù cho `T6 01/01` nghỉ Tết Dương lịch)  
> **Đầu ra chính:** `slide-slop` (file `.pptx` chính và preview `.html` ngoại tuyến cho 3 phong cách cùng bản fallback)  
> **Tài liệu liên quan:** [WBS](../02_planning/wbs.md) · [Master Schedule](../02_planning/master_schedule.md) · [Kế hoạch 5 người](../02_planning/team_plan.md)

---

## 1. Phân vai

| Thành viên | Vai trò | Phạm vi phụ trách Sprint 1 |
|---|---|---|
| Nguyễn Đình Huy | Leader | Repo/CI, schema, `style-router`, `pptx_adapter`, `standard-clean`, phối hợp `score_engine`, review/merge & Demo |
| Nguyễn Văn Chương | Dev | Đặc tả I/O preview HTML, fixture lỗi, `html_adapter.py`, kiểm thử 3 công cụ, phối hợp `score_engine` |
| Nguyễn Bá Nam | Dev | Đặc tả I/O `jp-corporate`, `SKILL.md`, `jp-corporate`, `check_slide_slop.py`, `fix_slide_inplace.py` |
| Lê Minh | Dev | Đặc tả I/O `academic-defense`, dữ liệu nguồn dùng chung, `render_math_png.py`, `academic-defense` |
| Phan Gia Bảo | Dev | Đặc tả I/O `western-keynote`, `western-keynote`, `speaker_notes.md` |

---

## 2. Danh sách ticket theo ngày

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

## 3. Tiêu chí nghiệm thu Sprint 1 (chống slop)

- **Phòng ngừa (`GUARD`):** Ngăn tạo slide nhồi chữ, cỡ chữ quá nhỏ, hiệu ứng gradient cấm, thiếu trích dẫn nguồn, tràn khung chữ và công thức LaTeX thô; giữ đúng đặc trưng của từng phong cách.
- **Khắc phục (`FIX`):** Phát hiện và xử lý các lỗi slop trên file `.pptx` có sẵn; luôn tạo bản sao lưu `.bak` và giữ nguyên số liệu nguồn.
- **Kiểm chứng:** Bộ điều hướng chọn đúng phong cách khi yêu cầu rõ ràng và hỏi lại khi mơ hồ; `score_engine.py` phân biệt rõ bản sạch và bản lỗi, kích hoạt Hard Gate khi sai dữ kiện hoặc còn LaTeX thô.
- **Hiển thị:** Các file `.pptx` và preview `.html` mở ổn định, hiển thị đúng tiếng Việt và tiếng Nhật.

---

## 4. Kịch bản Demo `T2 04/01`

- Trình bày luồng `Style Router → slide_spec.json → PPTX / HTML`.
- Demo bộ điều hướng với prompt rõ ràng và prompt mơ hồ.
- Mở song song các bản `.pptx` và preview `.html` từ cùng dữ liệu nguồn.
- Chạy `FIX` trực tiếp trên `fixture_slop_slide.pptx`, kiểm tra sao lưu `.bak` và kết quả `score_engine.py`.
