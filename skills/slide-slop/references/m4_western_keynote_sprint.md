# Sprint 1 Workflow — M4 (Bảo · `western-keynote` + HTML Preview + Enterprise Brand)

> Nguồn chi tiết đối chiếu: `docs/SPRINT_1_DETAIL.md` (S1-15 → S1-19) và `docs/WBS_ANTI_SLOP_KIT.md` §2.0.

## 1. Phạm vi & Ticket Bảo (M4) phụ trách trong Sprint 1

| Ticket | Deliverable chính | File trong vùng M4 | Tiêu chí nghiệm thu (DoD) |
|---|---|---|---|
| **S1-15** | `html_adapter.py` + `html/templates/preview_base.html` | `skills/slide-slop/html/html_adapter.py`, `skills/slide-slop/html/templates/preview_base.html` | Xuất 1 file `.html` 16:9 tự chứa offline từ `slide_spec.json`; 0 external refs; 0 CSS gradient; nút Speaker Notes (`N`); `@media print` |
| **S1-16** | Phong cách & layout `western-keynote` | `skills/slide-slop/styles/western-keynote.yaml`, `skills/slide-slop/layouts/western_keynote.py`, `skills/slide-slop/brands/brand_logo_engine.py` | Đủ chuẩn 10/20/30 (≤ 25 từ/slide, font ≥ 30pt, `notes_slide` 100%); hỗ trợ mở rộng doanh nghiệp `corp_*` & `ndr_*` không sửa `pptx_adapter.py`; hỏi `surface_mode` sáng/tối |
| **S1-17** | Preview HTML 5 style + `speaker_notes.md` | `skills/slide-slop/html/html_adapter.py` | 1 lệnh xuất `.html` offline + `speaker_notes.md` sạch cho cả 5 style (`standard-clean`, `jp-corporate`, `academic-defense`, `consulting-mbb`, `western-keynote`) |
| **S1-18** | Test chéo `standard-clean` + bị M3 test ngược `western-keynote` | `skills/slide-slop/evals/western_keynote/` | Mở thật `.pptx` trên PowerPoint/Google Slides: không vỡ dấu VN/JP, không tràn chữ, 0 raw LaTeX; xác nhận preview `.html` khớp |
| **S1-19** | Phiếu I/O, Slop & Feature riêng cho `western-keynote` | `.anti-slop/S1-19_phieu_nop_western_keynote.md`, `skills/slide-slop/evals/western_keynote/S1-19_io_style_definition.yaml` | Nộp đủ trong sáng T2 28/12: style_id, ngôn ngữ/đối tượng, triggers Router, input/output mẫu 16:9, 8 lỗi slop bắt buộc, 3–5+ feature riêng |

## 2. Quy Tắc Bắt Buộc Khi Set Up Brand / Deck Mới

1. **Hỏi nền sáng hay nền tối (`surface_mode`):** nếu request / `brand` / `brand_kit` chưa chỉ định, **phải hỏi người dùng**:
   - `light`: toàn bộ slide nền sáng (`#FFFFFF` / `#F3F5F8`)
   - `dark`: toàn bộ slide nền tối (`#000000` / `#0B0D10`)
   - `mixed`: cover & closing nền tối, nội dung nền sáng
   - `auto`: theo `theme_preset` mặc định
2. **Không tự đoán** nếu thiếu thông tin phong cách/brand/citation; nếu thiếu số liệu đối chiếu → gắn `UNVERIFIED`, không bịa số.
3. **Không sửa file khóa chung:** `schemas/`, `contracts/`, `core/`, `kit-factory/`, `skills/slide-slop/scripts/pptx_adapter.py`; mọi file tạm/QA/demo ghi vào `.anti-slop/`.

## 3. Layout Families Đã Triển Khai Trong `western_keynote.py`

