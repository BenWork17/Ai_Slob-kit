# Custom Hóa Kit Chuyên Diagram Cho `slide-slop` (Primary Kit + Cherry-Pick + Trải Nghiệm Người Dùng)

> **Ngày chốt:** `28/12/2026`  
> **Quyết định kiến trúc:** Dùng **Mermaid (`mermaid-js`) làm kit chính (grammar/IR)** + mô hình compiler native PPTX kiểu `parse_mermaid() → AST mutable → compile_diagram()`; tích hợp theo hướng **clean-room port nội bộ** (`AGENTS.md` #4: 100% mã nguồn nội bộ, không import/download/chạy runtime hoặc package cộng đồng).  
> **Nguyên tắc:** Kit chính định hình cấu trúc và ngôn ngữ sơ đồ; repo chỉ giữ lớp custom (render native PPTX/HTML, brand/NDR theme, chống bịa, clarification, kiểm chứng) + cóp nhặt cơ chế tốt của các kit khác.

---

## 1. Vì Sao Chọn Mermaid Làm Kit Chính

| Tiêu chí | Mermaid (`mermaid-js`) | Vì sao phù hợp `slide-slop` |
|---|---|---|
| Vị trí trong repo | Đã được dùng sẵn trong `docs/ARCHITECTURE_ROUTER_AND_SKILLS.md`, nhắc trong `docs/WBS_ANTI_SLOP_KIT.md` và mô tả `skills/report-slop/SKILL.md` | Không tạo thêm chuẩn sơ đồ mới; tái sử dụng cho cả `report-slop` sau này |
| Khả năng agent | LLM/agent viết & sửa Mermaid ổn định nhất | Input có thể là block ` ```mermaid ` hoặc file `.mmd`; output cũng xuất `mermaid_source` để người dùng đọc/sửa như code |
| Grammar phủ đúng nhu cầu slide | `flowchart`/`graph`, `timeline`, `quadrantChart`, `xychart-beta` | Map trực tiếp sang 9 layout native: `diagram_flowchart`, `diagram_pipeline`, `diagram_flywheel`, `diagram_pillars`, `diagram_timeline`, `diagram_matrix`, `diagram_horizontal_bar`/`vertical_bar`, `diagram_funnel` |
| Accessibility & config | `accTitle`, `accDescr`, `classDef`, `style`, frontmatter `config.themeVariables`, `%%{init}%%` | Đọc metadata accessibility + ghi nhận theme/class; màu ngoài luôn bị thay bằng palette brand/NDR |
| Nhược điểm gốc | Runtime JS/Node/Chromium; xuất SVG/PNG không sửa được từng shape trong PPTX; màu mặc định dễ slop | Được xử lý ở lớp custom: **không chạy Mermaid JS**, tự parse IR bằng `mermaid_adapter.py` rồi biên dịch sang shape PowerPoint native |

**Mô hình compiler tham chiếu (chỉ học cơ chế, không copy mã):**
- `sci-gen/diagram-pptx` (MIT): `parse_mermaid()` → `MermaidDocument` (nodes, edges, classes, diagnostics, `to_dict`/`from_dict`) → `compile_diagram(slide, bounds, style)` xuất shape native + group.
- `mermaid2pptx` (MIT): bảng map shape cú pháp Mermaid sang PowerPoint autoshape, connector kiểu **glued** (`stCxn`/`endCxn`) bám shape, routing thẳng/elbow, tự xử lý hướng/flip.

**Custom nội bộ đã triển khai:**
- `skills/slide-slop/scripts/mermaid_adapter.py`: parser + AST `MermaidDocument` + `to_dict/from_dict` + chuyển đổi sang `milestones` / `matrix` / `pairs` / `steps` / `flywheel_nodes` / `pillars` / `flowchart` + emitter `emit_mermaid_from_draft()` sinh `mermaid_source` chuẩn cho mọi draft.
- Hỗ trợ cú pháp: `flowchart`/`graph` (shape syntax `[]`, `()`, `([])`, `[[]]`, `[()]`, `(())`, `((()))`, `{}`, `{{}}`, `[//]`, `[\\]`, `>]`; operators `-->`, `---`, `-.->`, `-.-`, `==>`, `===`, `<-->`, `--o`, `--x`, `-->|label|`, `-- text -->`; `subgraph`, `classDef`, `class`, `style`, `direction`), `timeline` (`title`, `section`, `period : event`), `quadrantChart` (`x-axis`, `y-axis`, `quadrant-1..4`, `point: [x, y]`), `xychart-beta` (`horizontal?`, `title`, `x-axis`, `y-axis`, `bar`, `line`).
- Custom extension hợp lệ dạng comment Mermaid: `%% visual: ...`, `%% center: ...`, `%% unit: ...`, `%% callout: ...`.

---

## 2. Ma Trận Cóp Nhặt Từ Các Kit Khác

| Kit nguồn | Cơ chế hay được học | Cách áp vào `slide-slop` | Thứ bị loại bỏ / xung đột |
|---|---|---|---|
| `sci-gen/diagram-pptx` | AST mutable có semantic ID, `diagnostics`, `to_dict/from_dict`, tách parse ↔ compile | `MermaidDocument` + `diagram_plan.json` có `mermaid_ir` (source, diagram_type, directives, diagnostics) | Không cài/thêm dependency `diagram-pptx` (AGENTS.md #4) |
| `mermaid2pptx` | Shape map Mermaid→autoshape; connector glue `stCxn`/`endCxn`; orthogonal routing | `layouts/diagram_engine.py`: `_FLOW_SHAPE_MAP`, `_set_connector_glue`, `_add_connector_styled` (solid/dotted/thick, arrow/circle/cross) | Không dùng CLI/Pyodide; glue chỉ áp cho shape họ rect để tránh lỗi connection index trên shape lạ |
| `coleam00/excalidraw-diagram-skill` | Vòng lặp render → soi overflow/overlap/arrow → tự sửa | Port thành kiểm tra offline EMU/bbox/overlap + `check_optional_libreoffice_render` (UNVERIFIED nếu thiếu) + eval 30+ ca; không cần Playwright/Chromium | Không mang phong cách nét tay sketch (trái chuẩn NDR/corporate) và không kéo headless browser |
| `D2 (Terrastruct)` | Kỷ luật spacing, theme/class inheritance, layout sạch | Nguyên tắc lưới 4pt/8pt, palette role, khoảng cách đều theo layer trong `diagram_flowchart` | Không kéo binary Go/Tala; không đổi grammar chính sang D2 |
| `Excalidraw` / `draw.io (mxGraph)` / `AntV X6–G6` | Anchor/port/waypoint cho cạnh, layered/radial layout, thư viện shape | `_boundary_point()` tính giao điểm biên theo shape (rect/diamond/ellipse), xếp lớp DAG có loại cạnh back-edge, radial flywheel bằng ARC thật | Không dùng XML `.excalidraw`/mxGraph cồng kềnh; không kéo JS engine |
| `overset` / `slidegauge` / `jinba` / `hallmark` / `aislop` *(đã nghiên cứu ở M4)* | 3 tầng gate Floor/Reflex/Finish, WCAG contrast ≥4.5:1, safe margin, Action Title, zero-gap, CI exit code | `check_anti_fabrication.py --strict`, `diagram_engine` contrast/safe-margin/fit, hard gate 59 BLOCKED | Không phụ thuộc LibreOffice/poppler bắt buộc; giữ chuẩn điểm `core/score_engine.py` |

---

## 3. Ma Trận Xung Đột & Cách Xử Lý

| # | Xung đột | Kit ngoài | Repo `anti-slop-kit` | Cách xử lý |
|---:|---|---|---|---|
| 1 | Runtime | Mermaid JS cần Node/Chromium | Python 3.13 offline Windows | Không gọi Mermaid runtime; parse + dựng shape native bằng `python-pptx` |
| 2 | Đầu ra | Mermaid xuất SVG/PNG/PDF (ảnh tĩnh) | Bắt buộc PPTX native chỉnh sửa từng shape | `diagram_engine.py` biên dịch AST sang MSO autoshape + connector + text frame |
| 3 | Chuỗi cung ứng | Package MIT cộng đồng (`diagram-pptx`, `mermaid2pptx`) | `AGENTS.md` #4: 100% mã nội bộ | Clean-room port cơ chế, ghi nguồn tham chiếu; không import/download code ngoài |
| 4 | Màu sắc | Mermaid `themeVariables`/`classDef` cho phép màu tím, gradient | `ban_purple_gradients`, WCAG AA, palette brand/NDR | Override 100% màu; màu ngoài/slop bị ghi diagnostic `MM-STYLE-OVERRIDE` (`SLIDE-DIAG-04`) |
| 5 | Loại sơ đồ | Mermaid có sequence/gantt/pie/architecture-beta/mindmap | Slide chỉ có 9 layout native | Diagnostic `MM-UNSUPPORTED-01` → clarification `chart_type` chặn xuất bản cho tới khi người dùng chọn loại tương đương |
| 6 | `xychart-beta` line | Mặc định vẽ đường xu hướng | `NO_EXTRAPOLATION` cấm ngoại suy | Line series ghi warning, chỉ cho phép bar; line-only/multi-series → clarification |
| 7 | Mật độ flowchart | Mermaid vẽ đồ thị tùy ý nhiều nút | Tối đa 5–6 nút/slide | Planner chặn >6 nút bằng clarification `too_many_categories` |
| 8 | Thẩm mỹ mặc định | Mermaid mặc định xanh/tím, bo góc, chữ nhỏ | NDR-2026: phẳng, lưới 8pt/4pt, 0-gap, chữ ≥ tiêu chuẩn style | Palette + geometry của `diagram_engine` đè lên style Mermaid |

---

## 4. Trải Nghiệm Người Dùng Đã Khóa Vào Lớp Custom

1. **NDR-2026 & kỷ luật hình học:** lưới 4pt/8pt, lề đối xứng `0.55–0.70in`, connector chạm khít biên nút (0-gap), flywheel dùng `MSO_SHAPE.ARC` thật (không dây cung bát giác), thẻ phẳng không bóng/bo góc rối, icon vector ngữ nghĩa không dùng ô vuông trang trí lặp lại, flow rail mảnh không viền.
2. **Chống slop thị giác:** 0 `<a:gradFill>`, 0 CSS gradient, 0 glow, 0 emoji, 0 raw LaTeX, contrast WCAG AA ≥ 4.5:1 trên mọi text/fill; tự động `darken_for_contrast` trên nền sáng.
3. **Chống bịa dữ kiện (`SLIDE-FACT-*`, `SLIDE-DIAG-*`):** mọi node/cạnh/năm/nhãn trục/điểm quadrant/giá trị bar trong sơ đồ phải truy từ Mermaid source hoặc `evidence_dir`; chặn tự chuyển `%` khi thiếu tổng, chặn trục `Indexed Units / x100`, chặn tự nối quan hệ ngoài nguồn; thiếu `evidence_dir` → gắn `[UNVERIFIED]`.
4. **Clarification giữa luồng:** Mermaid lỗi cú pháp, loại chưa hỗ trợ, line-only, thiếu số liệu/đơn vị/trục/center, mâu thuẫn input–evidence, tie điểm, >6 mục, thiếu `surface_mode` → ghi `.anti-slop/clarifications.json` và dừng `CẦN XÁC NHẬN TRƯỚC KHI RENDER` nếu `blocking: true`.
5. **Thực chiến doanh nghiệp VN/JP:** Kaopiz `ndr-light-2026` trắng `#1A6EA6` (WCAG AA), hỏi `surface_mode` trước cho deck brand mới, font an toàn VN (`Arial`) / JP (`Yu Gothic`), `speaker_notes` 100%, Action Title trên slide doanh nghiệp, tiếng Việt/tiếng Nhật không vỡ dấu.

---

## 5. Sơ Đồ File Đã Điều Chỉnh Theo Kit Chính

```text
Input (text / MD có ```mermaid / .mmd / request JSON / CSV)
        │
        ▼
scripts/mermaid_adapter.py  [Mermaid primary IR — clean-room]
  parse_mermaid() → MermaidDocument (AST mutable + diagnostics + to_dict/from_dict)
  emit_mermaid_from_draft() → canonical mermaid_source cho mọi draft
        │
        ▼
scripts/diagram_planner.py  [Gate + Grounding]
  Complexity (7 tín hiệu >=45) → Suitability → Evidence cross-check
  → Clarification (.anti-slop/clarifications.json)
  → diagram_plan.json (kèm mermaid_ir + diagram_draft.mermaid_source)
  → inject_slide_into_spec() → slide_spec.json
        │
        ├──► layouts/diagram_engine.py  [Compiler PPTX native]
        │      diagram_flowchart (shape map + layered layout + connector glue)
        │      + 8 layout NDR-style (bar/timeline/pipeline/funnel/matrix/flywheel/pillars/table)
        │
        ├──► scripts/pptx_adapter.py + layouts/western_keynote.py  [Render PPTX]
        ├──► html/html_adapter.py + html/templates/preview_base.html [Preview HTML offline + SVG flowchart]
        └──► scripts/check_anti_fabrication.py  [Anti-fab + Mermaid syntax/style override check]
        │
        ▼
skills/slide-slop/evals/diagram_gate/run_diagram_gate_evals.py  [Regression + Mermaid + mutation gates]
```

---

## 6. Giới hạn & Phần Dư Đã Ghi Nhận (Không Giả Mạo)

- `mermaid_adapter.py` hỗ trợ tập con Mermaid phục vụ slide (`flowchart`, `timeline`, `quadrantChart`, `xychart-beta`); các loại khác báo lỗi rõ và hỏi người dùng thay vì render ảnh giả.
- Connector glue (`stCxn`/`endCxn`) chỉ đặt cho shape họ `rect` để tránh connection-site index khác nhau giữa các preset shape; các shape khác vẫn nối chính xác tới biên shape nhưng không tự re-route khi kéo tay trong PowerPoint.
- Kiểm tra ảnh render thật (LibreOffice/soffice hoặc PowerPoint COM) là optional hook; máy chưa có `soffice` trả `UNVERIFIED`, không báo pass ảo.
