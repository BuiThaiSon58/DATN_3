# Nhật ký quyết định — SG-STR

Cập nhật ngày 2026-12-10. Tài liệu này ghi các quyết định đang áp dụng và những mốc lịch sử cần thiết để giải thích kết quả. Bản nhật ký RQ1/RQ2 và nội dung ngữ cảnh cũ được bảo toàn tại commit `d735b75`.

## SG-01 — Phạm vi đồ án

Tập trung vào xác minh và hiệu chỉnh kỳ số liệu trong bảng tài chính PDF. RQ1/RQ2 chuyển sang lịch sử dự án. Các đường dẫn chứa tên cũ vẫn có thể là phụ thuộc triển khai hoặc đường dẫn truy vết. Ký hiệu phương pháp là **SRL, TPR, HSV, TCC, SD**. Các khóa trace cũ như `e1`, `e2`, `c8_parent_group_coverage`, `c7_child_parent_conflict` phục vụ tương thích. [Master Context](MASTER_CONTEXT.md)

## SG-02 — Gold dựa trên ngày tham chiếu có căn cứ nguồn

Giữ Gold gốc và các revision. Chỉ đề xuất ngày khi có bằng chứng áp dụng đúng bảng và cột. Tránh tự chuyển giữa 01/01 và 31/12 hoặc sửa theo prediction. Adaptation có revision 91 và 124. Final v1 đã khóa 174 hiệu chỉnh kỳ, 3.621 dòng đủ điều kiện và 48 dòng EXCLUDED. OCR có thể được ghi log riêng khi còn xác định được ô và kỳ. Gold cùng chính sách loại trừ được khóa trước chấm. [Gold Final v1](../chunk/benchmark/data/final_test/freeze/FINAL_GOLD_V1_FREEZE_MANIFEST.json)

## SG-03 — Giữ lịch sử Phase 3 và chọn v1.1 trước Final

Phase 3 ghi `RETAIN_V1_0` do A05/A07. Các tiêu chí A01–A11 và kết quả lịch sử được giữ làm hồ sơ phát triển. Sau hậu kiểm Gold 124, v1.1 được chọn theo nhiều mục tiêu trên Adaptation, gồm độ đúng, độ phủ, tỷ lệ công bố đúng và chất lượng bằng chứng. v1.0 được giữ làm đối chứng. [Lựa chọn phương pháp](../chunk/benchmark/results/pre_freeze_verification/FINAL_METHOD_SELECTION_REPORT.md) · [Method Freeze](../chunk/benchmark/results/method_freeze/METHOD_FREEZE_MANIFEST.json)

## SG-04 — Khóa cấu hình và đánh giá Final

Giữ sáu cấu hình và cùng evaluator trên mỗi tập. Khóa đầu vào, predictions, metric và mẫu số. Final v1 là đánh giá chính. Final v2 là độ nhạy OCR. Dùng matched subset định trước để đối chiếu và ghi riêng 18 dòng CII Q1 bị mất ở trích xuất. Điểm Final v1 được báo cáo cùng hạn chế và chênh lệch giữa hai phiên bản. [Giao thức Final](../chunk/benchmark/results/method_freeze/FINAL_EVALUATION_PROTOCOL.md) · [Freeze v2](../chunk/benchmark/data/final_test_v2/freeze/FINAL_V2_FREEZE_MANIFEST.json)

## SG-05 — Giữ BASE sau nghiên cứu TTC/SPDI

Giữ v1.1 sau hồi quy tự động. A đạt an toàn nhưng hòa về xếp hạng. B/AB cải thiện trên Adaptation test nhưng giảm độ phủ 6/580 trên Development test, vượt ngưỡng 1 điểm phần trăm đã khóa, và từ chối hai khoảng hợp lệ tại AAA. Hồ sơ giữ kết quả âm, giới hạn giao diện và ca chưa xác minh. Phương pháp được giữ theo tiêu chí hồi quy riêng với lựa chọn phiên bản trước Final. [Kết quả hậu kiểm](CURRENT_STATE.md)

## SG-06 — Lưu và kiểm chứng artifacts

Lưu bằng chứng nguồn đầy đủ ở kho cục bộ và dùng gói rút gọn cho kiểm chứng điểm. Bản đầy đủ có thể sinh khi chạy suy luận, với điều kiện dùng đúng snapshot và đầu vào. `.gitignore` bỏ qua PDF, source evidence mới và gói nghiên cứu lớn Final v1. Đối chiếu commit `546600b` khi cần khôi phục báo cáo hoặc bảng kết quả trên nhánh làm việc. Người dùng quyết định thao tác push. [Vị trí các artifacts](MASTER_CONTEXT.md#5-hồ-sơ-và-cách-chạy)

## 2026-12-17 — Tổ chức lại workspace SG-STR và RQ1/RQ2

- Hợp nhất các module trùng giữa hai cây parser. Hai cấu hình xử lý có hành vi khác nhau nằm trong `src/`.
- `main.py` là điểm chạy chung. Các lượt RQ mới ghi vào `results/`. Benchmark dùng các đường dẫn snapshot, dữ liệu và kết quả đã khóa.
- Xem [biên bản refactor](migration/WORKSPACE_REFACTOR.md) để tra kết quả kiểm tra.
