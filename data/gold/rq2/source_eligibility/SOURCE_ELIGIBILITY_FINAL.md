# RQ2 source eligibility và recovery — báo cáo tổng hợp cuối

**Phiên bản protocol:** `RQ2_RECOVERY_ELIGIBILITY_METHOD_NEUTRAL_V2.1`  
**Phạm vi:** tổng hợp toàn bộ các giai đoạn xây dựng source eligibility và recovery eligibility.  
**Trạng thái:** 146/146 pair `PARTIAL` đã có biểu diễn có cấu trúc; realized temporal evaluation đã sẵn sàng cho các ca được duyệt; oracle đa cơ chế chưa được mở cho các ca chưa đánh giá.

## 1. Vai trò trong RQ2

- Raw Representation/Unit/Query Sufficiency và First Sufficient Rank sử dụng Gold support ở trạng thái raw, không dùng source eligibility.
- Source eligibility ghi nhận liệu bằng chứng nguồn có cho phép một thao tác khôi phục cụ thể hay không; nó không phải kết quả recovery thực tế của phương pháp.
- Realized Temporal Recovery chỉ ghi công khi temporal hypothesis đã xác nhận, temporal-only assessment cho phép, và output thực tế khôi phục đúng mapping nguồn.
- Oracle đa cơ chế chỉ được tính cho recovery plan đã xác nhận đầy đủ. Record chưa đánh giá luôn fail closed.

Protocol có hiệu lực duy nhất là `RECOVERY_ELIGIBILITY_PROTOCOL.md`. Báo cáo này thay thế các báo cáo và hướng dẫn theo từng giai đoạn trước đây.

## 2. Giai đoạn 1 — worklist độc lập với phương pháp

Worklist được dựng từ toàn bộ 146 pair `PARTIAL`, không chọn theo prediction hoặc thành công của SG-STR/B1/B2. Quy trình chỉ dùng frozen candidate, pair/unit support annotation, PDF và quyết định người chú giải. Gold không được suy ra từ output phương pháp.

| Hạng mục | Số lượng |
|---|---:|
| Pair labels toàn bộ | 4.650 |
| Pair `PARTIAL` đưa vào worklist | 146 |
| Query–unit | 86 |
| Unique candidate chunks | 85 |
| `table_row` | 67 |
| `text` | 79 |

Audit temporal ban đầu áp dụng tiêu chí nghiêm ngặt: candidate phải có đúng target/value và các thành phần phi thời gian bắt buộc; PDF chỉ xác minh ánh xạ value–column–period, không bổ sung claim còn thiếu. Kết quả có 13 temporal-positive và 133 temporal-negative. Sáu pair `text` từng được xem xét không đạt temporal-only vì thiếu điều kiện phi thời gian như đơn vị/hệ số trong candidate.

## 3. Giai đoạn 2 — temporal source adjudication

Mười ba ánh xạ temporal được xác minh từ nguồn, không suy ngược từ query:

| Pair | Ánh xạ nguồn đã duyệt |
|---|---|
| Q002/U1/C28 | value_index 0: `4.244.889.890.688` → `2026-Q1` |
| Q005/U1/C08 | value_index 0: `2.740.242.077.853` → `2025-Q2` |
| Q009/U1/C13 | value_index 0: `1.271.162.013.695` → `2026-Q2` |
| Q010/U1/C03 | value_index 2: `3.109.250.748.016` → `2026-H1` |
| Q011/U1/C19 | value_index 0: `1.439.890.214.730` → `2026-Q2` |
| Q012/U1/C30 | value_index 2: `354.560.521.384` → `2026-H1` |
| Q027/U1/C17 | value_index 0: `1.002.337.155.317` → `2026-Q1` |
| Q029/U1/C09 | value_index 0: `2.476.789.833.481` → `2026-Q1` |
| Q036/U1/C06 | value_index 0: `1.790.295.896.888` → `2025-Q2` |
| Q037/U1/C19 | value_index 1: `9.593.869.093.122` → `2024-Q2` |
| Q037/U2/C19 | value_index 0: `10.603.672.997.092` → `2025-Q2` |
| Q045/U1/C09 | value_index 0: `1.271.162.013.695` → `2026-Q2` |
| Q077/U1/C23 | value_index 0: `3.711347500232` → `2025-Q2` |

