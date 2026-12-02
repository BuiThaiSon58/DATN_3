# SG-STR — đánh giá trên benchmark mới

## Phạm vi

- Inference hoàn tất trước khi mở Gold: **có**.
- Population inference: **479 records**; đánh giá chính trên **468 HUMAN_APPROVED records / 1000 value mappings**.
- **11 EXCLUDED records** không đi vào mẫu số accuracy.
- Implementation: gọi trực tiếp E1, E2, C7/C8 và decision policy RQ1c gốc.

## Kết quả chính

| Chỉ số | Trước SG-STR | Sau SG-STR |
|---|---:|---:|
| Chunk period-set accuracy | 0.8205 (384/468) | 0.8162 (382/468) |
| Value-period mapping accuracy | 0.7770 (777/1000) | 0.7750 (775/1000) |
| Row mapping accuracy | 0.8205 | 0.8162 |

- Decision: `{"KEEP_VERIFIED": 285, "RECONCILE": 4, "ABSTAIN": 179}`.
- Chunk period-set mismatches ban đầu: **84**.
- Mismatch được sửa đúng theo period set: **0**.
- Mismatch còn lại do ABSTAIN: **74**; KEEP sai chưa giải quyết: **8**.
- False corrections trên chunk có period set vốn đúng: **2**.
- Value mappings sửa đúng: **2**; value mappings bị làm sai: **4**.
- Source mappings đã phát hành trong E2: **642**, đúng Gold **590**, precision **0.919003**.

## Trạng thái E1/E2 và abstention

- E1: `{"PASS": 462, "FAIL": 6}`.
- E2: `{"PASS": 289, "FAIL": 179}`.
- C7: `{"NO_UNSUPPORTED_EXPLICIT_CHILD_RANGE_OVERRIDE": 289, "NOT_APPLICABLE": 179}`; failures **0**.
- C8: `{"NO_PARENT_USED": 283, "NOT_APPLICABLE": 179, "ALL_ASSIGNED_PARENT_GROUPS_ARE_CONTIGUOUS_AND_COMPLETE": 6}`; failures **0**.
- Lý do ABSTAIN: `{"TEMPORAL_HYPOTHESIS_INCOMPLETE": 154, "PARENT_ASSIGNMENT_AMBIGUOUS": 16, "NO_UNIQUE_ROW_MATCH": 6, "CHILD_HEADERS_NOT_ALIGNED": 3}`.
- Lý do ABSTAIN riêng trên các mismatch ban đầu: `{"TEMPORAL_HYPOTHESIS_INCOMPLETE": 58, "PARENT_ASSIGNMENT_AMBIGUOUS": 16}`.

## Cách diễn giải

`Chunk period-set accuracy` tương ứng gần nhất với phép đánh giá RQ1c cũ nhưng không phát hiện hoán đổi kỳ giữa các cột. `Value-period mapping accuracy` là phép kiểm tra mạnh hơn nhờ Gold mới có nhãn cho từng `value_index`. Các kết quả dev và held-out test được lưu riêng trong JSON; không dùng kết quả test để sửa phương pháp.
