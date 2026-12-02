# Thiết kế thực nghiệm SG-STR cho khóa luận

## Sáu cấu hình

| Mã trình bày | Cấu hình | ID đã khóa | Vai trò | Snapshot | E2 | Publication gate | Contract C8 |
|---|---|---|---|---|---|---|---|
| B0 | Extracted | `extracted` | Đối chứng đầu vào | — | — | — | — |
| B1 | Rule-Based (ABC) | `rule_based` | Đối chứng dựa trên quy tắc | v1.0 | `ABC` | Tắt | `pre_verified_membership` |
| B2 | SG-STR v1.0 | `sgstr_v1_0` | Đối chứng phiên bản | v1.0 | `SEMANTIC_V3` | Bật | `verified_membership` |
| A1 | Semantic V3 | `semantic_v3` | Cấu hình ablation | v1.1 | `SEMANTIC_V3` | Tắt | `pre_verified_membership` |
| A2 | SG-STR Pre-HSV | `pre_hsv` | Cấu hình ablation | v1.1 | `SEMANTIC_V3` | Bật | `pre_verified_membership` |
| M | SG-STR v1.1 | `sgstr_v1_1` | Phương pháp đề xuất | v1.1 | `SEMANTIC_V3` | Bật | `verified_membership` |

Các mã B0–M dùng để trình bày trong khóa luận. Các tham số đã được đối chiếu với [ma trận đã khóa](../pre_freeze_verification/METHOD_CONFIGURATION_MATRIX.json).

## Thực nghiệm và biểu đồ

| Mã | Thực nghiệm | Trình bày |
|---|---|---|
| E1 | Baseline Comparison | Sáu cấu hình trên cùng các dòng đủ điều kiện. Vẽ PS-EM và VPM-EM dạng cột nhóm. Final v1 có 3.621 dòng đủ điều kiện. |
| E2 | Publication Gate and C8 Ablation | So sánh A1, A2 và M theo PS-EM, VPM-EM, issuance precision và issuance coverage. |
| E3 | BEGIN_PERIOD Improvement | So sánh B2 và M trên toàn bộ tập, nhóm BEGIN_PERIOD và phần bù. Khóa quy tắc xác định nhóm từ đầu vào trước khi xem predictions. Báo cáo mẫu số và chênh lệch điểm phần trăm. |
| E4 | OCR Sensitivity Analysis | So sánh Final v1 và v2 trên các dòng đủ điều kiện ghép cặp theo giao thức Final. |

E1–E3 dùng chung đầu ra từ một đợt chạy sáu cấu hình. Các biểu đồ Development và Adaptation hiện có là kết quả nghiên cứu trên hai tập tương ứng.

## Diễn giải các cặp so sánh

- **B0 → B1** đo mức cải thiện từ đầu vào trích xuất khi áp dụng cấu hình ABC. **B0 → M** đo kết quả của toàn bộ cấu hình đề xuất so với đầu vào.
- **B1 → A1** đổi cả cấp E2 và snapshot, nên chỉ báo cáo chênh lệch hiệu năng giữa hai cấu hình.
- **A1 → A2** đổi publication gate, gồm kiểm tra phạm vi áp dụng và trì hoãn công bố.
- **A2 → M** đổi contract C8. A2 vẫn kiểm tra cấu trúc theo `pre_verified_membership`.
- **B2 → M** giữ E2, publication gate và C8. Đối chiếu nội dung hai archive đã kiểm tra SHA-256 cho thấy mã thực thi sửa `temporal_pipeline.py` và thêm `begin_period.py`. Chênh lệch đo tác động tổng của cải tiến BEGIN_PERIOD, gồm các hệ quả ở những bước sau. Xem [báo cáo đối chiếu mã nguồn](../begin_period_v1_1/phase_2_reopened_20261128/IMPLEMENTATION_DIFF.md).

Kết luận về hiệu năng giới hạn ở các cấu hình và tập đánh giá trong thiết kế này.
