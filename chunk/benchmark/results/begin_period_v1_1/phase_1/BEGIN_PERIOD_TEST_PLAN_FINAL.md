# Kế hoạch kiểm thử cuối Phase 1

Giữ BP01–BP15 và kỳ vọng trong BEGIN_PERIOD_TEST_PLAN.md. Bổ sung các ca sau vào bộ test chuyên biệt. Khóa fixture trước khi chạy implementation.

| ID | Đầu vào | Kỳ vọng |
|---|---|---|
| BP16 | Trích đoạn BID/GAS trang 16 gồm mệnh đề số so sánh bảng tình hình tài chính 31/12/2025 và số so sánh kết quả kinh doanh/lưu chuyển tiền tệ 30/06/2025. Bảng đích có liên kết báo cáo rõ | 30/06 là NOT_APPLICABLE. 31/12 là ứng viên có vai trò và phạm vi xác minh |
| BP17 | Thêm ngày hiệu lực chế độ kế toán 01/01/2026 vào trích đoạn BP16 | Ngày 01/01 là NOT_APPLICABLE với cột đầu kỳ |
| BP18 | Cùng trích đoạn BP16 nhưng bảng đích là thuyết minh chưa nối được với số so sánh nêu trong đoạn | 31/12 còn UNVERIFIED. Không phát hành |
| BP19 | Nhãn Số đầu kỳ và ngày kết thúc năm trong metadata, thiếu liên kết cột nguồn | Không kích hoạt fallback. ABSTAIN nếu không có kỳ đầy đủ |
| BP20 | Dòng ADP Q2/2025 trang 8 có mệnh đề đối chiếu trang 32, chỉ số giá trị 1 | Giữ 31/12/2024 và quyết định đúng của v1.0 |
| BP21 | Bằng chứng nguồn in 01/01, ngày phụ 31/12 thuộc ngữ cảnh khác | Giữ 01/01 theo nguồn, không quy đổi |

BP13 bảo vệ toàn bộ 29 giả thuyết đúng đã ghi nhận ở Development. BP14 đối chiếu động toàn bộ quyết định, tập kỳ, ánh xạ có thứ tự, SRL, giả thuyết khác BEGIN_PERIOD và reason codes ngoài phạm vi. Fixture nguồn chứa PDF hoặc đoạn OCR cùng vị trí và hash. 91 dòng chỉ dùng làm nhóm phân tích đã hiệu chỉnh. Các ca thuyết minh chưa xác minh được giữ nguyên trạng thái nguồn trong kỳ vọng.
