# Tính hợp lệ của baseline và ablation

| Cấu hình | Snapshot / E2 | Publication gate | C8 / HSV | SRL, TPR, C7, SD | Ngưỡng |
|---|---|---|---|---|---|
| Extracted | Chấm đầu vào gốc | — | — | — | — |
| Rule-Based | v1.0 / ABC | Tắt | pre_verified_membership | Có | Chung |
| Semantic V3 | v1.1 / SEMANTIC_V3 | Tắt | pre_verified_membership | Có | Chung |
| SG-STR Pre-HSV | v1.1 / SEMANTIC_V3 | Bật | pre_verified_membership | Có | Chung |
| SG-STR v1.0 | v1.0 / SEMANTIC_V3 | Bật | verified_membership | Có | Chung |
| SG-STR v1.1 | v1.1 / SEMANTIC_V3 | Bật | verified_membership | Có | Chung |

Ngưỡng SRL lấy từ `locate_source_row`: tổng ≥ 0,80, giá trị ≥ 0,75, nhãn ≥ 0,70 hoặc bbox ≥ 0,60, chênh ứng viên thứ hai ≥ 0,10 nếu có. TPR chung dùng dung sai ngang 0,08 chiều rộng trang và cửa sổ dò child/parent 8/4 dòng trong bộ căn chỉnh legacy. Runner dùng `table_allow_single_row=true` và `line_y_tolerance_ratio=0.5`. Các quy tắc ngữ nghĩa có sẵn vẫn nằm trong snapshot. BEGIN_PERIOD v1.1 dùng đúng một ngày đủ điều kiện và vắng ứng viên chưa xác minh có thể đổi ngày, không có ngưỡng điểm mới. C8/C7 và SD dùng điều kiện logic. Extracted lấy trường original từ evaluator trên cùng chunks, không có lượt chạy hay precision công bố riêng.

## Đối chiếu

- Semantic V3 v1.1 → Pre-HSV v1.1 đổi cờ publication gate. Cờ này đồng thời bật kiểm tra applicability và trì hoãn commit. Diễn giải tác động của cả cơ chế theo cờ, vì thiết kế không tách hai hành vi.
- Pre-HSV v1.1 → SG-STR v1.1 chỉ đổi C8 sang verified_membership. Pre-HSV vẫn kiểm tra tính liên tục và nhất quán nhóm parent theo contract cũ. Chênh lệch đo tác động của **hai contract C8**, có thể làm đổi lượt đến C7 và quyết định cuối.
- SG-STR v1.0 → v1.1 đổi snapshot BEGIN_PERIOD, giữ E2, gate, C8 và ngưỡng. So sánh cặp đo tác động tổng của bản cải tiến BEGIN_PERIOD, gồm các hệ quả downstream.
- Rule-Based → Semantic V3 v1.1 đổi cả ABC → Semantic V3 và resolver snapshot. So sánh này không cô lập Semantic V3. Semantic V3 chạy V2 trước, giữ kết quả V2 đã PASS và chỉ thử V3 cho các nhóm lỗi được code chỉ định.
- Các cặp còn lại gồm nhiều thay đổi cấu hình hoặc đối chiếu toàn pipeline với Extracted. Ma trận JSON ghi đủ 15 cặp. Các diễn giải đơn yếu tố phụ thuộc vào xác nhận cùng PDF, OCR, chunks, phụ thuộc và tập mẫu tại Final.

Manifests Adaptation dev/test xác nhận ba cấu hình v1.1 và hai lượt SG-STR v1.0 dùng cùng hash clean chunks. RB lịch sử ở dev `dev_abc` và test `refactor_regression/rule_based` xác nhận ABC, gate tắt, C8 cũ, cùng hash chunks. Thư mục RB test lịch sử còn manifest và kết quả chấm tham chiếu, thiếu ba tệp predictions/evidence/page-processing ở vị trí đó. Xác minh cấu hình RB cho Final dựa vào archive v1.0 và cấu hình `rule_based.json` đã khóa, còn bộ điểm lịch sử có giới hạn truy vết tệp thô. Giao thức Final tạo predictions từ archive được chỉ định.

Nguồn: [ma trận](METHOD_CONFIGURATION_MATRIX.json), [baseline policy lịch sử](../begin_period_v1_1/phase_1/BASELINE_VERSION_POLICY_FINAL.md), [inference manifest](../begin_period_v1_1/phase_2_reopened_20261128/INFERENCE_MANIFEST.json).
