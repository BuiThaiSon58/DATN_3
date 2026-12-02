# Giao thức đánh giá Final v2

Tập gồm 44 PDF từ 22 doanh nghiệp. Ba PDF được chọn để ép OCR theo thống kê đầu vào Final v1 trước khi xem kết quả SG-STR.

Đơn vị chấm là 3.686 dòng được duyệt. Độ chính xác tập kỳ kiểm tra các kỳ của cả dòng. Độ chính xác ánh xạ kiểm tra kỳ của từng giá trị theo chỉ số trong kết quả trích xuất. Bằng chứng PDF xác minh ô, cột và kỳ của từng giá trị.

Suy luận dùng PDF và kết quả trích xuất. Gold được dùng ở bước chấm sau khi lưu kết quả suy luận. KEEP_VERIFIED và RECONCILE là các quyết định công bố. Độ chính xác công bố tính trên số dòng công bố. Độ bao phủ công bố tính trên 3.686 dòng được duyệt. Khi ABSTAIN, giữ ánh xạ trích xuất ban đầu để chấm kết quả cuối.

Báo cáo phải ghi rõ phiên bản benchmark. Phạm vi chấm là các dòng đã được trích xuất và duyệt.

Bản đồng bộ có 48 record EXCLUDED. Final v2 dùng cho phân tích độ nhạy OCR. So sánh ghép cặp giới hạn ở các dòng có tương ứng đã xác định. Khi báo cáo toàn bộ v2, ghi riêng các dòng thêm, mất hoặc thay đổi trong [hồ sơ đồng bộ](gold_sync_audit/SYNC_MANIFEST.json).