- **Keynote thuần (10/20/30):** `cover`, `statement`, `hero_metric`, `pillars`, `metric_compare`, `cta` (nền tối `#0B0D10`, 100% text ≥ 30pt, ≤ 25 từ/slide).
- **Corporate Enterprise (`corp_*`):** `corp_cover`, `corp_executive_summary`, `corp_bento`, `corp_problem_solution`, `corp_market_funnel`, `corp_architecture`, `corp_kpi_dashboard`, `corp_matrix`, `corp_closing_cta` (hỗ trợ preset `enterprise-minimal-light`, `nvidia-gtc-dark`, `apple-bento-dark`, `microsoft-fluent-light`).
- **NDR-2026 (`ndr_*`, chuẩn deck công bố doanh nghiệp):** `ndr_cover`, `ndr_profile`, `ndr_platform`, `ndr_stack`, `ndr_flywheel`, `ndr_chart`, `ndr_highlights`, `ndr_closing` (hỗ trợ cả nền tối `ndr-dark-2026` và nền trắng `ndr-light-2026`; tiêu đề giữa 26.5pt, logo cover góc trên-trái + nội dung góc dưới-phải, sơ đồ nối khép kín trên lưới 8pt).
- **Khuyến nghị mặc định cho doanh nghiệp Việt Nam / Kaopiz:** `theme_preset: ndr-light-2026` + `surface_mode: light` (nền trắng `#FFFFFF`, thẻ `#F5F8FC`, viền `#D8E2EC`, chữ `#111827`, nhấn `#1A6EA6` đạt WCAG AA 5.5:1 trên trắng).

### Quy Tắc Chất Lượng Layout (chốt sau rà soát 28/12)

1. **Logo thu gọn chuẩn:** dùng compact mark `logo_icon.png` (K tròn chính thức, không cắt giữa chữ) cho cover/emblem/profile watermark; giữ logo chữ đầy đủ `logo_light_bg.png` / `logo_dark_bg.png` ở góc trên-trái cover và góc dưới-phải nội dung.
2. **`ndr_stack` (5 trụ cột):** bắt buộc dùng icon vector ngữ nghĩa đúng từng trụ (`ai` mạng neural, `cloud` đám mây + mũi tên deploy, `product` cửa sổ ứng dụng, `security` khiên + dấu tích, `talent` nhóm người); không dùng ô vuông đồng dạng vô nghĩa ("nhựa"); không bọc khung phụ đề rỗng lớn — dùng thanh flow rail mảnh không viền, căn thẳng dưới từng thẻ, kèm capability tags trong thẻ để lấp khoảng trống cân đối.
3. **`ndr_flywheel`:** dùng hình cung tròn nguyên bản `MSO_SHAPE.ARC` với `adj1/adj2` chuẩn hóa trong `[0, 360)` và `tailEnd` tam giác — tuyệt đối không nối 3 đoạn thẳng thành bát giác; nút tròn có viền và chấm tâm đặt đúng trên vòng.
4. **`ndr_chart`:** biểu đồ cột ngang có lưới dọc, mỗi cột hiển thị rõ **nhãn + giá trị thực + đơn vị** có thể đối chiếu nguồn; **cấm** trục "Indexed Units / x100" gây mơ hồ và **cấm** mũi tên/đường trend nối giữa các cột không cùng chuỗi số.
5. **Tương phản nền sáng:** mọi màu chữ/nhấn trên nền trắng phải đạt WCAG AA ≥ 4.5:1 (tự động làm sẫm màu accent bằng `darken_for_contrast`); nền tối giữ nguyên lựa chọn nếu người dùng đổi `surface_mode: dark`.

## 4. Lệnh Kiểm Chứng Bắt Buộc Trước Khi Nghiệm Thu

```powershell
python kit-factory/validate_kits.py
python evals/run_evals.py
python skills/slide-slop/scripts/pptx_adapter.py --spec <slide_spec.json> --out <out.pptx>
python skills/slide-slop/html/html_adapter.py --spec <slide_spec.json> --out-html <out.html> --out-notes <speaker_notes.md>
python .anti-slop/m4_customization/verify_m4_customization.py
python .anti-slop/kaopiz_ndr/compare_kaopiz_vs_nvidia.py
```