Các quyết định này chỉ xác nhận khả năng khôi phục temporal mapping. Chúng không tự động biến candidate thành sufficient và không thay thế output recovery thực tế.

## 4. Giai đoạn 3 — tái phân loại recovery V2.1

| Hạng mục | Số lượng |
|---|---:|
| Pair PARTIAL | 146 |
| Pair đủ 8 observation có cấu trúc | 146 |
| Observation `NOT_APPLICABLE` | 86 |
| Record `HUMAN_ADJUDICATED` | 16 |
| Record `MIGRATED_UNREVIEWED` | 130 |
| Temporal-only `NOT_ASSESSED` | 0 |
| Recovery hypotheses | 30 |
| Hypotheses CONFIRMED | 17 |
| Confirmed recovery plans | 16 |
| NOT_RECOVERABLE theo operation đã đăng ký | 29 |
| NOT_ASSESSED/NOT_YET_CONFIRMED | 101 |

Có 30 recovery hypotheses: 13 temporal mappings, ba rule-based derivations, một numeric normalization và 13 hypotheses chưa đánh giá của sáu record nhiều thiếu sót. Có 17 hypotheses `CONFIRMED` nhưng chỉ 16 confirmed plans vì Q026/U2/C27 cần đồng thời rule mã 440→280 và chuẩn hóa dấu phân nhóm.

| Pair | Operation | Dimension | Trạng thái |
|---|---|---|---|
| Q039/U1/C14 | `SOURCE_ATTRIBUTE_RECOVERY` | TEMPORAL_ALIGNMENT | `NOT_ASSESSED` |
| Q039/U1/C14 | `SOURCE_ATTRIBUTE_RECOVERY` | UNIT_SCALE | `NOT_ASSESSED` |
| Q080/U2/C28 | `SOURCE_ATTRIBUTE_RECOVERY` | TEMPORAL_ALIGNMENT | `NOT_ASSESSED` |
| Q080/U2/C28 | `SOURCE_ATTRIBUTE_RECOVERY` | UNIT_SCALE | `NOT_ASSESSED` |
| Q069/U1/C17 | `SOURCE_ATTRIBUTE_RECOVERY` | TEMPORAL_ALIGNMENT | `NOT_ASSESSED` |
| Q069/U1/C17 | `SOURCE_ATTRIBUTE_RECOVERY` | UNIT_SCALE | `NOT_ASSESSED` |
| Q045/U1/C09 | `SOURCE_ATTRIBUTE_RECOVERY` | TEMPORAL_ALIGNMENT | `CONFIRMED` |
| Q009/U1/C13 | `SOURCE_ATTRIBUTE_RECOVERY` | TEMPORAL_ALIGNMENT | `CONFIRMED` |
| Q017/U1/C21 | `RULE_BASED_DERIVATION` | NUMERIC_VALUE | `CONFIRMED` |
| Q002/U1/C28 | `SOURCE_ATTRIBUTE_RECOVERY` | TEMPORAL_ALIGNMENT | `CONFIRMED` |
| Q012/U1/C30 | `SOURCE_ATTRIBUTE_RECOVERY` | TEMPORAL_ALIGNMENT | `CONFIRMED` |
| Q005/U1/C08 | `SOURCE_ATTRIBUTE_RECOVERY` | TEMPORAL_ALIGNMENT | `CONFIRMED` |
| Q027/U1/C17 | `SOURCE_ATTRIBUTE_RECOVERY` | TEMPORAL_ALIGNMENT | `CONFIRMED` |
| Q080/U1/C28 | `SOURCE_ATTRIBUTE_RECOVERY` | TEMPORAL_ALIGNMENT | `NOT_ASSESSED` |
| Q080/U1/C28 | `SOURCE_ATTRIBUTE_RECOVERY` | UNIT_SCALE | `NOT_ASSESSED` |
| Q036/U1/C06 | `SOURCE_ATTRIBUTE_RECOVERY` | TEMPORAL_ALIGNMENT | `CONFIRMED` |
| Q026/U1/C27 | `RULE_BASED_DERIVATION` | CLAIM_IDENTITY | `CONFIRMED` |
| Q029/U1/C09 | `SOURCE_ATTRIBUTE_RECOVERY` | TEMPORAL_ALIGNMENT | `CONFIRMED` |
| Q069/U2/C17 | `SOURCE_ATTRIBUTE_RECOVERY` | TEMPORAL_ALIGNMENT | `NOT_ASSESSED` |
| Q069/U2/C17 | `SOURCE_ATTRIBUTE_RECOVERY` | UNIT_SCALE | `NOT_ASSESSED` |
| Q037/U2/C19 | `SOURCE_ATTRIBUTE_RECOVERY` | TEMPORAL_ALIGNMENT | `CONFIRMED` |
| Q079/U1/C04 | `SOURCE_ATTRIBUTE_RECOVERY` | TEMPORAL_ALIGNMENT | `NOT_ASSESSED` |
| Q079/U1/C04 | `SOURCE_ATTRIBUTE_RECOVERY` | UNIT_SCALE | `NOT_ASSESSED` |
| Q079/U1/C04 | `REPRESENTATION_NORMALIZATION` | CLAIM_IDENTITY | `NOT_ASSESSED` |
| Q010/U1/C03 | `SOURCE_ATTRIBUTE_RECOVERY` | TEMPORAL_ALIGNMENT | `CONFIRMED` |
| Q011/U1/C19 | `SOURCE_ATTRIBUTE_RECOVERY` | TEMPORAL_ALIGNMENT | `CONFIRMED` |
| Q026/U2/C27 | `RULE_BASED_DERIVATION` | CLAIM_IDENTITY | `CONFIRMED` |
| Q026/U2/C27 | `REPRESENTATION_NORMALIZATION` | NUMERIC_VALUE | `CONFIRMED` |
| Q037/U1/C19 | `SOURCE_ATTRIBUTE_RECOVERY` | TEMPORAL_ALIGNMENT | `CONFIRMED` |
| Q077/U1/C23 | `SOURCE_ATTRIBUTE_RECOVERY` | TEMPORAL_ALIGNMENT | `CONFIRMED` |

