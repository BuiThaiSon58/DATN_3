# Quản lý phiên bản cấu hình đối chứng

Giữ nguyên result và cấu hình v1.0 của RB, Semantic V3, Pre-HSV và SG-STR. Cả bốn đi qua resolver chung. Từng cấu hình có thể tới nhánh BEGIN_PERIOD hoặc dừng sớm tùy bằng chứng và cấu hình. Đường xuất kết quả phải chứa phiên bản resolver để phân biệt.

Cấu hình chính thức hiện dùng SEMANTIC_V3, bật kiểm tra điều kiện công bố và dùng verified_membership. So sánh HSV của ứng viên v1.1 phải ghép Pre-HSV và SG-STR cùng resolver v1.1, cùng dữ liệu và cùng cờ công bố. RB/Semantic V3 lịch sử giữ nhãn v1.0 và dùng làm mốc lịch sử. Nếu đưa RB/Semantic V3 vào phép so sánh dùng chung resolver, chạy cấu hình đó và lưu phiên bản riêng. Extracted lấy từ cùng đầu vào cố định.
