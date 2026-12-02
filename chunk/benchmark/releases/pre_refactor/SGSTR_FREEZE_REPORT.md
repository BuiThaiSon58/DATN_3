# Báo cáo khóa phương pháp SG-STR

Ngày khóa **25/11/2026**. Cấu hình chính **SG-STR** và đối chứng **SG-STR (Pre-HSV)** đã qua kiểm tra hồi quy từng record trên `adaptation/test`. Snapshot mã và cấu hình được lưu cùng báo cáo. Tập `final data` đã qua kiểm tra đầu vào và chưa được chạy inference.

## Cấu hình đã khóa

Luồng kiến trúc là **SRL → TPR → HSV → TCC → SD**. SRL định vị dòng bảng trên PDF. TPR dùng Semantic V3, dựng tiêu đề theo cột và kiểm tra tính áp dụng của kỳ đề xuất. HSV xác minh độc lập phạm vi tiêu đề cha khi ánh xạ phụ thuộc vào nó. TCC kiểm tra xung đột thời gian. SD chỉ phát hành kỳ cho toàn record khi các kiểm tra đạt, rồi chọn `KEEP_VERIFIED` hoặc `RECONCILE`. `ABSTAIN` giữ temporal provenance trích xuất.

| Cấu hình | E2 | Cổng phát hành | Contract phạm vi |
|---|---|---|---|
| Extracted | Kỳ ban đầu của chunk | — | — |
| RB | `ABC` | Tắt | `pre_verified_membership` |
| Semantic V3, chạy lại bằng mã hiện tại | `SEMANTIC_V3` | Tắt | `pre_verified_membership` |
| SG-STR (Pre-HSV) | `SEMANTIC_V3` | Bật | `pre_verified_membership` |
| **SG-STR** | `SEMANTIC_V3` | Bật | `verified_membership` |

Pre-HSV giữ kiểm tra phạm vi cũ. Semantic V3 trong bảng là cấu hình có thể tái lập từ snapshot hiện tại. Mốc Semantic V3 lịch sử trước các cải tiến A/B/C được ghi theo các artifact đã lưu.

SRL dùng điểm tổng **0,25 × bbox + 0,30 × nhãn dòng + 0,40 × dãy giá trị + 0,05 × tiêu đề bảng**. Điều kiện chấp nhận gồm điểm tổng ≥ 0,80, điểm giá trị ≥ 0,75 và ít nhất một trong hai điều kiện nhãn ≥ 0,70 hoặc bbox ≥ 0,60. Nếu có ứng viên thứ hai, điểm cách biệt phải ≥ 0,10. SRL chỉ trả `PASS` khi tìm được vùng bảng.

## Kết quả hồi quy

Mỗi cấu hình khớp với lượt tham chiếu theo `chunk_id` trên **1.003 quyết định**, **1.003 bản ghi bằng chứng nguồn** và **997 bản ghi hậu kiểm Gold**. Phép đối chiếu kiểm tra toàn bộ nội dung JSON từng record, gồm reason code, kỳ cuối và dấu vết phát hành. Có **0 record thiếu, thừa hoặc thay đổi** ở cả hai cấu hình. Hash của quyết định, bằng chứng nguồn và nhật ký trang cũng trùng với lượt tham chiếu.

| Chỉ số trên adaptation/test | Pre-HSV | SG-STR |
|---|---:|---:|
| Final period-set accuracy | 716/997 (71,82%) | 716/997 (71,82%) |
| Mismatch được sửa đúng | 86 | 86 |
| False corrections | 6 | 6 |
| Quyết định phát hành sai | 35 | 26 |
| Issuance precision | 328/363 (90,36%) | 289/315 (91,75%) |
| Issuance coverage | 363/997 (36,41%) | 315/997 (31,59%) |

HSV giảm phát hành sai và giảm độ bao phủ phát hành trên tập này, với cùng final period-set accuracy. Đây là kết quả hồi quy trên tập thích nghi đã dùng trước đó.

Bộ kiểm thử benchmark đạt **110/110**. Hai lượt hồi quy bắt đầu trước khi thêm tùy chọn đường dẫn riêng cho bố cục final. Snapshot lưu mã sau bổ sung đó. Tùy chọn đường dẫn mặc định giữ cách nạp PDF và chunk cũ. Đã kiểm tra CLI của runner và evaluator sau khi thêm tùy chọn.

[Kết quả SG-STR](main/gold_evaluation_summary.json) · [Kết quả Pre-HSV](pre_hsv/gold_evaluation_summary.json) · [Kiểm tra hồi quy](verify_regression.py)

## Giao thức đánh giá độc lập

Tập final có **44 PDF**, **3.669 table-row candidate**, **3.635 Gold HUMAN_APPROVED**, **34 EXCLUDED** và **0 NEEDS_REVIEW**. Tập `chunk_id` của Gold bằng tập table-row của chunk sạch, với PDF và trang khớp từng record. Mọi record được duyệt đều có chuỗi `value_index` khớp số giá trị trong chunk. Hash PDF khớp manifest chunking và không trùng với PDF của benchmark cũ, deferred và corpus RQ1 đã kiểm tra.

- Chạy trên cùng tập table-row cho các cấu hình có inference, bằng PDF nguồn và chunk đã khóa. Trong 437 trang có table-row, 411 có một file OCR cache và 26 dùng đường đọc văn bản PDF theo runner. Chấm Gold sau khi từng lượt inference hoàn tất.
- Mọi cấu hình dùng chung mẫu số **3.635 record** khi chấm. Báo riêng **34 EXCLUDED**. `ABSTAIN` dùng kỳ ban đầu khi tính final accuracy. `Extracted` lấy chỉ số kỳ ban đầu từ cùng phép chấm.
- Báo exact match tập kỳ cấp record và exact match toàn bộ ánh xạ theo thứ tự giá trị cấp record. Báo thêm corrected mismatches, false corrections, wrong publications, issuance precision, issuance coverage và các trạng thái HSV. Mẫu số precision là số quyết định phát hành. Mẫu số coverage là số record Gold được chấm.

Lệnh cho phương pháp chính, từ thư mục gốc repo:

```powershell
$final = 'chunk/benchmark/final data'
$run = 'chunk/benchmark/evaluation/final_independent/sgstr'
python -X utf8 chunk/benchmark/scripts/sgstr_relative/run_deferred_35pdf_sgstr.py `
  --deferred-root "$final" --chunking-root "$final/gold/chunking" `
  --e2-change-level SEMANTIC_V3 --semantic-publication-gate `
  --c8-contract verified_membership --output-dir "$run"

python -X utf8 chunk/benchmark/scripts/sgstr_relative/evaluate_deferred_35pdf_sgstr.py `
  --benchmark-root "$final/gold" --independent-pdf-root "$final" --run-dir "$run"
```

Mỗi cấu hình dùng thư mục output riêng. Chọn các cờ theo bảng cấu hình đã khóa. Snapshot giữ đường dẫn repo để giải nén ở một workspace tái lập. Manifest ghi hash snapshot, phiên bản môi trường, SHA-256 các đầu vào và kết quả hồi quy.

[Manifest khóa phương pháp](freeze_manifest.json) · [Snapshot mã nguồn](sgstr_source.tar.gz)