Q017/U1/C21 được xác nhận bằng rule registry, application `Q017_U1_APPLICATION_01`, pair review, human support và audit ba toán hạng. Trạng thái lịch sử `included_in_draft_support_sets=false` vẫn được giữ; singleton chỉ được chấp nhận qua application đã duyệt, không phải tự động vì xuất hiện trong `human_support_sets`.

Sáu structured-deficits records tách riêng temporal, unit/scale và identifier normalization. Membership trong nhóm nhiều chunk chỉ được ghi ở `representation_support_context`, không biến singleton thành recoverable. Trong 124 legacy records, chỉ ca thiếu target/value hoặc sai claim rõ ràng trong phạm vi operation đã đăng ký mới được chốt `NOT_RECOVERABLE_UNDER_REGISTERED_OPERATIONS`; ca chưa có operation kiểm tra được vẫn `NOT_ASSESSED`.

## 5. Giai đoạn 4 — temporal-only assessment

Trong 13 temporal hypotheses đã xác nhận:

| Trạng thái | Số lượng |
|---|---:|
| `SUFFICIENT_IF_TEMPORAL_CORRECT` | 12 |
| `INSUFFICIENT_AFTER_TEMPORAL` | 1 |
| `NOT_ASSESSED` | 0 |

Q077/U1/C23 là ca `INSUFFICIENT_AFTER_TEMPORAL`: dù mapping kỳ có thể khôi phục, raw numeric representation `3.711347500232` vẫn cần numeric normalization ngoài temporal recovery. Q027/U1/C17 được sửa observation migration thành `NUMERIC_VALUE=PRESENT` vì PDF và candidate đã chứa đúng giá trị; blocker thực sự là temporal/header context.

Builder nối adjudication bằng `blind_id`, kiểm tra identity fields và fail closed khi thiếu, trùng hoặc dùng trạng thái không hợp lệ. `recovery_eligibility_annotation.jsonl` là artifact chuẩn được sinh lại từ builder, không phải file annotation thủ công.

## 6. Schema, evaluator và nguyên tắc chấm

- `NOT_APPLICABLE` được dùng cho `NUMERIC_VALUE` và `UNIT_SCALE` của 43 unit `NARRATIVE_ASSERTION`; đây là chiều ngoài evidence contract, không phải chiều chưa đánh giá.
- `provenance.adjudication_review_status` phân biệt 16 record đã có adjudication người dùng/nguồn với 130 record chỉ được migration. Negative do migration không được trình bày như negative đã self-review.
- FULL và multi-chunk support tiếp tục được xác định ở cấp unit, không nhân đôi thành pair recovery.
- Confirmed recovery chỉ được credit khi method output thỏa mọi condition. Temporal plan còn yêu cầu `temporal_only_assessment.status=SUFFICIENT_IF_TEMPORAL_CORRECT`.
- `NOT_RECOVERABLE`, `NOT_ASSESSED`, `NOT_YET_CONFIRMED` và `INSUFFICIENT_AFTER_TEMPORAL` không tạo realized recovery; `NOT_ASSESSED` không phải nhãn âm.

