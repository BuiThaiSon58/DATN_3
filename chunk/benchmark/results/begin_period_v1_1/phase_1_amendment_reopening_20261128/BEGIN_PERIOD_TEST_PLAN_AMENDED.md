# Kế hoạch kiểm thử BEGIN_PERIOD sau amendment

Giữ BP01–BP21 của hai test plan Phase 1, với thay đổi kỳ vọng hành vi bên dưới cho sáu giả thuyết khóa riêng. Giữ nguyên kỳ vọng của 23 giả thuyết ADP Q2/2026 và các ca ngoài BEGIN_PERIOD.

| Ca | Ngày Ground Truth | Hành vi resolver v1.1 | Quyết định |
|---|---|---|---|
| BP20 và năm giả thuyết liên quan của BP13 | 31/12/2024 | UNRESOLVED vì không đủ bằng chứng nguồn đã xác minh | ABSTAIN toàn dòng |

INSUFFICIENT_VERIFIED_SOURCE_EVIDENCE là nhãn lý do ở cấp đặc tả của fixture. Khi thực thi, đối chiếu mã theo contract còn nguyên: COMPARATIVE_AS_OF_DATE_MISSING nếu không còn ngày đủ điều kiện và không có bằng chứng chưa xác minh có khả năng cạnh tranh. BEGIN_PERIOD_APPLICABILITY_UNVERIFIED nếu còn bằng chứng có thể thay đổi ngày mà chưa xác minh phạm vi hoặc vai trò. Kiểm tra lý do từ trace và trạng thái không phát hành ánh xạ một phần, không chấp nhận lỗi SRL hay lỗi chương trình thay cho lý do thiếu bằng chứng.

Ca synthetic tương ứng giữ nhãn Số đầu kỳ, một ngày kết thúc niên độ và một mệnh đề so sánh chung chưa thể nối với cột đích. Đổi doanh nghiệp, năm và số trang trong dữ liệu minh họa để kiểm tra logic tổng quát. Production không được tham chiếu danh sách ngoại lệ. Danh sách chỉ nằm trong môi trường evaluation và regression sau khi inference kết thúc.

Chạy nguyên test lịch sử với resolver v1.0 nếu test đặc tả fallback cũ. Thêm test tương ứng cho v1.1 ở phạm vi bằng chứng máy đọc được. BP14 vẫn yêu cầu bảo toàn tất cả giả thuyết và đầu ra ngoài BEGIN_PERIOD, kể cả trong các dòng thuộc sáu ngoại lệ.
