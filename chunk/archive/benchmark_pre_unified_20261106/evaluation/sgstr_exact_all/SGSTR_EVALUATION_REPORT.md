# SG-STR — đánh giá trên benchmark mới

## Phạm vi

- Inference hoàn tất trước khi mở Gold: **có**.
- Population inference: **479 records**; đánh giá chính trên **468 HUMAN_APPROVED records / 1000 value mappings**.
- **11 EXCLUDED records** không đi vào mẫu số accuracy.
- Implementation: gọi trực tiếp E1, E2, C7/C8 và decision policy RQ1c gốc.

## Kết quả chính

| Chỉ số | Trước SG-STR | Sau SG-STR |
|---|---:|---:|
| Chunk period-set accuracy | 0.8205 (384/468) | 0.8248 (386/468) |
| Value-period mapping accuracy | 0.7770 (777/1000) | 0.7810 (781/1000) |
| Row mapping accuracy | 0.8205 | 0.8248 |

- Decision: `{"KEEP_VERIFIED": 266, "RECONCILE": 2, "ABSTAIN": 200}`.
- Chunk period-set mismatches ban đầu: **84**.
- Mismatch được sửa đúng theo period set: **2**.
- Mismatch còn lại do ABSTAIN: **82**; KEEP sai chưa giải quyết: **0**.
- False corrections trên chunk có period set vốn đúng: **0**.
- Value mappings sửa đúng: **4**; value mappings bị làm sai: **0**.
- Source mappings đã phát hành trong E2: **602**, đúng Gold **570**, precision **0.946844**.

## Trạng thái E1/E2 và abstention

- E1: `{"PASS": 348, "FAIL": 120}`.
- E2: `{"FAIL": 200, "PASS": 268}`.
- C7: `{"NOT_APPLICABLE": 200, "NO_UNSUPPORTED_EXPLICIT_CHILD_RANGE_OVERRIDE": 268}`; failures **0**.
- C8: `{"NOT_APPLICABLE": 200, "NO_PARENT_USED": 266, "ALL_ASSIGNED_PARENT_GROUPS_ARE_CONTIGUOUS_AND_COMPLETE": 2}`; failures **0**.
- Lý do ABSTAIN: `{"TABLE_REGION_NOT_LOCALIZED": 88, "TEMPORAL_HYPOTHESIS_INCOMPLETE": 64, "NO_UNIQUE_ROW_MATCH": 32, "PARENT_ASSIGNMENT_AMBIGUOUS": 16}`.
- Lý do ABSTAIN riêng trên các mismatch ban đầu: `{"TEMPORAL_HYPOTHESIS_INCOMPLETE": 29, "TABLE_REGION_NOT_LOCALIZED": 24, "PARENT_ASSIGNMENT_AMBIGUOUS": 16, "NO_UNIQUE_ROW_MATCH": 13}`.

## Cách diễn giải

`Chunk period-set accuracy` tương ứng gần nhất với phép đánh giá RQ1c cũ nhưng không phát hiện hoán đổi kỳ giữa các cột. `Value-period mapping accuracy` là phép kiểm tra mạnh hơn nhờ Gold mới có nhãn cho từng `value_index`. Các kết quả dev và held-out test được lưu riêng trong JSON; không dùng kết quả test để sửa phương pháp.
