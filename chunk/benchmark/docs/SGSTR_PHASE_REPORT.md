# Báo cáo nghiên cứu SG-STR v1.1

**Trạng thái hiện tại.** Phase 3 đề xuất `RETAIN_V1_0` theo Gold có 91 hiệu chỉnh. Sau Phase 3, lần hậu kiểm trên Gold có 124 hiệu chỉnh cho thấy v1.1 đạt kết quả tốt hơn trên Adaptation. Người thực hiện khóa luận chưa phê duyệt chọn phiên bản chính thức. Final v1/v2 chưa được đánh giá trong vòng nghiên cứu này.

## Phase 1 · Xác minh vấn đề và chốt giao thức

Phân tích `BEGIN_PERIOD` xác định ngày so sánh, ngày bắt đầu niên độ và ngày hiệu lực chế độ kế toán có thể cùng xuất hiện trong tài liệu. Ngày Gold phải thể hiện đúng tham chiếu của nguồn. Với “Số đầu kỳ”, cần xác minh cả vai trò của ngày trong mệnh đề nguồn và tính áp dụng của bằng chứng đối với bảng và cột đích.

Gold Adaptation vòng đầu hiệu chỉnh 91 ánh xạ, gồm 65 BID và 26 GAS. Mẫu đánh giá giữ 1.926 dòng Adaptation dev, 997 dòng Adaptation test, 16 dòng `EXCLUDED` và 812 dòng Development đã duyệt. Chấm lại v1.0 trên bản hiệu chỉnh giữ nguyên điểm. Cả 91 dòng vẫn `ABSTAIN` và sai. Các nhãn đầu kỳ chưa xác minh được giữ trong mẫu chính và được báo cáo độ nhạy riêng.

Amendment trước implementation xác nhận sáu giả thuyết ADP Q2/2025 thiếu bằng chứng máy đọc được. Ngày Gold 31/12/2024 được giữ và hành vi kỳ vọng là `UNRESOLVED` rồi `ABSTAIN` toàn dòng. 23 giả thuyết ADP Q2/2026 vẫn phải được bảo toàn. Tiêu chí A05 cấm phát sinh công bố sai mới. A07 yêu cầu trace đủ chứng minh phạm vi áp dụng. So sánh hai phiên bản sử dụng cùng Gold revision, cùng evaluator và cùng mẫu số.

[Manifest Phase 1](../results/begin_period_v1_1/phase_1/PHASE_1_FINAL_MANIFEST.json) · [Hợp đồng BEGIN_PERIOD](../results/begin_period_v1_1/phase_1/BEGIN_PERIOD_CONTRACT_FINAL.md) · [Amendment đã khóa](../results/begin_period_v1_1/phase_1_amendment_reopening_20261128/PHASE_1_AMENDMENT_MANIFEST.json) · [Tiêu chí A01–A11](../results/begin_period_v1_1/phase_1_amendment_reopening_20261128/ACCEPTANCE_CRITERIA_AMENDED.json)

## Phase 2 · Triển khai và khóa predictions

Ứng viên v1.1 chỉ thay nhánh `BEGIN_PERIOD` trong TPR. Resolver phân loại bằng chứng thành `APPLICABLE`, `NOT_APPLICABLE` hoặc `UNVERIFIED`. Khi còn nhiều ngày cạnh tranh hoặc thiếu bằng chứng xác minh, resolver giữ `ABSTAIN` toàn dòng. Trace lưu PDF, trang, bảng, cột, mệnh đề, vai trò, lý do áp dụng và ngày được chọn.

| Tập | Record inference | Thay đổi trong phạm vi BEGIN_PERIOD | ABSTAIN → phát hành | Phát hành → ABSTAIN |
|---|---:|---:|---:|---:|
| Development | 812 | 27 | 0 | 6 |
| Adaptation dev | 1.936 | 0 | 0 | 0 |
| Adaptation test | 1.003 | 175 | 127 | 16 |

Đối chiếu 3.751 record cho thấy 0 thay đổi ngoài `BEGIN_PERIOD`. SRL khớp trên cả ba tập. Đạt 29/29 giả thuyết bắt buộc, 110/110 test lịch sử v1.0 và 22/22 test v1.1. Kiểm tra 210 trace và 60 trường hợp `ABSTAIN` toàn dòng. Đã bổ sung baseline Semantic V3 v1.0 Adaptation dev và khóa 32 tệp đầu ra của tám lượt inference trước khi chấm Gold. Kết quả cổng là `PHASE_2_READY`.

[Hồi quy từng dòng](../results/begin_period_v1_1/phase_2_reopened_20261128/locked_regression/REGRESSION_REPORT.json) · [Prediction freeze](../results/begin_period_v1_1/phase_2_reopened_20261128/PREDICTION_FREEZE_MANIFEST.json) · [Snapshot và hướng dẫn tái lập](../results/begin_period_v1_1/phase_2_reopened_20261128/REPLAY.md)

## Phase 3 · Chấm so sánh trên Gold hiệu chỉnh 91 ánh xạ

PS-EM và VPM-EM theo dòng trùng nhau trong các kết quả dưới đây. Adaptation test đã được quan sát trong quá trình phát triển v1.1.

