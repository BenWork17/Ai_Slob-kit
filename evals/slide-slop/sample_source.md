# Nhận dạng 100 ký tự Kanji viết tay: so sánh CNN tự xây với ResNet18

> Nội dung mẫu dùng chung để thử mọi style slide (S1-03).
> Rút gọn từ bài báo của nhóm sinh viên: *Handwritten Kanji Recognition System*. Số bảng dưới đây giữ như bài gốc.
> Mọi số trong các bảng có ở `sample_results.csv`.

## 1. Bài toán

- Bộ dữ liệu Kuzushiji-Kanji (kkanji2) [2] có 3,832 lớp chữ Kanji viết tay kiểu cổ và lệch lớp rất mạnh: lớp phổ biến có hàng nghìn ảnh, nhiều lớp hiếm chỉ có vài ảnh.
- Chữ viết liền nét, nhiều chữ khác nhau chỉ vài nét nhỏ.
- Câu hỏi: một mạng CNN nhỏ có đủ tốt so với ResNet18 [1] không, và ResNet18 tốn thêm bao nhiêu chi phí?

## 2. Dữ liệu

- Lọc lớp: chỉ giữ các lớp có từ 140 ảnh trở lên, còn 100 lớp, 29,365 ảnh.
- Chia theo tỷ lệ 70% huấn luyện, 15% kiểm định, 15% kiểm thử; giữ nguyên tỷ lệ giữa các lớp.
- Ảnh được chuyển sang ảnh xám, đưa về 96x96 và chuẩn hóa về [-1, 1].
- Tập huấn luyện được tăng cường bằng xoay, dịch, co giãn và kéo xiên ngẫu nhiên.

## 3. Phương pháp

- CNN tự xây: 4 khối tích chập, có Batch Normalization và Dropout.
- ResNet18: huấn luyện từ đầu, lớp đầu nhận ảnh 1 kênh, lớp cuối có 100 đầu ra.
- Cả hai dùng AdamW, tốc độ học 3 × 10⁻⁴, dừng sớm theo macro F1 trên tập kiểm định.
- Cả hai được đánh giá trên cùng một tập kiểm thử.
- Hàm mất mát là cross-entropy có trọng số. Lớp càng ít ảnh thì trọng số càng lớn:

$$w_c = \frac{N}{K \, n_c}$$

Trong đó $w_c$ là trọng số của lớp $c$, $N$ là tổng số ảnh huấn luyện, $K$ là số lớp, $n_c$ là số ảnh của lớp $c$.

*(Bài gốc chỉ mô tả bằng lời: trọng số tỷ lệ nghịch với số ảnh của lớp. Công thức trên là cách viết thường dùng của ý đó, thêm vào để có dữ liệu thử phần công thức.)*

## 4. Kết quả

**Bảng 3. Kết quả trên tập kiểm thử (100 lớp)**

| Độ đo | CNN | ResNet18 |
|---|---:|---:|
| Test loss (thấp hơn là tốt) | 0.0597 | 0.0556 |
| Accuracy (%) | 98.52 | 98.73 |
| Precision (%) | 98.39 | 98.64 |
| Recall (%) | 98.26 | 98.45 |
| Macro F1 (%) | 98.29 | 98.52 |

**Bảng 4. Chi phí huấn luyện**

| Chỉ số | CNN | ResNet18 |
|---|---:|---:|
| Số tham số | 3,326,532 | 11,229,732 |
| Thời gian huấn luyện (phút) | 8.5 | 44 |
| Số epoch đã chạy | 31 | 35 |

**Bảng 5. Đối chiếu ResNet18 với một nghiên cứu trước**

| Độ đo | ResNet18 của nhóm | ResNet18, nghiên cứu trước |
|---|---:|---:|
| Test loss (thấp hơn là tốt) | 0.0556 | 0.0672 |
| Accuracy (%) | 98.73 | 98.27 |
| Macro F1 (%) | 98.52 | 98.07 |
| Số lớp | 100 | 92 |

- ResNet18 tốt hơn CNN ở cả năm độ đo, nhưng mức chênh nhỏ: accuracy hơn 0.21 điểm phần trăm.
- Các lỗi còn lại chủ yếu rơi vào những chữ có nét gần giống nhau.

**Lý do bài gốc đưa ra** (slide chỉ dùng các lý do này):

- Lọc lớp để vừa sức tính toán và để mỗi lớp có đủ ảnh. Giữ tỷ lệ lớp để ba tập có phân bố giống nhau.
- Tăng cường dữ liệu để mô phỏng các biến thể tự nhiên của chữ viết tay.
- Nếu không có trọng số lớp, mô hình thiên về lớp phổ biến và nhận dạng kém lớp hiếm.
- ResNet18 nhỉnh hơn nhờ đường nối tắt (residual connection): gradient truyền qua nhiều lớp tốt hơn, huấn luyện ổn định hơn.
- Số tham số chênh lệch lớn mà accuracy chỉ hơn 0.21 điểm phần trăm, cho thấy CNN tự xây hiệu quả.

## 5. Kết luận

- Cả hai mô hình đều đạt trên 98% accuracy trên 100 lớp.
- ResNet18 chính xác hơn một chút; CNN nhẹ hơn và huấn luyện nhanh hơn nhiều.
- Hướng tiếp theo: thêm số lớp, thử EfficientNet và Vision Transformer, đưa mô hình nhẹ lên thiết bị di động.

## 6. Điều bài gốc không nêu

Slide không được tự thêm các thông tin này:

- Số lần chạy, độ lệch chuẩn, kiểm định thống kê.
- Tên và trích dẫn của "nghiên cứu trước" ở Bảng 5. Hai bên khác số lớp nên không so trực tiếp được.
- Phần hạn chế riêng của đề tài.

## 7. English summary

For slides in English. Same facts as above, no new ones.

- Question: is a small custom CNN enough compared with ResNet18, and how much more does ResNet18 cost?
- Filter: keep classes with at least 140 images, which leaves 100 classes and 29,365 images. Split: 70% training, 15% validation, 15% test.
- Resize to 96x96 in grayscale, normalize to [-1, 1]. Augment the training set only: rotate, shift, scale, shear.
- Train with a weighted cross-entropy loss, AdamW, early stopping on validation macro F1. Test on the held-out test set.
- Trainable parameters: 3,326,532 for the CNN, 11,229,732 for ResNet18. Training time in minutes: 8.5 and 44.
- Accuracy: 98.52% for the CNN, 98.73% for ResNet18.
- Reasons given by the paper: without class weights the model leans toward frequent classes; residual connections help the gradient flow through many layers and keep training stable; the remaining errors are mostly between characters with similar strokes.

## Tài liệu tham khảo

- [1] K. He, X. Zhang, S. Ren, and J. Sun, "Deep Residual Learning for Image Recognition," IEEE CVPR, 2016.
- [2] T. Clanuwat, M. Bober-Irizar, A. Kitamoto, A. Lamb, K. Yamamoto, and D. Ha, "Deep Learning for Classical Japanese Literature," arXiv preprint arXiv:1812.01718, 2018.
