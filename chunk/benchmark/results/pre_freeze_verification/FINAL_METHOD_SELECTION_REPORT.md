# Lựa chọn phương pháp SG-STR

Theo quyết định của người thực hiện khóa luận, **SG-STR v1.1** là phương pháp chính thức được chọn sau cải tiến BEGIN_PERIOD. SG-STR v1.0 là phương pháp ban đầu và đối chứng so sánh phiên bản. Đây là quyết định nghiên cứu hậu kiểm trên Adaptation. A01–A11 được giữ nguyên trong hồ sơ lịch sử. Kết quả Phase 3 `RETAIN_V1_0` và hai hạn chế A05/A07 vẫn có hiệu lực mô tả vòng đánh giá đó.

Trên Gold revision 124, với predictions đã khóa, Adaptation test tăng từ 716/997 lên 840/997 trên cả PS-EM và VPM-EM. Precision công bố tăng từ 91,75% lên 96,95%, coverage từ 31,59% lên 42,73%, tổng công bố sai từ 26 xuống 13. Trong 13 công bố sai của v1.1, 10 tồn tại ở v1.0 và ba mới lệch Gold. Kết quả hậu kiểm được trình bày riêng với Phase 3 trên revision 91. Adaptation đã được quan sát, và 33 hiệu chỉnh bổ sung là rà soát có mục tiêu sau Phase 3.

Đối tượng đề nghị Method Freeze là chính archive v1.1 Candidate đã tạo predictions được đánh giá, SHA-256 `c4ce4195b54dd51a823c3c7eaa2839a5e3b5fb6634bd19ce90b8bfe078342fec`. Chính sách Final, sáu cấu hình và giới hạn diễn giải đi kèm hồ sơ. Method Freeze chính thức chờ người dùng phê duyệt.

Nguồn: [Phase 3](../begin_period_v1_1/phase_3_20261128/PHASE_3_REPORT.md), [hậu kiểm Gold 124](../begin_period_v1_1/adaptation_gold124_rescore_20261128/OVERALL_COMPARISON.json), [kiểm toán trước lựa chọn](../final_method_selection_audit/FINAL_METHOD_SELECTION_PROPOSAL.md).
