# Phase 1 — Báo cáo chẩn đoán

**PHASE_1_BLOCKED.** Đã tái dựng xung đột từ snapshot v1.0 đã xác minh SHA-256. Cần xác minh ngữ nghĩa Gold ngày đầu kỳ và phạm vi áp dụng của bằng chứng trước khi phê duyệt implementation.

| PDF | Dòng | Trang chứa bằng chứng cạnh tranh | Ngày bị thu vào nhánh BEGIN_PERIOD |
|---|---:|---:|---|
| BID 6T/2026 hợp nhất | 92 | 16 | 31/12/2025, 30/06/2025 |
| GAS 6T/2026 công ty mẹ | 57 | 16 | 31/12/2025, 30/06/2025, 01/01/2026 |

Cả hai thuyết minh dẫn 31/12/2025 là điểm kết thúc báo cáo năm dùng làm số liệu so sánh của báo cáo tình hình tài chính. Ngày 30/06/2025 thuộc mệnh đề so sánh kết quả kinh doanh và lưu chuyển tiền tệ. Với GAS, 01/01/2026 nằm trong mệnh đề hiệu lực chế độ kế toán. Bộ gom ngày v1.0 tìm cụm so sánh rồi lấy các ngày trong một cửa sổ văn bản rộng, gán cùng vai trò so sánh tài chính cho các ngày thuộc nhiều mệnh đề. Bộ lọc BEGIN_PERIOD sau đó nhận tất cả ứng viên cấp báo cáo này và đếm số ngày khác nhau. Không có ứng viên PAGE_SCOPED trong tập cạnh tranh của hai PDF. Mỗi tài liệu đều trả opening_balance_status là AMBIGUOUS_SOURCE_DATES và không xác định opening_balance_date.

Bằng chứng chỉ ra việc gom ngày quá rộng. Nó chưa chứng minh ngày 01/01/2026 trong Gold có thể được suy ra từ đúng bảng. Nếu chỉ tách mệnh đề, ngày so sánh còn lại ở cấp báo cáo là 31/12/2025. Phạm vi của mệnh đề đó đối với từng bảng thuyết minh còn cần xác minh. Quy tắc exact match hiện hành chấm 31/12 và 01/01 khác nhau. Không dùng Gold để đổi ngày hoặc tự giả định hai mốc tương đương.

## Nhóm BEGIN_PERIOD đã khảo sát

| Tập | Dòng | Chỉ số giá trị | Đã phân giải đúng | Đã phân giải sai | Xung đột | Thiếu ngày | Header có tín hiệu nhưng không có giả thuyết |
|---|---:|---:|---:|---:|---:|---:|---:|
| Development | 27 | 36 | 29 | 0 | 0 | 6 | 1 |
| Adaptation dev | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Adaptation test | 177 | 179 | 0 | 16 | 149 | 10 | 4 |

Nhóm được lấy từ ngữ nghĩa trong trace hoặc nhãn RELATIVE:BEGIN_PERIOD của clean chunk. Số 0 ở Adaptation dev áp dụng cho hai trường máy đọc được này. Nó không xác nhận PDF không có bất kỳ chữ «Số đầu kỳ» nào bị OCR bỏ sót. 23 giả thuyết đúng Development dùng R3_VERIFIED_COMPARATIVE_AS_OF_DATE. Sáu giả thuyết Development và 16 giả thuyết test dùng R3_VERIFIED_FINANCIAL_POSITION_PRIOR_YEAR_END, với kết quả đúng lần lượt 6 và 0.

## Cổng Phase 1

Đã xác minh ngày cạnh tranh, nguồn, quy tắc tạo ứng viên và toàn bộ nhóm có tín hiệu trong các lần chạy đã lưu. Đã chuẩn bị hợp đồng, kế hoạch kiểm thử, tiêu chí chấp nhận và chính sách đối chứng. Điểm còn chặn là đối chiếu ít nhất một bảng cân đối và một bảng thuyết minh của mỗi PDF với căn cứ Gold 01/01/2026, sau đó kiểm tra nguồn cho nhóm fallback Development. Nếu nguồn chưa xác minh được ngày theo quy tắc exact match, giữ từ chối ở các ca đó và không giả định cải thiện. Phase 2 cần thiết kế đủ bằng chứng và sự phê duyệt của người thực hiện khóa luận. Chưa sửa phương pháp, chưa chạy inference mới và chưa truy cập Final.
