# Phase 2 — Kiểm tra fixture trước triển khai

**PHASE_2_BLOCKED** tại BP20. Đã xác minh các hash của hồ sơ Phase 1 và 168 file trong snapshot v1.0.

Ở ADP Q2/2025, ảnh PDF trang 32 in 31/12/2024 trong phần số liệu so sánh, nhưng OCR đã khóa mất ngày đó. Trang 14 xác nhận niên độ kết thúc 31/12 và trang 8 ghi «Số đầu kỳ» mà không in ngày. Mệnh đề trang 32 nói chung về báo cáo tài chính năm 2024. Hợp đồng hiện hành yêu cầu xác minh rằng ngày đối chiếu áp dụng đúng báo cáo và cột đích. Ghép quy tắc niên độ với năm báo cáo chưa đáp ứng yêu cầu xác minh phạm vi này. Sáu giả thuyết Development cần bảo vệ đều dùng fallback v1.0, vốn lấy ngày chốt cục bộ rồi suy ra cuối năm trước.

Ngày đúng trên ảnh đã được xác nhận. Phần chưa tái lập được là liên kết máy đọc được giữa ngày đó và cột đích theo hợp đồng đã khóa. Không lấy kỳ Gold hay kỳ do v1.0 suy ra để làm bằng chứng inference.

Dừng tại bước xác minh fixture theo yêu cầu Phase 2. Các fixture còn lại chưa được duyệt hết. Chưa chỉnh implementation, chưa chạy tests hay inference, chưa bổ sung Semantic V3 Adaptation dev và chưa tạo prediction freeze. Gold, chuỗi artifacts đã khóa và release v1.0 giữ nguyên. Không truy cập Final.

Phương án tối thiểu để xem xét lại là tìm dấu vết nguồn có sẵn xác nhận quan hệ với cột đích. Nếu cần đổi chính sách liên kết bằng chứng hoặc trích xuất, phải đưa thay đổi về Phase 1 để phê duyệt lại.
