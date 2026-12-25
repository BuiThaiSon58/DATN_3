# Giới hạn tái lập và diễn giải

| Mức | Đã thực hiện | Giới hạn |
|---|---|---|
| Đối chiếu tệp | Hai mốc lưu trữ, SHA-256, cấu hình, JSONL, XML, PDF sẵn có | Mã băm tính khi bàn giao chỉ định danh tệp hiện có. Bản kê đầu vào gốc mới cho phép so với lần chạy tương ứng. |
| Chấm lại | Tính lại thống kê Demo và Ollama từ dấu vết, bao hàm nhóm, giới hạn trên, phân vị, Final v1 từ dự đoán và RQ từ thứ hạng | Trường strict là kết quả bộ chấm đã lưu. Chưa có chấm ngữ nghĩa độc lập toàn bộ câu trả lời. |
| Chạy thành phần | Bản phát triển chạy Demo trên đoạn dựng sẵn, truy hồi thích ứng và kiểm thử phần mềm | Mã phát triển chứa sửa đổi nhận diện kỳ HPG. Kết quả khớp một số trường chưa xác lập đồng nhất phiên bản. |
| Chạy lại toàn bộ | Chưa xác minh | Thiếu liên kết đến mã nguồn lúc chạy, trạng thái thư mục làm việc, bản khóa môi trường, lời nhắc thực thi, trọng số có mã băm, chỉ mục và bộ nhớ đệm hoàn chỉnh theo lần chạy. Không đo lại OCR toàn bộ, phiên Ollama hay quá trình tải lạnh trên máy gốc. |

## Cách đọc kết quả

Demo ON đạt 68/68 trên hai PDF FPT đã dùng khi phát triển. Điểm bao gồm 18 ca từ chối. Cả 14 ca ngoài bộ chấm tự động và 81 câu truy hồi đều có phạm vi riêng. Ví dụ B065 có đoạn chính sách liên quan ở trang 19 FPT hợp nhất quý II/2025 nhưng phản hồi Ollama ON viện dẫn ngày ở trang 39 và 33. Ngay cả trang 19 chỉ ghi quy tắc chung về lãi đầu tư. Một trích dẫn có thật chưa đủ xác nhận diễn giải.

Kết quả 40/81 cho phép mở rộng nguồn. Giới hạn 50/81 chỉ căn cứ nhóm trong biểu diễn đã chú giải. Mốc 53/81 trong [tổng kết lịch sử](../revision/TONG_KET.md) vượt giới hạn này ba câu và không dùng làm tiêu chí nghiệm thu theo nhóm. Phép kiểm tra Q052 tìm thấy xung đột giữa tổng và hai dòng thành phần trên mã phát triển. Không có dấu vết nội bộ đủ chi tiết để xác nhận duy nhất nguyên nhân lịch sử. Ba PDF DBC, LBM, VTD đã được dùng sửa lỗi. Sàng lọc mười PDF khác chưa đánh giá hỏi đáp đầu cuối.

## Bảo quản

Giữ riêng hai thư mục kết quả gốc, bản kê và dữ liệu có quyền chia sẻ. Với lượt mới, lưu commit, thay đổi cục bộ đã loại bí mật, phiên bản phụ thuộc, định danh mô hình và chỉ mục, lời nhắc đã làm sạch, mã băm đầu vào, lệnh, thời gian, phần cứng, kết quả và nhật ký. Dùng đường dẫn mới, giữ các tệp lịch sử ở chế độ chỉ đọc. Không phát tán phiên cá nhân, tệp môi trường hoặc bản tải lên chưa kiểm tra.
