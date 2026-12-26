# Quy tắc font & khoảng cách an toàn cho PPTX (16:9)

- Ưu tiên font phổ thông đủ dấu VN/JP: `Arial`, `Calibri`, `Noto Sans` (VN/EN) và `Yu Gothic`, `Meiryo`, `Noto Sans JP` (JP).
- Chừa lề an toàn `10–15%` trong mỗi textbox (`margin_safety`).
- Chữ Nhật/chữ in đậm chiếm bề ngang gấp `1.5–1.8×` chữ Latin thường → luôn khai báo `max_chars` trong `slide_spec.json`.
- Công thức LaTeX xuất PNG `300 DPI` trong suốt bằng `matplotlib` mathtext; tuyệt đối không dán raw `\sum`, `\frac`, `\sqrt`.
