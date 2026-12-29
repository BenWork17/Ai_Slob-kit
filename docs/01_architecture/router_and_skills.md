# Kiến Trúc Skill, Định Nghĩa Đầu Vào & Bộ Điều Hướng Phong Cách (`Style Router`)

> **Mục đích:** Làm chuẩn thiết kế kỹ thuật duy nhất cho **LEAD (Điều phối)** và cả 4 thành viên khi xây dựng `anti-slop-kit`, đảm bảo mọi Skill đều có **cấu trúc giống hệt nhau**, **đầu vào rõ ràng có kiểm tra hợp lệ**, và **tự động định tuyến đúng phong cách**.  
> **Xem thêm:** [Thuật ngữ chung](./glossary.md) · [ADR 0001 — Zone-Based Layout](../04_decisions/0001_declarative_zone_layout.md)

---

## 1. Luồng Kiến Trúc Tổng Thể (Bộ Điều Hướng Đứng Trước Mọi Skill)

```mermaid
flowchart TD
    U["Input người dùng<br/>(prompt / file / thư mục)"] --> V["1. Input Validator<br/>(core/validate_input.py)"]
    V -->|"Thiếu trường bắt buộc<br/>hoặc file không tồn tại"| ASK["Hỏi lại đúng trường thiếu<br/>(KHÔNG tự đoán bừa)"]
    V -->|"Hợp lệ"| R["2. STYLE ROUTER<br/>(style-router / core/route_request.py)"]
    R -->|"Không rõ phong cách<br/>(confidence < 0.70)"| DIS["Disambiguation Gate<br/>(Gợi ý Top 2–3 Style Pack cho user chọn)"]
    DIS -->|"User chọn"| LOCK["Khóa Routing Plan<br/>(.anti-slop/routing_plan.json)"]
    R -->|"Rõ phong cách<br/>(confidence >= 0.70)"| LOCK

    LOCK --> M{"Mode?"}
    M -->|"GUARD (Tạo mới)"| G["Nạp Style Pack + Shared Contracts<br/>-> Plan/Token -> Sinh mới -> Self-Check"]
    M -->|"FIX (Sửa đồ có sẵn)"| F["Backup -> Scan lỗi -> Score Trước<br/>-> @Người làm duyệt -> Sửa có diff"]

    G --> CORE["3. Skill Output được chọn<br/>(slide / report / text / code / frontend)"]
    F --> CORE

    CORE --> VER["4. Re-scan + Fact Grounding + Preserve Invariants<br/>(core/fact_grounder.py + score_engine.py)"]
    VER --> OUT["5. Output sạch + Báo cáo .anti-slop/<br/>(Slop Score Trước/Sau + Diff + Rollback)"]
```

---

## 2. Định Nghĩa Đầu Vào Chuẩn (`request.schema.json`)

| Trường | Bắt buộc? | Giá trị hợp lệ | Hành vi khi thiếu / sai |
|---|:---:|---|---|
| `mode` | **Có** | `GUARD` \| `FIX` | Nếu có file sẵn → gợi ý `FIX`; chưa có → gợi ý `GUARD`; mơ hồ → hỏi lại |
| `output_type` | **Có** | `slide` \| `report` \| `text` \| `code` \| `frontend` \| `auto` | Nếu `auto`, suy ra từ đuôi file hoặc hỏi lại |
| `target_path` *(khi `FIX`)* | **Có khi `FIX`** | Đường dẫn file/thư mục tồn tại thật | Báo lỗi ngay + không chạy tiếp |
| `brief` *(khi `GUARD`)* | **Có khi `GUARD`** | Yêu cầu nội dung/mục tiêu tạo mới | Hỏi tối thiểu 1 câu lấy nội dung cốt lõi |
| `style_id` | Tùy chọn | Mã style trong `style_registry.yaml` hoặc `auto` | `auto` → Router chấm điểm; `< 0.70` → hiện Top 2–3 lựa chọn |
| `language` | Tùy chọn | `vi` \| `en` \| `ja` \| `multi` | Mặc định `vi` |
| `evidence_dir` | Tùy chọn | Thư mục CSV/JSON/log/ảnh thật | Thiếu thì gắn `UNVERIFIED` |
| `protected_rules` | Có mặc định | Cờ bảo toàn `preserve_*` | Luôn bật mặc định ở chế độ `FIX` |

---

## 3. Bộ Điều Hướng (`core/route_request.py`)

