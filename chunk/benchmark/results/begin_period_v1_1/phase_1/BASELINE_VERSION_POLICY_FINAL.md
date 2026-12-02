# Chính sách phiên bản đối chứng và dữ liệu tham chiếu

Mọi so sánh Adaptation dùng cùng bản Gold hiệu chỉnh ngày 28/11 và evaluator hiện hành. Dùng chính các artifact trong BASELINE_RESCORE.json. Extracted được chấm qua các trường original của evaluator trên cùng đầu vào. Kết quả lịch sử giữ nguyên vị trí và nhãn phiên bản.

Đối chứng RB dùng ABC với cờ công bố tắt và pre_verified_membership. Semantic V3 dùng SEMANTIC_V3 với cờ công bố tắt và pre_verified_membership. Pre-HSV bật cờ công bố và giữ pre_verified_membership. SG-STR v1.0 bật cờ công bố và dùng verified_membership. Manifest lịch sử Semantic V3 dev không đủ trường để xác nhận đúng cấu hình. Không dùng nhầm các kết quả các stage hoặc Pre-HSV cho ô trống này.

Kế hoạch bổ sung tại Phase 2 đã được phê duyệt: chạy Semantic V3 trên đúng split Adaptation dev từ snapshot v1.0, giữ PDF, OCR, chunks và ba tham số của cấu hình đối chứng. Lưu tại phase_2/reference_v1_0/adaptation_dev/semantic_v3, khóa SHA-256 trước khi mở Gold. Chấm bằng Gold revision đã khóa tại Phase 3. Nếu không có kết quả hợp lệ, ghi thiếu baseline trong comparative evaluation, không lấy số từ cấu hình khác. Ô trống không chặn phê duyệt thiết kế Phase 1.

Khi cô lập HSV với ứng viên v1.1, chạy Pre-HSV và SG-STR với cùng resolver v1.1, cờ công bố và đầu vào. Nếu đo riêng ảnh hưởng resolver trên RB hoặc Semantic V3, lưu kết quả theo phiên bản mới. Chỉ chọn các cấu hình cho Final sau cổng chấp nhận Phase 3.
