# SG-STR — Báo cáo Giai đoạn A: Applicability Gate và Atomic Publication

## 1. Phạm vi

Giai đoạn A bổ sung một lớp kiểm tra dùng chung cho mọi kết quả E2 `PASS`, bao gồm cả kết quả Semantic V2 được V3 giữ nguyên và kết quả do V3 phục hồi. Không chạy adaptation/test và không đọc Gold trong inference.

Các thay đổi đã triển khai:

- Tách `proposed_period` khỏi `published_period`.
- Kiểm tra cấu trúc canonical `POINT_IN_TIME`/`RANGE` trước khi phát hành.
- Kiểm tra sự tương thích giữa temporal type và semantic hypothesis nguồn (`AS_OF`/`DURATION` hoặc quan hệ relative đã xác minh).
- Yêu cầu evidence trace đối với hypothesis `AS_OF`/`DURATION`.
- Chỉ commit `published_period` sau khi quyết định cuối vượt qua E2, C8 và C7.
- Khi bất kỳ value nào không đạt, toàn record không được phát hành theo atomic policy.

## 2. Kiểm thử

- Unit tests: **41/41 PASS**.
- Bổ sung negative test: endpoint thuộc duration không được phát hành thành `POINT_IN_TIME`.
- Bổ sung lifecycle test: period chỉ được publish sau quyết định `KEEP_VERIFIED` hoặc `RECONCILE`.

## 3. Kết quả adaptation-dev

Population đánh giá: 1.926 Gold records đã phê duyệt thuộc 20 PDF adaptation-dev.

| Metric | Semantic V3 trước A | Sau Giai đoạn A |
|---|---:|---:|
| Original correct | 1.120 | 1.120 |
| Initial mismatches | 806 | 806 |
| Corrected mismatches | 193 | 193 |
| Final correct | 1.313 | 1.313 |
| Final accuracy | 68,17% | 68,17% |
| Final mismatches | 613 | 613 |
| False corrections | 0 | 0 |
| ABSTAIN | 1.004 | 1.004 |
| KEEP_VERIFIED | 698 | 698 |
| RECONCILE | 224 | 224 |

Inference output giữ nguyên decisions SHA-256 `d7e67d1947a37f8695b9e148e17d48347bd1414212ccbd927fe45de048479b56`, nhưng source evidence thay đổi do có lifecycle/proof trace mới.

Lifecycle audit trên toàn bộ 1.936 inference records ghi nhận 923 records được commit `PUBLISHED` và 1.013 records `NOT_PUBLISHED`. Có 1.912 value proofs đạt contract tối thiểu; các proof bị từ chối còn lại nằm trong các record vốn đã E2 FAIL và không được phát hành. Không có E2 PASS nào bị gate A mới chuyển thành FAIL.

## 4. Kết luận đã xác minh

Giai đoạn A đã sửa được lỗi kiến trúc “phát hành sớm”: dữ liệu đề xuất và dữ liệu được phép phát hành hiện được tách riêng, và C7/C8 nằm trước atomic commit.

Tuy nhiên, A **không làm thay đổi accuracy hoặc decision distribution**. Điều này cho thấy 34 wrong publications đã nêu trong audit không vi phạm contract tối thiểu hiện tại: chúng vẫn có typed period hợp lệ và hypothesis hiện hành tự nhận là có bằng chứng. Do đó, chỉ thêm lifecycle gate không đủ phát hiện cue đúng định dạng nhưng sai table/header scope.

Kết quả này xác nhận nhu cầu của Giai đoạn B và C:

- B phải tạo header path theo cột từ token/bbox, thay vì tin line-level cue.
- C phải kiểm tra membership và độ đầy đủ của parent group trước khi semantic period được xem là source-grounded.
- Applicability gate ở A sẽ được giữ làm điểm phát hành chung cho các proof mạnh hơn từ B/C.

## 5. Artifacts

- Code: `chunk/benchmark/scripts/sgstr_relative/run_relative_sgstr.py`
- Deferred runner: `chunk/benchmark/scripts/sgstr_relative/run_deferred_35pdf_sgstr.py`
- Tests: `chunk/benchmark/tests/test_e2_scoped_temporal_resolver.py`
- Inference/evaluation: `adaptation/dev/sgstr_stage_a/`

Không commit và không chạy adaptation/test.
