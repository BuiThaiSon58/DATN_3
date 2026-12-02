# Thiết kế E2 Source-Grounded Temporal Resolver

## Parent-group membership producer

E2 producer tạo membership trước khi C8 kiểm tra, nhưng không được lấy tập child đã map thành công làm expected membership.

Producer chỉ xác minh một group khi đồng thời có:

1. ít nhất hai parent headers riêng biệt;
2. chuỗi child headers lặp đầy đủ và cùng thứ tự dưới các parent groups;
3. bbox/token geometry cho phép gán mỗi child vào parent gần nhất duy nhất;
4. phân hoạch hình học trùng với cấu trúc lặp;
5. không có tie, overlap hoặc group thiếu child.

Khi đạt, producer ghi `expected_child_ordinals`, `covered_column_ordinals`, parent/child bbox, token IDs, `header_path_id`, `scope_resolution_rule` và trạng thái xác minh. Khi không đạt, hypothesis vẫn được giữ cho audit nhưng membership là `UNVERIFIED`; atomic finalization không được phát hành period phụ thuộc parent đó.

Mapping chỉ dựa trên child header trực tiếp ghi `parent_membership_required=false`; C8 xử lý là `NOT_APPLICABLE`, không giả tạo parent group để đạt kiểm tra.

## 1. Vai trò trong SG-STR

E2 chạy sau E1. E1 đã khóa dòng nguồn và vùng bảng; E2 không định vị lại bằng Gold hoặc query mà khôi phục quan hệ:

```text
value -> numeric column -> child/parent header -> temporal semantic -> canonical period
```

E2 chỉ trả `PASS` khi mọi value trong record có mapping đầy đủ, duy nhất và có thể truy vết. Một value unresolved làm toàn record `FAIL` theo atomic policy.

## 2. Pipeline thực tế

```text
E1 selected row + table region + OCR/native words
  -> value-column alignment
  -> scoped header collection
  -> scoped header composition
  -> temporal evidence index
  -> semantic resolution
  -> canonical period materialization
  -> atomic finalization
  -> C8 -> C7 -> final SG-STR decision
```

E2 không thay thế E1, C7, C8 hoặc final decision policy.

## 3. Value-column alignment

- Mỗi `value_index` phải liên kết với đúng source value và numeric column.
- Mapping dựa trên bbox, thứ tự ngang và cấu trúc dòng, không dựa trên kỳ Gold.
- Thiếu cột, nhiều phép gán ngang nhau hoặc mapping không duy nhất dẫn đến `ABSTAIN`.
- Mỗi mapping giữ `raw_value`, value bbox, `source_column_ordinal` và token/bbox trace.

## 4. Scoped Header Composition

Collector thu thập child header, composite/multiline parent, table title và page/statement cues. Sau đó nó dựng header path:

```text
Table scope -> Parent header -> Child header -> Numeric column
```

Mỗi node cần raw text, bbox/token IDs và quan hệ phạm vi. Parent chỉ được gán khi span bao phủ đúng nhóm cột. Header nhiều dòng được hợp nhất theo hình học và thứ tự đọc; không được broadcast cue sang bảng khác hoặc cột ngoài scope.

## 5. Temporal evidence hierarchy

Thứ tự ưu tiên:

1. kỳ/ngày trực tiếp trong child header;
2. composite parent header đúng column group;
3. table title hoặc as-of line cùng table scope;
4. page-level statement context đã xác minh;
5. document note có bằng chứng áp dụng cho đúng statement section;
6. rule-derived date bị ràng buộc bởi fiscal calendar và source scope.

Nguồn thấp hơn không ghi đè nguồn cao hơn. Hai ngày chỉ là conflict khi cùng semantic role và cùng scope; document reporting date không áp dụng cho bảng được ghi là `DOCUMENT_DATE_NOT_APPLICABLE_TO_TABLE`, không tự động coi là conflict.

## 6. Phân loại temporal semantics

### Absolute

Header chứa ngày, quý, năm hoặc khoảng rõ ràng. Ngày hợp lệ chưa đủ để kết luận `POINT_IN_TIME`: resolver vẫn phải tìm snapshot cue hoặc duration cue đúng scope.

### Relative snapshot

- `END_PERIOD`: số cuối kỳ;
- `BEGIN_YEAR`: số đầu năm;
- `PRIOR_YEAR_END`: số cuối năm trước;
- `BEGIN_PERIOD`: số đầu kỳ, cần phân giải subtype từ nguồn.

### Relative duration

- `CURRENT_PERIOD`: kỳ này/năm nay;
- `SAME_PERIOD_PREVIOUS_YEAR`: cùng kỳ hoặc năm trước tương ứng;
- `PREVIOUS_PERIOD`: kỳ trước khi loại quan hệ được xác minh.

Metadata `statement_type` tự động chỉ là tín hiệu hỗ trợ. Title/section được xác minh từ PDF mới là evidence nguồn; metadata sai không được tự động bác bỏ một mapping có source evidence rõ.

## 7. POINT_IN_TIME resolution

Resolver phát hành POINT khi có snapshot cue và ngày đúng scope:

