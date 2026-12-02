# Kết quả rà soát tính đầy đủ của bằng chứng BP20

**EVIDENCE_INSUFFICIENT.** Bằng chứng cho người đọc và bằng chứng dùng được trong inference cần được phân biệt. Phase 2 vẫn bị chặn.

## ADP Q2/2025

Đã rà lớp chữ của 32 trang PDF, nội dung OCR đã khóa của cả 32 trang và token OCR quanh mệnh đề ở trang 32. Chỉ trang 1 có lớp chữ. Trên ảnh trang 32 đọc được 31/12/2024. Lớp chữ và OCR đã khóa không có ngày đầy đủ này. OCR giữ được năm 2024 trong mệnh đề về báo cáo tài chính so sánh. Trang 14 xác nhận niên độ kết thúc 31/12 hằng năm.

Trang 8 có cột Số đầu kỳ. Bảng giá trị ghi sổ ở trang 32 lặp lại các số đầu kỳ của tiền, đầu tư và phải thu khách hàng. Đây là căn cứ liên kết các số dư giữa hai bảng. Mệnh đề về báo cáo so sánh vẫn nêu chung báo cáo tài chính, chưa gắn ngày kết thúc năm với chính cột đầu kỳ. Điều này quan trọng vì tài liệu có nhiều báo cáo và bìa ghi kỳ tháng 4–6 trong khi bảng cân đối ghi ngày 31/03. Không lấy metadata của bìa để thay cho căn cứ của cột.

- **DIRECT_SOURCE_RESOLUTION.** Ngày đọc được từ header hoặc mệnh đề có phạm vi áp dụng đã xác minh. Ngày trên ảnh trang 32 có thể kiểm tra bằng mắt, nhưng mất ở các đầu vào máy đọc hiện có.
- **DERIVED_SOURCE_RESOLUTION.** Về nguyên tắc có thể suy ngày từ năm so sánh và mốc kết thúc niên độ nếu có liên kết đã xác minh giữa đúng báo cáo, đúng kỳ và cột đích. Với BP20, có đủ yếu tố để tính ra ngày khả dĩ nhưng còn thiếu liên kết này.
- **UNVERIFIED_RESOLUTION.** Phân loại của BP20 theo hợp đồng đã duyệt. Không bổ sung ngày đọc bằng mắt vào đầu vào inference, cũng không dùng kết quả đúng của v1.0 để chứng minh quan hệ nguồn.

Đã rà sáu phản ví dụ: đầu quý, niên độ lệch năm dương lịch, điều chỉnh số đầu kỳ, ngày thuộc báo cáo khác, ngày riêng của cột và nhiều ngày cạnh tranh. Chi tiết trong BP20_COMPOSITIONAL_EVIDENCE_AUDIT.json. Chưa đề xuất thay đổi hợp đồng vì chuỗi bằng chứng hiện tại chưa đủ cho BP20.

## Các fixture còn lại

Đã rà BP01–BP21 ở cấp thiết kế và kiểm tra căn cứ nguồn cho toàn bộ 29 giả thuyết cần bảo vệ của BP13. Sáu giả thuyết ADP Q2/2025, gồm BP20, cùng vướng một blocker. Với 23 giả thuyết ADP Q2/2026, tìm thấy mệnh đề quy chiếu báo cáo tình hình tài chính tới 31/12/2025 ở trang 35 và dấu vết liên kết các bảng trang 23, 24, 27, 35. Đây là đánh giá khả năng chuẩn bị fixture, chưa xác nhận chương trình sẽ phân giải đúng. Hai trích đoạn BID/GAS dùng cho BP16–BP18 còn đủ bằng chứng để kiểm tra tách mệnh đề và phạm vi.

Không phát hiện blocker nguồn độc lập khác trong phần đã rà. BP14 và kiểm thử hồi quy theo hành vi vẫn phải thực hiện nếu Phase 2 được mở lại. Giữ nguyên kỳ vọng BP20 và acceptance criteria. Không sửa implementation, OCR, Gold revision hoặc release, và không truy cập Final.
