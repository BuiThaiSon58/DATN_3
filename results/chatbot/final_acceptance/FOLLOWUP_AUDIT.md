# Rà soát bổ sung chatbot

## Hội thoại

Chấm lại 10 trace API đã lưu, theo yêu cầu riêng của từng lượt. M02, M04, M06, M08 và M10 chỉ hỏi vị trí số liệu. Cả năm trả đúng PDF và trang 6. Bộ chấm ban đầu yêu cầu lặp lại cả số liệu nên báo trượt. Với M03, ảnh nguồn trang 6 xác nhận lợi nhuận gộp quý II/2025 là 165.398.555.180 VND, trùng với phản hồi. Giá trị kỳ vọng ban đầu 165.398.510.580 cần đính chính. Kết quả chấm lại đạt 10/10 trên mẫu cũ gồm 5 câu hỏi cùng kỳ và 5 câu hỏi vị trí. Đây là rà lại tiêu chí và đáp án, chưa đo hội thoại mới. Lưu ảnh m03-source.png và kết quả multiturn_readjudication.json.

## Chính sách kế toán

Rà phản hồi Demo ON và nguồn FPT hợp nhất quý II/2025, PDF trang 19. B062–B064 cung cấp nội dung đúng yêu cầu và dẫn đúng trang. B061 bị cắt trước phần kết câu nhưng còn căn cứ về tỷ lệ thời gian, ghi nhận đúng một phần. B065 đưa dòng số liệu cổ tức thay cho quy tắc ghi nhận. Kết quả đọc thủ công là 3 đầy đủ, 1 một phần, 1 sai loại bằng chứng trên 5 câu; không gộp với điểm cấu trúc.

## PDF ngoài corpus RQ

DBC đã xác nhận doanh nghiệp, phạm vi và kỳ. Bộ xử lý chỉ gợi ý đúng trang 2, thiếu giá trị, đơn vị và liên kết cột. LBM chưa xác nhận được doanh nghiệp hoặc kỳ; VTD chưa xác nhận được doanh nghiệp và phạm vi. Cả hai không tìm được dòng chỉ tiêu dùng được trong cửa sổ đã xét đến hạng 30. Trace xác nhận các điểm dừng này; chưa đủ căn cứ quy toàn bộ lỗi cho OCR hoặc ranking. Kết quả trả số vẫn 0/3 ở mỗi chế độ.

## Kiểm tra giao diện Chrome

Đã cài Playwright và chạy ba ca với thư mục tạm riêng trong workspace. Hai ca điều khiển giao diện và tải lại ở màn hình 390 và 1366 px đạt. Ca tiếp tục hội thoại FPT lỗi ở lượt thứ hai, trước thao tác tải lại trang. Lượt đầu hiển thị tỷ lệ 19,84%. Khi gửi bổ sung tài sản và nợ phải trả, API báo không tìm thấy dữ liệu trong trình duyệt và giao diện không hiện tỷ lệ 41,54% kỳ vọng. Kết quả lưu tại browser-followup.xml. Đây là vấn đề truy cập phiên cần tái lập thêm ở lớp trình duyệt. Kết quả chấm lại 10 trace API không bao hàm ca giao diện này.