- ngày trực tiếp/as-of date trong bảng;
- `Số cuối kỳ` dùng report end chỉ khi report end được chứng minh áp dụng cho bảng và không có local contradiction;
- `Số đầu năm` dùng fiscal opening date khi niên độ đã xác minh;
- `Số cuối năm trước` dùng prior fiscal-year end;
- `Số đầu kỳ` không mặc định là đầu quý. Với bảng số dư, nó có thể là comparative as-of date; nếu không xác định subtype duy nhất thì abstain.

Không đồng nhất `01/01/X` với `31/12/(X-1)` trong canonical date dù hai số dư có thể liên hệ kế toán.

## 8. RANGE resolution

Resolver phát hành RANGE khi duration cue đúng scope và xác định được start/end:

- explicit start/end trong header path;
- duration parent như “quý”, “6 tháng”, “9 tháng”, “năm tài chính” bao phủ đúng child columns;
- current range đã xác minh cộng comparative relation rõ để tạo same-period previous year;
- phép dịch theo lịch/niên độ, không trừ cứng 365 ngày.

Endpoint đơn lẻ không đủ tạo RANGE. Không suy ngày bắt đầu chỉ từ tên file hoặc query. Nếu duration rõ nhưng start chưa xác minh, trả `RANGE_START_UNVERIFIED`.

## 9. Relative Period Relationship Resolver

Quan hệ `Năm nay/Năm trước` chỉ được materialize khi table/header context xác định cùng temporal type:

- quý hiện tại -> cùng quý năm trước;
- lũy kế YTD -> lũy kế tương ứng năm trước;
- year-end snapshot -> hai thời điểm cuối năm tương ứng.

Không áp cùng một phép dịch cho mọi cặp nhãn. Fiscal calendar, parent scope và column relationship phải duy nhất.

## 10. Scope validation

Một hypothesis chỉ hợp lệ khi:

- semantic role phù hợp header path;
- cue bao phủ đúng table/column group;
- source section hoặc table-local evidence được xác minh;
- document note có scope evidence, không chỉ chứa một ngày chung;
- không có nguồn cùng hoặc cao hơn trong cùng scope bị xung đột;
- fiscal calendar cần thiết đã được xác minh.

## 11. Atomic finalization

E2 tạo hypothesis cho mọi value trước khi phát hành. Khi thành công, `column_periods`, `canonical_period_keys` và mọi `published_period` phải đầy đủ. Khi một value thất bại, E2 đặt `status=FAIL`, xóa published periods và chỉ giữ hypothesis/partial result trong `temporal_resolution_audit`.

## 12. Reason-code families

- `EVIDENCE_NOT_COLLECTED`: cue có thể tồn tại nhưng collector chưa lấy được.
- `EVIDENCE_SCOPE_NOT_VERIFIED`: đã có cue nhưng chưa chứng minh phạm vi.
- `SEMANTICS_GENUINELY_AMBIGUOUS`: nguồn không đủ phân giải duy nhất.
- `HEADER_CONTEXT_INCOMPLETE`: header path chưa hoàn chỉnh.
- `TABLE_AS_OF_DATE_MISSING` / `TABLE_AS_OF_DATE_CONFLICT`.
- `COMPARATIVE_AS_OF_DATE_MISSING` / `COMPARATIVE_AS_OF_DATE_CONFLICT`.
- `SNAPSHOT_DATE_SCOPE_AMBIGUOUS` / `SNAPSHOT_SEMANTIC_UNRESOLVED`.
- `RANGE_START_UNVERIFIED` / `RANGE_END_UNVERIFIED` / `RANGE_DATE_CONFLICT`.
- `PREVIOUS_PERIOD_RELATION_UNDEFINED`.
- `POINT_RANGE_SEMANTICS_CONFLICT`.
- `DURATION_CUE_SCOPE_UNVERIFIED`.

Reason code phải mô tả bước thất bại thực tế, không dùng taxonomy mới để che khuất nguyên nhân collection, scope hay semantic.

## 13. Evidence trace contract

Mỗi mapping được phát hành phải chứa value index/raw value/bbox, column ordinal, child/parent raw text và bbox/token IDs, canonical period, semantic family, resolution rule, source page, evidence level, scope status và conflicts đã phân giải. Trace không chứa Gold, query period hay output phương pháp khác.

## 14. Quan hệ với C7/C8

E2 xác minh semantic và xây mapping đầy đủ. C8 tiếp tục kiểm tra parent coverage; C7 tiếp tục kiểm tra child-parent conflict:

```text
E2 complete -> C8 -> C7 -> compare extracted provenance
```

E2 không được nới C7/C8 để tăng coverage.

## 15. Kiểm thử bắt buộc

- absolute date + snapshot cue -> POINT;
- absolute endpoint + duration cue -> RANGE, không phải POINT;
- date đúng nhưng scope sai -> ABSTAIN;
- multiline parent đúng scope -> composition thành công;
- hai bảng trên cùng trang không dùng chéo cue;
- start/end không ghép chéo cột;
- `Số đầu kỳ` trong Q2 không tự động thành 01/04;
- `Năm nay/Năm trước` cần current-period type và comparative relation đã xác minh;
- một value unresolved -> toàn record FAIL;
- mọi published mapping có source trace;
- inference không đọc Gold/query/prediction files.
