# Kết quả nghiệm thu RQ1/RQ2 và kiểm thử chatbot

## Dữ liệu và giao thức

RQ1 dùng final_top100 gồm 119 Relevant, 8.581 Non-relevant, 0 chưa phân xử, 87 câu và 75 câu có đoạn liên quan trong pool. RQ2 giữ nguyên manifest SHA-256 60ffd0a40a2d01ba764259f00d08721de498672ddf8122ffc0f365d0b9e69c3d. Kiểm tra checksum toàn bộ tệp phát hành, 81 yêu cầu đã phê duyệt, 6 loại trừ, 6.482 cặp, 155 quyết định unit, 131 nhóm và 18 quyết định temporal (17 duyệt, 1 bác). Bốn cờ tương thích được suy ra trong bộ chấm từ các kiểm tra thực tế. Bộ chấm cũng kiểm tra định danh và giá trị từng ô của ánh xạ đủ điều kiện.

Lệnh chấm lại:

```powershell
python main.py evaluate --run-dir results/rq2/frozen-gold-20261224 --official --output-dir results/rq1_rq2/reproduction-official
```

Đã tạo lại 435 danh sách xếp hạng từ corpus gốc và corpus hiệu chỉnh đã lưu. Tất cả khớp danh sách đã khóa. Suy luận OCR của lần 24/12 được tái sử dụng. Cả hai RQ ghi OFFICIAL_FROZEN_TOP100. Tất cả chỉ số gộp RQ2 khớp lượt chẩn đoán trước. SUMMARY.csv chứa toàn bộ k và population.

## Webapp

Chạy backend qua chỉ mục corpus đã xử lý, không đưa nhãn vào truy hồi. Kiểm tra nhóm hỗ trợ representation của Gold RQ2 đã khóa, danh sách rỗng tính là thiếu bằng chứng. Chọn Soft, Top 5, Web OFF.

| Chỉ số | OFF | ON |
|---|---:|---:|
| Câu đủ nhóm | 38/81 | 38/81 |
| Unit đủ nhóm | 80/155 | 80/155 |
| Thời gian truy hồi trung bình | 60,2 ms | 60,2 ms |

12 câu thử FPT qua dịch vụ chat ON. 6/9 câu cần số khớp toàn bộ số kỳ vọng và trang trích dẫn theo kiểm tra tự động. 3/3 câu sai tài liệu/phạm vi/kỳ được từ chối. Ba câu A04, A06, A07 chỉ có một phần thông tin và hệ thống yêu cầu bổ sung. 12 lượt đều đi theo quy tắc, chưa đo hiệu quả sinh câu trả lời bằng LLM. Thời gian trung bình đến nội dung đầu 48,2 ms, hoàn tất 48,3 ms trong dịch vụ nội bộ, chưa tính upload, OCR, mạng, trình duyệt.

275 kiểm thử tự động backend, PDF, acceptance, chatbot và evaluator đạt. Chi tiết từng câu: results/chatbot/final-20261224-on và -off. Phép chấm ID riêng của chatbot không đồng nhất với usable_confirmed của RQ2. Mẫu câu trả lời nhỏ và tập trung FPT; cần đánh giá thêm câu trả lời sinh văn bản và tài liệu độc lập nếu muốn khái quát.

## Biên bản bàn giao

Bảng tổng hợp SUMMARY.csv, hình PNG/PDF trong figures. Báo cáo luận văn chưa cập nhật. Khi cập nhật, dùng Top 5 RQ1 chính thức và thay trạng thái chẩn đoán RQ2 bằng kết quả chính thức có căn cứ; bổ sung kiểm thử chatbot và giới hạn trên.