Observation states:
```json
{
  "PRESENT": 427,
  "MISSING": 176,
  "NOT_ASSESSED": 456,
  "INCORRECT": 23,
  "NOT_APPLICABLE": 86
}
```

Adjudication review status:
```json
{
  "MIGRATED_UNREVIEWED": 130,
  "HUMAN_ADJUDICATED": 16
}
```

Review priority:
```json
{
  "LOW_REGISTERED_OPERATION_FIT": 34,
  "HIGH_SOURCE_ATTRIBUTE_REVIEW": 33,
  "HIGH_MULTI_DIMENSION_REVIEW": 6,
  "STANDARD_OPERATION_REVIEW": 57,
  "CONFIRMED_PLAN": 16
}
```

Potential sufficiency:
```json
{
  "NOT_RECOVERABLE_UNDER_REGISTERED_OPERATIONS": 29,
  "RECOVERY_PATH_NOT_ASSESSED": 95,
  "RECOVERY_PATH_NOT_YET_CONFIRMED": 6,
  "RECOVERABLE_IF_ALL_CONDITIONS_MET": 16
}
```

## 7. Artifact còn giữ và chức năng

- `RECOVERY_ELIGIBILITY_PROTOCOL.md`: protocol cuối cùng và duy nhất.
- `blind_source_worklist.jsonl`: worklist 146 pair độc lập với phương pháp.
- `temporal_source_adjudication.jsonl`: quyết định temporal source ở giai đoạn audit.
- `temporal_only_assessment_worklist.jsonl` và `temporal_only_adjudication.jsonl`: dữ liệu đầu vào và quyết định temporal-only.
- `recovery_eligibility_annotation.jsonl`: artifact canonical hợp nhất.
- `recovery_eligibility_manifest.json`: counts, hashes và readiness flags.
- Các script/test còn lại tái lập worklist, merge annotation và kiểm tra evaluator.

## 8. Integrity, giới hạn và việc còn lại

1. Frozen pool/lock không đổi trước–sau build; method outputs không được dùng để sinh Gold.
2. Annotation do một annotator thực hiện và có prior method exposure; chưa có independent second review. Đây là giới hạn cần công bố, không phải blocker nếu nghiên cứu chỉ yêu cầu single-annotator protocol.
3. Còn 95 record observation-only và sáu record với 13 hypotheses chưa đánh giá. Chúng không được dùng cho oracle đa cơ chế hoặc realized recovery.
4. 29 record âm chỉ âm trong phạm vi operation đã đăng ký. Operation mới cần version annotation mới, không sửa ngầm V2.1.
5. `data/gold/rq2/manifest.json` vẫn giữ `support_mapping_final=false` và `evaluation_ready=false`; source eligibility readiness không tự khóa toàn bộ Gold RQ2.
6. Realized temporal evaluation có thể chạy cho 13 ca đã duyệt theo nguyên tắc fail closed; official multi-mechanism evaluation chưa sẵn sàng vì còn 101 record chưa có operation-specific adjudication.

## 9. Phạm vi kết quả chính và phần mở rộng

Kết quả chính của RQ2 gồm raw Evidence Unit Coverage@k, Unit/Query Sufficiency@k, First Sufficient Rank và so sánh các ranking BM25, Hard/Soft Extracted, Hard/Soft SG-STR. Nhánh realized temporal chỉ ghi nhận output SG-STR thực tế trên các plan temporal đã duyệt. Hai nhóm kết quả này không yêu cầu hoàn tất 95 record chưa có recovery path cụ thể.

Oracle Recoverability đa cơ chế và realized recovery toàn diện được để thành phần mở rộng. Chúng chỉ được mở khi 95 `RECOVERY_PATH_NOT_ASSESSED` và sáu `RECOVERY_PATH_NOT_YET_CONFIRMED` đã được adjudicate theo operation cụ thể. Các record này không được xem là negative và không được nhận recovery credit trong kết quả chính hiện tại.