1. **Explicit override:** Có `style_id` hợp lệ → chọn ngay (`confidence = 1.0`).
2. **Hard rule matching:** Khớp `output_type`, `language` (`+0.25`), `triggers` (từ khóa đầu `+0.50`, mỗi từ thêm `+0.12`, trần `+0.75`), trừ `-0.50` nếu dính `anti_triggers`.
3. **Rẽ nhánh:** `top_score >= 0.70` và cách vị trí #2 `>= 0.15` → `ROUTED`; ngược lại → `DISAMBIGUATE` (hỏi Top 2–3 style).

---

## 4. Ma Trận Phân Vai & Phong Cách Xuyên Suốt 5 Sprint (`Style Registry`)

| Output (mỗi Sprint cả 5 người cùng làm) | **Nguyễn Đình Huy** *(LEAD · Fallback)* | **Nguyễn Bá Nam** *(Nhật)* | **Lê Minh** *(Học thuật)* | **Phan Gia Bảo** *(Keynote / Âu–Mỹ)* | **Nguyễn Văn Chương** *(HTML / Trực quan / FE cho cả 3 style)* |
|---|---|---|---|---|---|
| **1. Slide** *(S1 · PPTX chính + HTML)* | `standard-clean` + ZonePlan | `jp-corporate` | `academic-defense` | `western-keynote` | `html_adapter.py` + preview HTML **3 style** + fixture 8 lỗi |
| **2. Báo cáo & Chart** *(S2)* | `standard-report` | `jp-horensou` | `academic-vn` | `visual-brief` | `report.html` + chart SVG/HTML **3 style** |
| **3. File Text** *(S3)* | `vn-tech-direct` | `jp-keigo-business` | `academic-paper` | `en-plain-crisp` | `text_diff.html` so sánh Trước/Sau **3 style** |
| **4. Code & PR** *(S4)* | `standard-pr` | `jp-enterprise-strict` | `academic-reproducible` | `junior-clean` | `audit_report.html` + dùng thử 30 phút |
| **5. Code FE / UI** *(S5)* | `product-clean` | `jp-dense-portal` | `academic-clean` | `western-editorial` | Chủ trì Frontend `frontend-slop` cho **3 style** |

*(Style `consulting-mbb` được đưa về backlog sau `v1.0`.)*

---

## 5. Kiến Trúc `skills/slide-slop/` & `pptx_adapter.py` (Declarative Zones)

- **Ưu tiên thông số (3 lớp):** `spec.brand.*` *(user override)* > `styles/<style_id>.yaml` (`layout_defaults`) > fallback an toàn của adapter.
- **Declarative Zone Engine** *(theo [ADR 0001](../04_decisions/0001_declarative_zone_layout.md))*:
  - Mỗi file `layouts/<style_id>.py` **chỉ** viết `build_plan(slide, style) -> ZonePlan(template, slots)` — khai báo *nội dung nào nằm ở vùng nào*.
  - `pptx_adapter.py` tự tính tọa độ từ `ZONE_TEMPLATES`, áp cỡ chữ/màu, kiểm tra tràn chữ (`estimate_text_overflow`) và **cảnh báo `unrendered content`** nếu slide có nội dung mà chưa được gán vào vùng nào.
- **Tiêu chí chấm điểm khách quan 3 tầng (`core/score_engine.py`):**
  1. **Hard Gates** → khóa trần `≤ 59` (`BLOCKED`) nếu sai/bịa số liệu, raw LaTeX, lộ secret, mất dữ kiện.
  2. **Script Checks (~65 điểm)** → rule tĩnh có `category_cap`.
  3. **Blind AI-Judge (~35 điểm)** → thang `0/1/2` bắt buộc trích dẫn bằng chứng.
  - Ngưỡng: `90–100 READY` · `75–89 ACCEPTABLE` · `60–74 NEEDS_FIX` · `< 60 BLOCKED`. Gắn kèm `target_sha256`.

---

## 6. Cấu Trúc Thư Mục Repo (`anti-slop-kit/`)

```text
anti-slop-kit/
├── .github/                  # ci.yml, CODEOWNERS, pull_request_template.md
├── .claude-plugin/           # plugin.json
├── contracts/                # global_anti_slop.yaml, style_registry.yaml
├── schemas/                  # request, slide_spec, slop_findings JSON Schema
├── core/                     # validate_input.py, route_request.py, score_engine.py
├── kit-factory/              # sync.py (--scope project|global), validate_kits.py
├── skills/                   # flat namespace: anti-slop, style-router, slide-slop, report-slop, text-slop, code-slop, frontend-slop
├── evals/                    # router_cases.json, run_evals.py
└── docs/                     # README.md, 01_architecture/, 02_planning/, 03_sprints/, 04_decisions/, 05_showcase/
```
