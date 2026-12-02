# Hồ sơ cần giữ và các tệp có thể dọn

- **Dùng cho Final.** Giữ `releases/v1.1`, snapshot gốc dưới `results/begin_period_v1_1/phase_2_reopened_20261128`, `results/method_freeze`, ma trận trong `pre_freeze_verification`, evaluator, Gold và cả hai bộ freeze dữ liệu. Manifest còn tham chiếu snapshot ở đường dẫn gốc.
- **Đã khóa cùng dữ liệu.** Giữ `data/final_test/freeze/audit` và `data/final_test_v2/gold_sync_audit` nếu giữ các manifest hiện hành. Chúng chứa nhật ký, quyết định và checksum dùng để xác minh.
- **Lịch sử nghiên cứu.** Giữ báo cáo Phase 1–3, `final_method_selection_audit`, Gold Adaptation và hậu kiểm khi cần tái lập căn cứ chọn phương pháp. Nếu cần giải phóng workspace, có thể lưu trữ các nhóm này sau khi kiểm tra chuỗi tham chiếu. Xóa riêng thư mục gốc có thể làm mất dữ liệu mà hồ sơ khác trỏ tới.
- **Có thể dọn.** Cache Python sinh lại được. Ảnh hoặc phiếu nháp có thể xóa khi không thuộc manifest hiện hành và không còn dùng để truy vết. Không có quyết định xóa audit lịch sử trong lượt này.

Thay đổi bố cục ở lượt này gồm thêm bản sao byte-identical của snapshot v1.1 trong release, và thêm chỉ mục cho mã nguồn và kết quả. Đường dẫn đã khóa giữ nguyên.
