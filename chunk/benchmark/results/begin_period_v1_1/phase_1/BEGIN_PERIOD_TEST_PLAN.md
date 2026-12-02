# Kế hoạch kiểm thử BEGIN_PERIOD

Các ca BP01–BP12 và BP15 dùng bảng, cột, ngày và trích đoạn nguồn cố định. Mỗi ca xác minh cả kết quả kỳ lẫn lý do và dấu vết. Ngày minh họa là giá trị của fixture, không phải mặc định của phương pháp.

| ID | Đầu vào | Kết quả bắt buộc |
|---|---|---|
| BP01 | Header cột đầu kỳ xác nhận 10/02/2026 theo nguồn | POINT_IN_TIME 2026-02-10 |
| BP02 | Cột và chú thích đúng bảng cùng xác nhận 10/02/2026 | 2026-02-10 và giữ cả hai bằng chứng |
| BP03 | Ngày 10/02 áp dụng, 01/01 thuộc trang khác và có căn cứ loại trừ | Chọn 10/02, đánh dấu 01/01 NOT_APPLICABLE |
| BP04 | Hai bảng cùng trang. Bảng đích xác nhận 10/02, bảng kia ghi 01/01 | Chọn 10/02, ghi rõ bảng của ngày bị loại |
| BP05 | Hai nguồn áp dụng cho cùng cột, 10/02 và 01/01 | Từ chối vì xung đột, giữ cả hai ngày |
| BP06 | Chỉ có nhãn Số đầu kỳ | Từ chối vì thiếu bằng chứng |
| BP07 | 10/02 áp dụng, 01/01 chưa xác minh được phạm vi | Từ chối, giữ 01/01 UNVERIFIED |
| BP08 | Nguồn đúng cột ghi 01/01/2026 | POINT_IN_TIME 2026-01-01 |
| BP09 | Mệnh đề xác nhận cột đối chiếu lấy 31/12/2025, có liên kết đúng bảng | POINT_IN_TIME 2025-12-31 |
| BP10 | Bảng xác nhận ngày đầu kỳ 01/04/2026 | POINT_IN_TIME 2026-04-01 |
| BP11 | Niên độ bắt đầu tháng 7, bảng xác nhận 01/10/2025 là ngày đầu kỳ | POINT_IN_TIME 2025-10-01 |
| BP12 | Cuối kỳ xác định đúng, đầu kỳ còn xung đột | ABSTAIN toàn dòng, không phát hành ánh xạ một phần |
| BP13 | Fixture thực từ 29 giả thuyết đúng của Development | Bảo toàn ngày đã xác minh và kết quả trước–sau. Kiểm tra riêng 6 giả thuyết fallback của ADP |
| BP14 | Dòng không dùng BEGIN_PERIOD, và dòng dùng nhiều ngữ nghĩa | Các đầu ra ngoài BEGIN_PERIOD giữ nguyên theo từng trường |
| BP15 | Cùng ngày 01/01 ở header đích và ở câu hiệu lực chế độ | Chọn nhờ header. Câu hiệu lực là NOT_APPLICABLE dù trùng ngày |

Fixture thực lấy từ BEGIN_PERIOD_COHORT.jsonl. Ví dụ ADP Q2/2025 trang 8, chunk p0008_table_001, giá trị 1, trước đây phân giải đúng 31/12/2024. Với BID và GAS, dùng trích đoạn thuyết minh trang 16 để kiểm thử việc tách mệnh đề. Chỉ dùng kỳ đích của 149 dòng làm kỳ vọng regression sau khi xác minh quan hệ giữa ngày trên nguồn và ngày Gold. Không đưa Gold vào đầu vào resolver.
