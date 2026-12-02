# SG-STR — So sánh phương pháp chính và ablation trên adaptation/test

## 1. Giao thức

Hai cấu hình được xác định trước khi mở Gold:

- **Phương pháp chính:** Semantic V3 với contract xác minh độc lập parent-group membership của C8.
- **Ablation:** Semantic V3 trước contract membership cuối; vẫn giữ các kiểm tra C7/C8 cũ nhưng không yêu cầu expected membership được xác minh độc lập.

Hai inference chạy trên cùng manifest, chunks, PDF và page processing. Cả hai hoàn tất với marker `INFERENCE_COMPLETE_NO_GOLD_ACCESS` trước khi evaluator mở Gold. Không sửa quy tắc sau khi xem kết quả.

Population đánh giá gồm 15 PDF, trong đó 14 PDF tạo table rows; 1.003 table rows inference, 997 Gold rows `HUMAN_APPROVED` và 6 rows bị loại theo protocol.

## 2. Kết quả chính

| Chỉ số | Ablation | Phương pháp chính | Chênh lệch chính − ablation |
|---|---:|---:|---:|
| Đúng trước SG-STR | 636/997 (63,79%) | 636/997 (63,79%) | 0 |
| Initial mismatches | 361 | 361 | 0 |
| Mismatch sửa đúng | 86/361 (23,82%) | 86/361 (23,82%) | 0 |
| False corrections | 6 | 6 | 0 |
| Đúng sau SG-STR | 716/997 (71,82%) | 716/997 (71,82%) | 0 |
| Net correct gain | +80 | +80 | 0 |
| Wrong publications | 35 | 26 | −9 |
| Correct publications | 328 | 289 | −39 |
| Issuance precision | 90,36% | 91,75% | +1,39 điểm % |
| Issuance coverage | 36,41% | 31,59% | −4,81 điểm % |
| ABSTAIN | 634 | 682 | +48 |
| Source-trace completeness | 100% (796 mappings) | 100% (630 mappings) | 0 điểm % |

## 3. Phân rã quyết định

| Quyết định | Ablation | Phương pháp chính |
|---|---:|---:|
| `KEEP_VERIFIED` | 242 | 203 |
| `RECONCILE` | 121 | 112 |
| `ABSTAIN` | 634 | 682 |

C8 cuối chuyển đúng 48 record sang `ABSTAIN`:

- 39 `KEEP_VERIFIED → ABSTAIN`;
- 9 `RECONCILE → ABSTAIN`.

Trong 48 publication bị rút lại, 39 publication đúng và 9 publication sai. Tuy nhiên, final accuracy không đổi:

- 39 `KEEP_VERIFIED` vốn giữ provenance ban đầu đúng; khi chuyển sang `ABSTAIN`, provenance đúng vẫn được bảo toàn.
- 9 `RECONCILE` phát hành sai trên provenance ban đầu vốn đã sai; khi chuyển sang `ABSTAIN`, chúng vẫn là final mismatches.

Vì vậy, C8 thay đổi **quyền phát hành và mức độ xác minh**, nhưng không thay đổi final period set của 48 record này.

## 4. Safety và selectivity

Phương pháp chính giảm wrong publications từ 35 xuống 26, tương đương giảm 9 trường hợp hoặc 25,71% so với ablation. Issuance precision tăng 1,39 điểm phần trăm.

Cái giá của thay đổi này là:

- rút lại 39 publication đúng;
- giảm issuance coverage 4,81 điểm phần trăm;
- tăng 48 `ABSTAIN`;
- không tăng final accuracy và không giảm 6 false corrections.

Toàn bộ wrong publications của cả hai cấu hình trên Gold test đều thuộc `RECONCILE`; không có `KEEP_VERIFIED` sai. Chín wrong publications được C8 rút lại không thuộc nhóm false correction theo định nghĩa hiện tại, vì provenance ban đầu của chúng cũng đã sai.

