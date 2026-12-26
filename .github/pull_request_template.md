## Tóm tắt thay đổi
- Sprint / Ticket: `S1-XX`
- Output: `slide-slop` | `report-slop` | `text-slop` | `code-slop` | `frontend-slop` | `core`
- Style ID: `standard-clean` | `jp-corporate` | `academic-defense` | `consulting-mbb` | `western-keynote`

## Checklist bắt buộc trước khi merge
- [ ] Chỉ sửa file trong phạm vi được phân công (không chạm file khóa ngoài ticket)
- [ ] Đã chạy `python kit-factory/validate_kits.py` -> PASS
- [ ] Đã kiểm tra **Golden Pair** (`clean >= 90`, `slop < 55`) hoặc **Router cases** (nếu sửa `core/`)
- [ ] Với `.pptx`: đã mở thật bằng PowerPoint / Google Slides (không tràn chữ, không vỡ dấu VN/JP)
- [ ] Chế độ `FIX`: có backup `.bak` và giữ nguyên số liệu/nguồn thật
- [ ] Không commit secret, `.anti-slop/`, `*.bak`, hoặc file rác
