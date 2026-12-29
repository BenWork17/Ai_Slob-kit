# Kiến Trúc Skill, Định Nghĩa Đầu Vào & Bộ Điều Hướng Phong Cách (`Style Router`)

> **Mục đích:** Làm chuẩn thiết kế kỹ thuật duy nhất cho **LEAD (Điều phối)** và cả 4 thành viên khi xây dựng `anti-slop-kit`, đảm bảo mọi Skill đều có **cấu trúc giống hệt nhau**, **đầu vào rõ ràng có kiểm tra hợp lệ**, và **tự động định tuyến đúng phong cách** (Nhật / Âu–Mỹ / Học thuật VN / Doanh nghiệp / Product Clean...).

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

    G --> CORE["3. Skill Output được chọn<br/>(slide-slop / report-slop / text-slop / code-slop / frontend-slop)"]
    F --> CORE

    CORE --> VER["4. Re-scan + Fact Grounding + Preserve Invariants<br/>(core/fact_grounder.py + score_engine.py)"]
    VER --> OUT["5. Output sạch + Báo cáo .anti-slop/<br/>(Slop Score Trước/Sau + Diff + Rollback)"]
```

### Vì sao bắt buộc đặt `Style Router` ở trước?
1. **Không bị "trộn style"**: Tránh cảnh slide Nhật nhưng chữ viết kiểu Âu–Mỹ hoặc báo cáo học thuật nhưng lại dùng giọng marketing.
2. **Dễ mở rộng song song cho 5 người**: Muốn thêm phong cách mới (ví dụ `eu-minimal` hay `startup-pitch`), chỉ cần thả 1 file YAML/JSON vào `styles/` và đăng ký trong `style_registry.yaml` — **không phải sửa code điều phối của Skill**.
3. **Tái sử dụng xuyên suốt các output**: Cùng 1 phong cách (ví dụ `jp-corporate`) tự động mang theo cả quy tắc *màu/layout* (cho Slide/FE), *cấu trúc báo cáo* (Ho-Ren-So), lẫn *giọng văn* (Keigo / Taigen-dome).

---

## 2. Định Nghĩa Đầu Vào Chuẩn (`request.schema.json`)

Mọi yêu cầu đi vào `anti-slop-kit` (dù gọi qua Chat, Skill, hay CLI) đều được chuẩn hóa về **1 hợp đồng đầu vào duy nhất**:

```json
{
  "request_id": "req-20261228-001",
  "mode": "FIX",
  "output_type": "slide",
  "language": "ja",
  "style_id": "auto",
  "style_hint": "slide trình bày khách hàng Nhật, kiểu Ho-Ren-So, rõ bảng biểu",
  "audience": "khách hàng doanh nghiệp Nhật (CTO / PM)",
  "target": {
    "path": "docs/demo_deck.html",
    "format": "html"
  },
  "constraints": {
    "max_slides": 12,
    "duration_min": 10,
    "template_override": null
  },
  "evidence_dir": "evals/results/",
  "glossary_path": "contracts/glossary_vn_en_jp.yaml",
  "protected_rules": {
    "preserve_numbers": true,
    "preserve_dates": true,
    "preserve_urls_and_paths": true,
    "preserve_negations": true,
    "preserve_code_logic": true,
    "allowlist": ["docs/demo_deck.html"],
    "denylist": [".env", "migrations/**"]
  }
}
```

### Quy tắc Input bắt buộc vs Tùy chọn

| Trường | Bắt buộc? | Giá trị hợp lệ | Hành vi khi thiếu / sai |
|---|:---:|---|---|
| `mode` | **Có** | `GUARD` \| `FIX` | Nếu có file sẵn → gợi ý `FIX`; chưa có → gợi ý `GUARD`; mơ hồ → hỏi lại |
| `output_type` | **Có** | `slide` \| `report` \| `text` \| `code` \| `frontend` \| `auto` | Nếu `auto`, suy ra từ đuôi file (`.tsx/.css`, `.pptx`, `README.md`...) hoặc hỏi lại |
| `target.path` *(khi `FIX`)* | **Có khi `FIX`** | Đường dẫn file/thư mục tồn tại thật | Báo lỗi ngay + không chạy tiếp |
| `brief` *(khi `GUARD`)* | **Có khi `GUARD`** | Yêu cầu nội dung/mục tiêu tạo mới | Hỏi tối thiểu 1 câu lấy nội dung cốt lõi |
| `style_id` | Tùy chọn | Mã style trong `style_registry.yaml` hoặc `auto` | `auto` → Router chấm điểm; `< 0.70` → hiện Top 2–3 lựa chọn cho user chốt |
| `language` | Tùy chọn | `vi` \| `en` \| `ja` \| `multi` | Tự nhận diện từ nội dung input; mặc định `vi` |
| `evidence_dir` | Tùy chọn | Thư mục CSV/JSON/log/ảnh thật | Nếu không có, mọi con số/tuyên bố chưa đối chiếu được gắn `UNVERIFIED` |
| `protected_rules` | Có mặc định | Các cờ bảo toàn (`preserve_*`) + `allowlist`/`denylist` | Luôn bật mặc định ở chế độ `FIX` |

---

## 3. Thiết Kế Bộ Điều Hướng (`core/route_request.py` — Phần Bạn Điều Phối)

### 3.1. Cơ chế chấm điểm chọn Style (`routing_score`)
Router **ưu tiên xác định cứng (deterministic) trước**, chỉ dùng suy luận AI khi từ khóa mơ hồ:

1. **Bước 1 — Explicit override:** Nếu người dùng chỉ định rõ `style_id` tồn tại trong `style_registry.yaml` → chọn ngay (`confidence = 1.0`).
2. **Bước 2 — Hard rule matching:** Ghép `output_type` + `language` + `audience` + `style_hint` với trường `triggers` / `anti_triggers` trong registry.
   - Ví dụ công thức chấm đơn giản (dễ viết, dễ unit test):
     - Khớp `output_type` (điều kiện lọc bắt buộc)
     - Khớp `language`: `+0.35`
     - Khớp từ khóa `audience` / `style_hint` (VD: `"Nhật"`, `"Ho-Ren-So"`, `"お客様"`, `"executive"`, `"minimal"`, `"học thuật"`, `"đồ án"`): `+0.40`
     - Khớp ngữ cảnh file / template sẵn (VD: `.tex`, `dut-template`, `glossary_vn_en_jp.yaml`): `+0.25`
     - Trừ `-0.50` nếu dính `anti_triggers` (VD: user nói `"tối giản"` thì hạ điểm style `jp-dense-portal`).
3. **Bước 3 — Quyết định rẽ nhánh:**
   - `top_score >= 0.70` và cách vị trí #2 `>= 0.15` → **Auto-route** (in rõ lý do chọn + cho phép user đổi).
   - Ngược lại → **Disambiguation Gate**: dừng hỏi đúng 1 câu ngắn với **Top 2–3 style** (mỗi style mô tả 1 dòng khác nhau chính để user chọn trong 3 giây).

### 3.2. Đầu ra của Router (`.anti-slop/routing_plan.json`)

```json
{
  "request_id": "req-20261228-001",
  "resolved_mode": "FIX",
  "resolved_output": "slide",
  "resolved_style_id": "jp-corporate",
  "confidence": 0.92,
  "decision_reason": [
    "output_type=slide (file: demo_deck.html)",
    "language=ja (+0.35)",
    "hint matched 'Nhật', 'Ho-Ren-So', 'bảng biểu' (+0.40)",
    "glossary_vn_en_jp.yaml present (+0.25)"
  ],
  "skill_entry": "skills/slide-slop/SKILL.md",
  "loaded_contracts": [
    "contracts/global_anti_slop.yaml",
    "styles/slide/jp-corporate.yaml",
    "styles/text/jp-keigo-business.yaml"
  ],
  "secondary_skills": ["text-slop"],
  "fallback_style": "consulting-mbb"
}
```

> [!TIP]
> Nhờ `routing_plan.json`, mọi lần chạy đều **truy vết được** vì sao kit chọn style đó — rất dễ debug khi làm Eval tự động (`evals/test_router.py`) và rất thuyết phục khi demo cho mentor!

---

## 4. Ma Trận Phong Cách (`Style Registry`) Trên Cả 5 Output

Bảng dưới phân rõ **tất cả style dự kiến** và **người phụ trách chính** (đảm bảo mỗi thành viên nắm rõ style của mình, không giẫm chân nhau):

| Output (Thứ tự demo — **1 tuần cả 5 người cùng làm**) | **LEAD** *(Chuẩn mặc định)* | **M1** *(Nhật)* | **M2** *(Học thuật)* | **M3** *(Tư vấn / Thực thi)* | **M4** *(Tối giản Âu–Mỹ)* |
|---|---|---|---|---|---|
| **1. Slide** *(T1 · **PPTX chính + HTML phụ**)* | `standard-clean` *(fallback)* | `jp-corporate` *(Ringi/Ho-Ren-So/Appendix)* | `academic-defense` *(Beamer/LaTeX PNG/Backup)* | `consulting-mbb` *(Action Title/MECE/Citation)* | `western-keynote` *(10-20-30, ≤ 25 từ, ≥ 30pt)* |
| **2. Báo cáo & Chart** *(T2)* | `standard-report` *(fallback)* | `jp-horensou` *(Kết luận/Rủi ro/Hành động)* | `academic-vn` *(Mục lục/Chart tách trục)* | `western-exec` *(Exec Summary ≤ 1 trang)* | `visual-brief` *(Ít chữ, ưu tiên sơ đồ/chart)* |
| **3. File Text** *(T3)* | `vn-tech-direct` *(fallback)* | `jp-keigo-business` *(Keigo/Taigen-dome + VN–JP)* | `academic-paper` *(Khách quan, trích nguồn)* | `biz-direct` *(Ngắn gọn, định lượng)* | `en-plain-crisp` *(Câu chủ động, cấm từ sáo)* |
| **4. Code & PR** *(T4)* | `standard-pr` *(fallback)* | `jp-enterprise-strict` *(Type chặt, log, doc rõ)* | `academic-reproducible` *(Seed, log thật)* | `oss-minimal` *(Diff gọn, checklist PR)* | `junior-clean` *(Vừa đủ, không comment thừa)* |
| **5. Code FE / UI** *(T5)* | `product-clean` *(fallback)* | `jp-dense-portal` *(Bảng dày kẻ lưới chuẩn)* | `academic-clean` *(Trắng/đen, zero AI note)* | `b2b-dashboard` *(Data-first, filter/pagination)* | `western-editorial` *(Chữ lớn, thoáng, 1 nhấn)* |

---

## 5. Kiến Trúc Chuẩn Bên Trong MỖI Skill (Bắt Buộc Đồng Nhất)

> **Ghi chú phiên bản:** Cấu trúc runtime chuẩn dùng `skills/<skill-name>/` và `references/` (không dùng `kits/` hay `rules/` như bản nháp). Shared contracts nằm ở `schemas/` và `contracts/` tại repo root. Nguồn sự thật runtime là `AGENTS.md`, `skills/*/SKILL.md`, `contracts/`, `schemas/`; các file trong `docs/` chỉ mang tính tài liệu tham khảo và không cần nạp khi chạy skill.

Mọi thư mục trong `skills/<skill-name>/` **bắt buộc** tuân theo đúng khung phân tách sau (kiểm tra tự động bằng `kit-factory/validate_kits.py`):

```text
skills/slide-slop/
├── SKILL.md                      # Hướng dẫn thực thi: Frontmatter + Load Scope + Input + Mode GUARD/FIX + Gate @Người làm + Output
├── references/
│   ├── base_rules.yaml           # Rule chống AI slop dùng chung cho output này (bất kể style nào)
│   └── pptx_font_rules.md        # Luật font & khoảng cách an toàn
├── styles/                       # Mỗi phong cách = 1 file độc lập (5 người = 5 file, 0 conflict!)
│   ├── standard-clean.yaml       # LEAD — Chuẩn mặc định (fallback)
│   ├── jp-corporate.yaml         # M1 — Nhật (Ringi / SIer / Ho-Ren-So)
│   ├── academic-defense.yaml     # M2 — Học thuật (Beamer / LaTeX / Backup)
│   ├── consulting-mbb.yaml       # M3 — Tư vấn (Action Title / MECE / Read-deck)
│   └── western-keynote.yaml      # M4 — Keynote/Pitch (10-20-30 / Speaker notes)
├── brands/                       # Mở rộng doanh nghiệp (chỉ nạp khi request/slide_spec có block `brand`)
│   └── brand_kit.template.yaml   # Mẫu cấu hình brand_kit.yaml (logo, palette, safe margin)
├── layouts/                      # Renderer PPTX theo từng style
│   └── western_keynote.py
├── scripts/
│   ├── pptx_adapter.py           # [Đầu ra CHÍNH] Dựng .pptx từ slide_spec.json (python-pptx)
│   ├── html_adapter.py           # [Đầu ra PHỤ]   Dựng .html preview từ slide_spec.json
│   └── check_slide_slop.py       # 1 bộ rule + 2 parser (pptx_reader + html_reader)
├── templates/                    # (Tùy chọn) Mẫu output sạch tương ứng từng style
└── evals/                        # (Tùy chọn) Fixture cục bộ của style; bị loại trừ khi `sync.py` copy ra tool khác
```

### Cấu trúc chuẩn của 1 file `SKILL.md` (áp dụng chung cả 5 skill)
1. **YAML Frontmatter**: `name`, `description` (khớp tên thư mục skill).
2. **Load Scope**: Danh sách rõ file được phép đọc khi chạy; cấm đọc `docs/`, `evals/`, `.anti-slop/research*` và các style/skill khác trừ khi người dùng yêu cầu.
3. **Pre-flight Check**: Bắt buộc đọc `.anti-slop/routing_plan.json` (nếu chưa có → gọi `style-router` trước, **cấm bỏ qua Router**).
4. **Input Contract**: Liệt kê bảng input bắt buộc/tùy chọn + hành vi khi thiếu.
5. **Workflow `GUARD` (Tạo mới)**: Nạp Style Pack → Lập `plan`/blueprint → Sinh output → Chạy script `check_*_slop.py` + `fact_grounder.py` → Báo `Slop Score`.
6. **Workflow `FIX` (Sửa đồ có sẵn)**: Snapshot backup → Chạy script quét lỗi → Báo `Slop Score (Trước)` + bảng phát hiện → **Điểm dừng `@Người làm duyệt`** → Sửa đúng mục đã duyệt → Chạy lại script + `Preserve Invariants` → Báo `Slop Score (Sau)` + diff.
7. **Output Contract**: Danh sách file chính xác phải xuất vào `.anti-slop/` + tiêu chí `PASS/FAIL`.

### 5.1. Hợp đồng trung gian `slide_spec.json` (1 lõi → **PPTX chính** & HTML phụ)

Cả **PPTX** (`python-pptx`) lẫn **HTML** không viết 2 luồng sinh tách rời — AI chỉ tạo/cập nhật `slide_spec.json`, rồi adapter render theo layout cố định của style:

```json
{
  "style_id": "consulting-mbb",
  "aspect_ratio": "16:9",
  "slides": [
    {
      "index": 1,
      "section": "03 / Kết quả",
      "layout": "title_metric_chart",
      "title": "LightGCN tăng Recall@20 thêm 11.2 điểm phần trăm so với NGCF",
      "title_kind": "action_title",
      "bullets": ["**Hiệu năng:** Đạt 88.7% trên tập kiểm thử chuẩn", "**Nguyên nhân:** Bỏ transformation thừa giảm overfitting"],
      "hero_metric": { "value": "88.7%", "label": "Recall@20", "source": "results.json:18" },
      "math_latex": "e_u^{(k+1)} = \\sum_{i \\in N_u} \\frac{1}{\\sqrt{|N_u||N_i|}} e_i^{(k)}",
      "chart": { "type": "bar", "labels": ["MF", "NGCF", "LightGCN"], "values": [69.4, 77.5, 88.7], "unit": "%" },
      "source_citation": "Nguồn: evals/results.json (cập nhật 28/12/2026)",
      "speaker_notes": "Nhấn mạnh việc đơn giản hóa giúp tăng 11.2 điểm phần trăm...",
      "is_appendix": false
    }
  ]
}
```

- **Chế độ `FIX` trên `.pptx`:** ưu tiên **In-place** (giữ logo/master gốc, chỉ sửa text, số lệch, font, màu cấm, xóa `<a:gradFill>`, thêm citation, đẩy chữ dài sang `notes_slide` kèm backup `.bak`); chỉ rebuild từ `slide_spec.json` khi slide cũ vỡ bố cục nặng.
- **Công thức LaTeX trên `.pptx`:** render thành **PNG 300 DPI** bằng `matplotlib` mathtext (không cần cài TeX full), cấm để raw `\sum`. *(Chuyển đổi LibreOffice PDF/PNG check tràn chữ & OMML sửa trực tiếp đẩy sang Sprint 2.)*
- **An toàn font & tràn chữ:** khóa font phổ thông có đủ dấu VN/JP (`Arial`, `Calibri`, `Noto Sans`, `Yu Gothic`/`Meiryo`) + ước lượng độ rộng ký tự (chữ Nhật/đậm ×1.5–1.8) và chừa lề an toàn `10–15%`.

### 5.2. Tiêu chí chấm điểm khách quan 3 tầng (`core/score_engine.py`)

Tuyệt đối không để AI tự chấm điểm cảm tính *"hay/đẹp = 9/10"*. Điểm **`Slop Score (0–100)`** tính qua 3 tầng:

| Tầng | Trọng số | Cách kiểm tra | Nguyên tắc chống thiên vị |
|---|---|---|---|
| **1. Hard Gates** | **Chặn `≤ 59` (`BLOCKED`)** | `fact_grounder` + regex chí mạng | Sai/bịa số liệu, mất dữ kiện khi `FIX`, raw LaTeX, lộ secret, `build/test fail` → không lấy điểm đẹp bù được |
| **2. Script Checks** | **~65 điểm** | Code Python thuần (ổn định 100%) | Đếm từ, font min, gradient/màu token, citation, emoji, cụm từ cấm, link thật; **có `category_cap`** (tránh 1 lỗi lặp đánh sập toàn bài) |
| **3. Blind AI-Judge** | **~35 điểm** | LLM riêng (`temperature = 0`) | Chỉ chấm phần ngữ nghĩa (*Action Title?*, *Keigo tự nhiên?*, *1 ý rõ?*), **chỉ dùng thang `0 / 1 / 2`**, **bắt buộc trích dẫn trước khi cho điểm** |

- **Ngưỡng kết luận:** `90–100` (`READY`) · `75–89` (`ACCEPTABLE`) · `60–74` (`NEEDS FIX`) · `< 60` hoặc dính `CRITICAL` (`BLOCKED`).
- **Kiểm chứng chính thước đo (`evals/`):** **Golden Pair** (`clean ≥ 90`, `slop < 55`) · **Mutation Test** (sửa lệch 1 con số hoặc chèn 1 raw LaTeX → tụt `≤ 59`) · **Human Calibration** (2 người chấm tay lệch máy `≤ 10 điểm`).

---

## 6. Cấu Trúc Thư Mục Repo Tổng (`anti-slop-kit/`)

```text
anti-slop-kit/
├── kit-factory/                        # [LEAD] Scaffold + Validate/Security + Sync 3 IDE (--scope project|global)
│   ├── new_skill.py
│   ├── validate_kits.py
│   └── sync.py
├── schemas/                            # [LEAD] Hợp đồng JSON Schema dùng chung
│   ├── request.schema.json
│   ├── style_pack.schema.json
│   └── slop_findings.schema.json
├── contracts/                          # [LEAD] Quy tắc nền & danh mục điều hướng
│   ├── global_anti_slop.yaml
│   ├── style_registry.yaml             # Danh sách tất cả Style Packs + triggers + fallback
│   └── glossary_vn_en_jp.yaml          # Từ điển thuật ngữ (phối hợp M1/M3)
├── core/                               # [LEAD] Code điều phối & kiểm chứng dùng chung
│   ├── validate_input.py
│   ├── route_request.py                # Bộ điều hướng phong cách (Style Router)
│   ├── slop_scanner.py                 # Plugin runner nạp rule tĩnh
│   ├── fact_grounder.py                # Kiểm tra path/link/số/ảnh (PASS/MISMATCH/UNVERIFIED)
│   ├── fix_guard.py                    # Backup + Preserve Invariants + Diff
│   └── score_engine.py                 # Chấm Slop Score 0–100
├── skills/
│   ├── anti-slop/SKILL.md           # [LEAD] Kit cha (Orchestrator)
│   ├── style-router/SKILL.md        # [LEAD] Skill điều hướng trước mọi output
│   ├── slide-slop/                  # [Cả 5 người] Demo S1 (T2 04/01) · T2 28/12 (bù 01/01)–T2 04/01
│   ├── report-slop/                 # [Cả 5 người] Demo S2 (T2 11/01) · T3 05/01–T2 11/01
│   ├── text-slop/                   # [Cả 5 người] Demo S3 (T2 18/01) · T3 12/01–T2 18/01
│   ├── code-slop/                   # [Cả 5 người] Demo S4 (T2 25/01) · T3 19/01–T2 25/01
│   └── frontend-slop/               # [Cả 5 người] Demo S5 (T2 01/02) · T3 26/01–T2 01/02
├── evals/                              # [LEAD + cả nhóm]
│   ├── router_cases.json               # Bộ test độ chính xác của Style Router
│   └── run_evals.py                    # Chạy kiểm thử toàn bộ 5 skill + Invariants
└── README.md
```

*(Khi chạy trên dự án thật của người dùng, mọi file trung gian/backup/báo cáo được gom vào `<user-repo>/.anti-slop/` để không làm bẩn repo.)*
