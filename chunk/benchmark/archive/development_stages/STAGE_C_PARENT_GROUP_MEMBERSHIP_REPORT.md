# Giai đoạn C — Xác minh đầy đủ thành viên của nhóm parent header

## 1. Phạm vi và mục tiêu

Giai đoạn C bổ sung kiểm tra membership cho C8 nhưng không thay đổi E1, semantic resolver của E2, C7, tập candidate, Gold hoặc dữ liệu PDF. Thực nghiệm chỉ chạy trên `adaptation/dev`; `adaptation/test` chưa được mở trong vòng phát triển A/B/C.

Mục tiêu của C8 mới là không chỉ kiểm tra các cột được gán cùng parent có liên tiếp hay không, mà còn đối chiếu ba tập:

- `expected_child_ordinals`: các cột mà parent được xác minh là phải chi phối;
- `covered_column_ordinals`: các cột thực sự nằm trong vùng hình học đã xác minh của parent;
- `assigned_child_ordinals`: các cột mà E2 thực tế gán parent đó.

Chỉ khi ba tập bằng nhau, nhóm parent mới đủ điều kiện đi tiếp. Logic được triển khai tại [run_rq1c.py](../../../../../data/gold/rq1/rq1c_audit/experiment/run_rq1c.py#L789). Metadata hình học được tạo trong quá trình composition tại [run_relative_sgstr.py](../../../../scripts/sgstr_relative/run_relative_sgstr.py#L192) và được đưa vào header path tại [run_relative_sgstr.py](../../../../scripts/sgstr_relative/run_relative_sgstr.py#L295).

## 2. Quy tắc đã triển khai

1. Nếu parent có membership metadata, C8 yêu cầu:

   `expected_child_ordinals == covered_column_ordinals == assigned_child_ordinals`.

2. Nếu không bằng nhau, C8 trả:

   `ABSTAIN(INCOMPLETE_PARENT_GROUP_COVERAGE)` với chi tiết `PARENT_EXPECTED_COVERED_ASSIGNED_MEMBERSHIP_MISMATCH`.

3. Một cột không có parent chỉ được xem là độc lập hợp lệ khi chính child header có đủ period, bbox và temporal semantics trực tiếp. Nếu không, C8 trả chi tiết `UNPARENTED_COLUMN_HAS_NO_COMPLETE_DIRECT_CHILD_HEADER`.

4. Kiểm tra contiguity cũ và kiểm tra parent ghi đè không đồng nhất giữa các child groups vẫn được giữ nguyên.

5. Với dữ liệu legacy chưa có membership metadata, C8 tiếp tục dùng hành vi cũ để tránh thay đổi ngoài phạm vi giai đoạn C.

## 3. Kiểm thử

Lệnh kiểm thử:

```text
python -m pytest chunk/benchmark/tests/test_e2_scoped_temporal_resolver.py -q
```

Kết quả: **44/44 tests đạt**.

Hai negative/positive tests mới xác minh rằng:

- parent dự kiến phủ hai cột nhưng chỉ được gán một cột phải bị từ chối;
- một cột không dùng parent vẫn có thể đi tiếp nếu child header trực tiếp của nó đầy đủ và duy nhất.

Các test nằm tại [test_e2_scoped_temporal_resolver.py](../../../../tests/test_e2_scoped_temporal_resolver.py#L421).

## 4. Kết quả adaptation/dev

Population Gold approved gồm 1.926 table rows từ 19 PDF có structured rows.

| Metric | Giai đoạn B | Giai đoạn C | Thay đổi |
|---|---:|---:|---:|
| Original correct | 1.120 | 1.120 | 0 |
| Correct final period sets | 1.313 | 1.313 | 0 |
| Final accuracy | 68,1724% | 68,1724% | 0 điểm % |
| Corrected initial mismatches | 193/806 | 193/806 | 0 |
| Mismatch recovery rate | 23,9454% | 23,9454% | 0 điểm % |
| False corrections | 0 | 0 | 0 |
| Final mismatches | 613 | 613 | 0 |

Phân bố quyết định trên Gold approved:

| Decision | B | C |
|---|---:|---:|
| ABSTAIN | 1.004 | 1.004 |
| KEEP_VERIFIED | 698 | 698 |
| RECONCILE | 224 | 224 |

## 5. Record-level transition B → C

Trên toàn bộ 1.936 inference records:

| Transition | Records |
|---|---:|
| ABSTAIN → ABSTAIN | 1.013 |
| KEEP_VERIFIED → KEEP_VERIFIED | 698 |
| RECONCILE → RECONCILE | 225 |
| Decision thay đổi | 0 |
| Reason code thay đổi | 0 |

Có 55 records thay đổi payload constraint vì C8 bổ sung trường `membership_checks`; không record nào đổi decision, reason hoặc final periods.

## 6. Audit khả năng áp dụng của membership check

Kết quả cần diễn giải thận trọng:

- Không parent path nào trong các E2 outputs đã được phát hành trên adaptation/dev chứa `expected_child_ordinals`/`covered_column_ordinals`.
- Vì vậy, không có membership check thực tế nào được kích hoạt trên một quyết định KEEP_VERIFIED hoặc RECONCILE.
- Các scoped header paths có token/span metadata được tạo ở giai đoạn B chủ yếu nằm trong audit trace của những record chưa hoàn tất semantic resolution; chúng không được atomic finalization phát hành thành parent assignment.
- Do đó, việc metric không đổi không chứng minh C8 mới tốt hơn hay không cần thiết. Nó chỉ chứng minh thay đổi không gây regression trên population này.

Nói cách khác, giai đoạn C đã hoàn thành **implementation và regression safety**, nhưng chưa có đủ ca phát hành thực tế để đo **empirical effectiveness** của membership equality rule.

## 7. Artifacts

- Inference: `adaptation/dev/sgstr_stage_c/decisions.jsonl`
- Source evidence: `adaptation/dev/sgstr_stage_c/source_evidence.jsonl`
- Manifest: `adaptation/dev/sgstr_stage_c/manifest.json`
- Gold evaluation: `adaptation/dev/sgstr_stage_c/gold_evaluation_summary.json`
- Record-level evaluation: `adaptation/dev/sgstr_stage_c/gold_evaluation_records.jsonl`

Integrity của inference ghi nhận `gold_accessed=false`, `query_accessed=false`; Gold chỉ được mở ở bước evaluation sau inference.

## 8. Kết luận giai đoạn C

Giai đoạn C đã bổ sung được ràng buộc membership chính xác hơn cho C8, giữ nguyên atomic publication và không tạo false correction hoặc regression trên adaptation/dev. Tuy nhiên, adaptation/dev chưa có parent assignment được phát hành mang đầy đủ membership metadata, nên chưa thể khẳng định quy tắc mới cải thiện recovery hoặc ngăn thêm false publication trong dữ liệu thực tế.

Không chạy `adaptation/test`, không thay đổi Gold và không tạo commit.
