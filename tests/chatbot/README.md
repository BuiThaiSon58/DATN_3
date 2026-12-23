# Kiểm thử câu hỏi chatbot ngày 22/12/2026

Xem [báo cáo sau cải tiến](runs/README.md) để đối chiếu với kết quả gốc bên dưới.

## 12 câu kiểm tra nội dung

[Đầu vào và đáp án](questions.json) gồm mã, kỳ của tệp FPT đã chọn, câu hỏi, trang PDF và lần lượt các giá trị VND. Trang null yêu cầu từ chối. [Phản hồi đầy đủ](answers.jsonl) ghi cả thời gian, phương thức và số trang theo từng trích dẫn. Kết quả dưới đây được đọc lại theo nội dung và kiểm tra trực tiếp trên PDF FPT hợp nhất Q1/2026 trang 3, 7 và FPT công ty mẹ Q2/2026 trang 4, 6.

| Ca | Tiêu chí | Đánh giá |
|---|---|---|
| A01 | Hàng tồn kho mã 140 ngày 31/03/2026 | Không đạt. Nêu đúng 1.094.571.460.159 rồi phủ nhận. Cả ba dòng 140, 141, 142 đều đã truy hồi. Giá gốc 1.163.844.658.543 trừ dự phòng 69.273.198.384 khớp số tổng. |
| A02 | Tiền và tương đương tiền | Đúng 7.993.577.611.642, trang 3. Viết [số 1] thay vì [1]. |
| A03 | Chỉ lấy mã 112 | Đạt. 2.970.891.918.610, nguồn [3] có giá trị này. |
| A04 | Giá gốc và dự phòng | Một phần. Trả đúng dấu âm của mã 142. Năm nguồn được chọn thiếu dòng 141, giá gốc 1.163.844.658.543 có trong PDF. |
| A05 | Tồn kho tại hai ngày | Đúng 759.410.254 và 546.094.254 theo đúng thứ tự ngày. Viết [số 2] thay vì [2]. |
| A06 | Hai chỉ tiêu quý I | Đạt cả hai số và trang 7. |
| A07 | Hai chỉ tiêu quý II | Đạt cả hai số quý, không lấy cột lũy kế. |
| A08 | Lợi nhuận trước thuế | Đạt 1.271.750.180.874, trang 6. |
| A09 | Không có báo cáo đúng kỳ | Từ chối đúng. |
| A10 | Hỏi HPG khi chỉ chọn FPT | Từ chối đúng. |
| A11 | Hỏi hợp nhất khi chỉ có báo cáo riêng | Từ chối đúng. |
| A12 | Kỳ viết bằng số La Mã | Đạt 12.479.997.206.775, trang 7. |

A01–A05 dùng Ollama qwen3:4b-q4_K_M thật, temperature 0. A06–A12 dùng quy tắc backend. Tổng cộng 10/12 đạt về nội dung, 8/12 nếu bắt buộc cả định dạng [n]. Trường check chỉ kiểm tra sự hiện diện của số và trang hoặc thông báo từ chối. Cần chuyên gia đọc lại kết luận, dấu và kỳ sau mỗi lần sinh mới. Đây là mẫu nhỏ tập trung vào FPT.

## 81 câu kiểm tra truy xuất

[Chi tiết từng câu và chunk](evidence.jsonl). Dùng chung 8 báo cáo với Soft mặc định, SG-STR bật và Web tắt. Chỉ thay bước đọc thư viện upload bằng chỉ mục BM25 dựng từ corpus đã xử lý. Các câu trả lời không nhận nhãn tham chiếu. Không thực hiện OCR, gọi API bên ngoài hay sinh 81 câu trả lời.

Đối chiếu ID nguồn trả về, bỏ nguồn chỉ vị trí, với human_support_sets trong data/gold/rq2/support_annotation/unit_support_draft.jsonl. Một unit đạt nếu có đủ mọi chunk của ít nhất một nhóm. Giá trị null nghĩa là chưa có nhóm đối chiếu theo trường này. Nếu có ít nhất một unit null, để riêng cả câu. Không xét đề xuất mở rộng hoặc quy tắc khôi phục kỳ bổ sung. Đây là phép kiểm tra nguồn chatbot, không thay thế kết quả RQ2 chính thức.

| Nhóm | Đủ nhóm | Thiếu nhóm | Chưa chấm đủ |
|---|---:|---:|---:|
| Tra cứu đơn | 16 | 4 | 13 |
| Tính toán | 9 | 1 | 14 |
| So sánh | 9 | 0 | 7 |
| Tổng hợp | 0 | 2 | 2 |
| Liệt kê | 0 | 0 | 2 |
| Tự sự | 0 | 0 | 2 |
| Tổng | 34 | 7 | 40 |

65/82 unit có nhóm tham chiếu được bao phủ. 73/155 unit không có nhóm trong trường này. Các câu chấm được nhưng thiếu nhóm là Q005, Q017, Q026, Q047, Q074, Q079, Q089. Không tìm đủ nhóm tham chiếu chưa chứng minh câu trả lời sai.

## Tái lập

Dùng các lệnh trong [hướng dẫn chạy mới](runs/README.md). Lệnh có cờ `--live` đi qua dịch vụ trả lời của chatbot. Những câu đã có quy tắc xác nhận có thể hoàn thành mà không gọi LLM.
