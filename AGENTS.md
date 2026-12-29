# AGENTS.md — Quy tắc cho AI coding agent khi sửa repo `anti-slop-kit`

1. **Một nguồn chuẩn:** Toàn bộ skill nằm dưới `skills/<skill-name>/` (flat namespace, không thêm tiền tố số `01-`, `02-`). Không tạo `README.md` con bên trong thư mục skill.
2. **Progressive disclosure:** `SKILL.md` giữ gọn; luật chi tiết đặt trong `references/` và từng phong cách đặt trong `styles/<style-id>.yaml`.
3. **Bảo vệ file chung:** Không tự sửa `schemas/`, `contracts/`, `core/`, `kit-factory/` khi task chỉ yêu cầu thêm style/layout.
4. **An toàn chuỗi cung ứng:** 100% mã nguồn nội bộ; tuyệt đối không thêm script tải/chạy code từ nguồn cộng đồng chưa kiểm duyệt.
5. **Tách output lúc chạy:** Mọi file tạm, backup `.bak`, báo cáo kiểm tra đều ghi vào `.anti-slop/`.
6. **Kiểm chứng trước khi báo xong:** Chạy `python kit-factory/validate_kits.py` và `python evals/run_evals.py`.
7. **Nguồn sự thật & Load Scope lúc chạy:** Chỉ coi `AGENTS.md`, `skills/*/SKILL.md`, `contracts/`, `schemas/` là luật runtime; không đọc `docs/`, `evals/`, `.anti-slop/research*` hay các style/skill khác khi đang thực thi trừ khi người dùng yêu cầu.