Do đó, kết quả test hỗ trợ kết luận hẹp: **C8 cuối cải thiện độ chính xác của tập quyết định được phát hành, nhưng không cải thiện độ chính xác cuối của provenance trên population này.**

## 5. Trạng thái C8 trên test

Trên toàn bộ 1.003 inference rows:

| C8 status | Records |
|---|---:|
| `C8_NOT_APPLICABLE` | 955 |
| `C8_UNVERIFIED` | 48 |
| `C8_PASSED` | 0 |
| `C8_BLOCKED` | 0 |

Tất cả 48 record khác biệt đều bị từ chối vì expected parent-group membership không thể xác minh độc lập. Test không chứa trường hợp nào mà contract mới xác minh thành công membership (`C8_PASSED=0`). Vì vậy, test này đánh giá được hành vi từ chối bảo thủ của C8, nhưng chưa cung cấp bằng chứng thực nghiệm mới cho nhánh PASS.

Các transition tập trung trong năm PDF:

| PDF | Records |
|---|---:|
| `BID_Baocaotaichinh_Q3_2026_Congtyme.pdf` | 2 |
| `VTP_Baocaotaichinh_Q1_2024_Congtyme.pdf` | 11 |
| `VTP_Baocaotaichinh_Q2_2026_Hopnhat.pdf` | 9 |
| `VTP_Baocaotaichinh_Q3_2025_Congtyme.pdf` | 7 |
| `VTP_Baocaotaichinh_Q3_2025_Hopnhat.pdf` | 19 |

## 6. So với adaptation/dev

Trên development, C8 cuối giảm final accuracy 0,78 điểm phần trăm vì rút lại 15 correction đúng ròng. Trên adaptation/test, final accuracy không đổi vì 48 transition không làm thay đổi final period sets.

Điểm nhất quán giữa hai tập là C8 giảm wrong publications nhưng cũng giảm coverage. Mức đánh đổi khác nhau theo cấu trúc bảng:

- Dev: giảm 3 wrong publications, mất 15 final correct.
- Test: giảm 9 wrong publications, không mất final correct, nhưng rút lại 39 xác minh đúng.

Điều này cho thấy C8 hoạt động như một gate kiểm chứng nguồn, không phải một bộ cải thiện temporal reconstruction.

## 7. Kết luận

Phương pháp chính và ablation có cùng final accuracy 71,82% trên adaptation/test. Contract C8 cuối không giúp sửa thêm mismatch và không khắc phục false corrections, nhưng giảm wrong publications từ 35 xuống 26 và tăng issuance precision từ 90,36% lên 91,75%. Đổi lại, issuance coverage giảm từ 36,41% xuống 31,59%.

Kết quả phù hợp với định vị SG-STR là phương pháp selective: C8 ưu tiên chỉ phát hành khi parent scope được chứng minh độc lập. Tuy nhiên, không được diễn giải C8 là cải thiện hiệu quả tổng thể. Lợi ích quan sát được nằm ở độ tin cậy của tập publication, đi kèm chi phí coverage rõ ràng.

`adaptation/test` đã được mở và đánh giá một lần; không được dùng kết quả này để sửa hoặc lựa chọn lại quy tắc. Đánh giá tổng quát hóa cuối vẫn cần tập PDF độc lập mới.

## 8. Artifacts

- Main inference/evaluation: `adaptation/test/sgstr_main_verified_c8/`
- Ablation inference/evaluation: `adaptation/test/sgstr_ablation_pre_verified_c8/`
- Machine-readable comparison: `adaptation/test/SGSTR_ADAPTATION_TEST_COMPARISON.json`
- Record-level transitions: `adaptation/test/SGSTR_ADAPTATION_TEST_TRANSITIONS.jsonl`
- Reproducible comparison script: `adaptation/compare_adaptation_test.py`

Không tạo commit trong lần chạy này.