| Tập | v1.0 | v1.1 | Chênh lệch số dòng đúng |
|---|---:|---:|---:|
| Development | 735/812 · 90,52% | 729/812 · 89,78% | −6 |
| Adaptation dev | 1.298/1.926 · 67,39% | 1.298/1.926 · 67,39% | 0 |
| Adaptation test | 716/997 · 71,82% | 807/997 · 80,94% | +91 |
| Adaptation gộp | 2.014/2.923 · 68,90% | 2.105/2.923 · 72,02% | +91 |

Trong 127 dòng chuyển từ `ABSTAIN` sang phát hành, 91 đúng và 36 lệch Gold. Cả 36 thuộc nhóm chưa xác minh ngày ở cấp bảng. 16 công bố sai cũ được rút. Sáu dòng Development mất độ đúng thuộc ngoại lệ ADP đã khóa. Không có false correction mới và cải thiện ròng trên ba tập là 85 dòng đúng. A05 không đạt vì có công bố sai mới theo mẫu chính. A07 không đạt vì bảy vùng bảng dựa vào cặp số dư nhưng dấu vết chưa chứng minh độc lập liên kết khoản mục và cột. Phase 3 ghi đề xuất `RETAIN_V1_0`.

Đối chứng Adaptation bao gồm Extracted, Rule-Based, Semantic V3 và Pre-HSV theo đúng phiên bản resolver đã khai báo. Trên Adaptation test, Semantic V3 v1.1, Pre-HSV v1.1 và SG-STR v1.1 đều có 807/997 dòng đúng. So với Semantic V3, Pre-HSV giảm coverage từ 68,41% xuống 47,54% và giữ 55 công bố sai. Thêm HSV giảm số công bố sai còn 46 và coverage còn 42,73%. Điểm Development chỉ so sánh cặp SG-STR chính và Extracted vì thiếu predictions đã khóa cho các cấu hình đối chứng tương ứng.

[Kết quả đầy đủ và mẫu số](../results/begin_period_v1_1/phase_3_20261128/OVERALL_COMPARISON.json) · [Baseline và ablation](../results/begin_period_v1_1/phase_3_20261128/BASELINE_COMPARISON.json) · [Kiểm tra tiêu chí](../results/begin_period_v1_1/phase_3_20261128/ACCEPTANCE_REPORT.json) · [Manifest Phase 3](../results/begin_period_v1_1/phase_3_20261128/PHASE_3_MANIFEST.json)

## Hậu kiểm sau Phase 3 · Gold hiệu chỉnh tổng cộng 124 ánh xạ

Rà PDF theo 36 dòng lệch Gold trước đó xác minh được ngày 31/12/2025 cho 33 dòng, gồm 24 BID và 9 GAS. Bằng chứng bổ sung là dẫn chiếu trực tiếp từ báo cáo tình hình tài chính đến số thuyết minh đích. Ba dòng BID trang 45 thuộc thuyết minh tiền và tương đương tiền có liên kết với báo cáo lưu chuyển tiền tệ. Chưa xác định được ngày đầu kỳ duy nhất nên giữ nhãn cũ. Nhật ký cũng ghi ba sai khác OCR. Bản mới đổi đúng 33 trường ngày, giữ nguyên trạng thái và mẫu số. Đợt này là rà soát có mục tiêu sau khi quan sát Phase 3.

| Chỉ số trên Adaptation test | v1.0 | v1.1 |
|---|---:|---:|
| PS-EM và VPM-EM | 716/997 · 71,82% | 840/997 · 84,25% |
| Sửa đúng trên mismatch ban đầu | 86/361 · 23,82% | 210/361 · 58,17% |
| False corrections | 6 | 6 |
| Phát hành đúng / sai | 289 / 26 | 413 / 13 |
| Issuance precision | 91,75% | 96,95% |
| Issuance coverage | 31,59% | 42,73% |

Adaptation dev vẫn là 1.298/1.926 cho cả hai phiên bản. Adaptation gộp tăng từ 2.014/2.923 (68,90%) lên 2.138/2.923 (73,14%). v1.1 giảm tổng công bố sai trên Adaptation test từ 26 xuống 13, đồng thời có ba công bố mới chưa khớp Gold ở BID trang 45. A05 vẫn còn ba trường hợp theo nhãn hiện hành. A07 cần đánh giá theo bằng chứng mà resolver thực sự dùng trong inference. Hậu kiểm giữ nguyên predictions và kết luận Phase 3 đã lưu. Phiên bản chính thức vẫn chờ phê duyệt.

[Rà soát nguồn 36 dòng](../results/begin_period_v1_1/gold_36_source_reaudit_20261128/GOLD_36_SOURCE_REVIEW.md) · [Manifest Gold 124](../results/begin_period_v1_1/gold_opening_date_revision_124_20261128/manifest.json) · [Chấm lại trên Gold mới](../results/begin_period_v1_1/adaptation_gold124_rescore_20261128/OVERALL_COMPARISON.json)

## Tra cứu artifacts

Báo cáo này là điểm đọc chung. Các báo cáo gốc mà manifest đã ghi SHA-256 vẫn ở đường dẫn lịch sử và phục vụ đối chiếu. `results/begin_period_v1_1/` giữ hồ sơ từng cổng, Gold revisions, predictions đã khóa và kết quả hậu kiểm.
