# C2–SG-STR shared input/output design on the independent benchmark

## 1. Kết luận

C2 và SG-STR hiện có thể được đối chiếu trên cùng population gồm 435 `table_row` chunks và 901 giá trị. Thiết kế là **conditional on shared source localization and document reporting context**: hai phương pháp nhận cùng row/value geometry, toàn bộ raw page geometry và reporting context cấp tài liệu; khác biệt được đo tại bước khôi phục temporal mapping.

Không có Gold, query, extracted value period, normalized column header, E2 prediction hoặc output của phương pháp còn lại trong model input. C2 chưa được chạy inference thật trên population này; mới hoàn thành full dry-run không gọi Ollama.

## 2. Bất cân bằng được phát hiện trong thiết kế cũ

1. SG-STR relative-header resolver nhận `reporting_period_detail`, trong khi C2 cũ không nhận tín hiệu này. Điều đó làm C2 không thể giải nghĩa công bằng `Số cuối kỳ`, `Số đầu năm` và các header tương đối.
2. C2 input cũ gồm 479 records/1.022 values từ registry trước, không phải đúng 435 rows/901 values vừa chạy SG-STR.
3. C2 output dùng `record_id + value_index`, còn SG-STR dùng `chunk_id` và E2 alignment. Không có contract chuẩn hóa chung để join theo cùng dòng/cột.
4. Đưa trực tiếp `context.evidence_periods`, `values[*].period`, `column_headers` hoặc normalized E2 headers vào C2 sẽ tạo target leakage.

## 3. Shared source packet

Mỗi record chỉ chứa:

- `record_id`, `chunk_id`: khóa điều khiển, không được đưa vào prompt;
- raw row label/code/unit;
- row bbox và ordered raw values với source bbox/column ordinal;
- raw OCR lines, token IDs và bbox;
- document reporting context đã xác minh trước method inference;
- constraints yêu cầu unique value–column mapping và cho phép abstain.

`document_reporting_context` chỉ được dùng khi OCR có một biểu thức tương đối được trích dẫn rõ. Context không được tự tạo period khi header thiếu hoặc mơ hồ.

SG-STR được chạy lại từ chính `common_source_input.jsonl`, không đọc trực tiếp chunk periods hoặc page cache riêng. E1 được materialize từ shared row/value localization; E2, C7/C8 và relative resolver vẫn thuộc SG-STR. C2 nhận cùng packet nhưng tự chọn header candidates trong adapter của C2.

Các field bị cấm gồm:

- `evidence_periods`, `values[*].period`, `period_label`;
- `column_headers`, `raw_temporal_header`, `header_groups`, `composite_headers`;
- query/query period;
- Gold;
- SG-STR/C2 predictions;
- final or predicted period keys.

## 4. Input statistics

| Thành phần | Số lượng |
|---|---:|
| Shared records | 435 |
| Stage 1 records | 435 |
| Stage 2 value calls | 901 |
| Rows có 2 values | 419 |
| Rows có 3 values | 1 |
| Rows có 4 values | 15 |
| Empty target-header candidate sets | 0 |
| Column-ordinal mismatches | 0 |
| Input schema errors | 0 |

Các PDF gốc nằm trong split `test`, nhưng 71 trang nguồn đã được mở để khảo sát và dùng khi bổ sung relative-header rules. Do đó 435 records được gắn `DEVELOPMENT_AUDIT_EXPOSED_NO_GOLD`, không còn được coi là official held-out population. Chúng phù hợp cho kiểm tra implementation và paired comparison có cùng mức source exposure, nhưng không đủ để khẳng định khả năng tổng quát hóa.

## 5. Output contract chung

Output chuẩn hóa của cả hai phương pháp dùng:

- `record_id + chunk_id`;
- method;
- `COMPLETE`, `ABSTAIN` hoặc `FAILED`;
- mapping theo `value_index + source_column_ordinal`;
- raw value;
- canonical period;
- raw header evidence và token IDs;
- `RAW_HEADER_ONLY` hoặc `RAW_HEADER_PLUS_DOCUMENT_REPORTING_CONTEXT`.

SG-STR hiện đã được chuyển sang contract này:

- 435 records;
- 349 `COMPLETE`;
- 86 `ABSTAIN`;
- 704 value mappings;
- 704/704 mappings có raw header token trace;
- toàn bộ 704 mappings dùng relative header kết hợp document reporting context.

C2 output chỉ được tạo sau khi inference thật hoàn tất. Không tạo output giả hoặc copy SG-STR mapping sang C2.

## 6. Kiểm soát leakage

Thiết kế chính không phải zero-context OCR-only. Reporting context chứa start/end của kỳ báo cáo và vì vậy là một tín hiệu mạnh. Nó vẫn hợp lệ cho so sánh chính vì:

1. metadata được xác minh ở cấp tài liệu trước inference;
2. SG-STR đã sử dụng đúng metadata này;
3. C2 nhận cùng context;
4. validator chỉ chấp nhận dùng context nếu model trích dẫn raw relative-header tokens đúng cột;
5. context không được dùng để lấp header bị thiếu.

Nên báo cáo đây là **shared-context conditional comparison**, không tuyên bố là OCR-only comparison.

Ngoài ra, cần phân biệt **công bằng giữa hai phương pháp** với **độc lập của evaluation**. Shared packet làm hai phương pháp nhận thông tin cân bằng; nó không phục hồi trạng thái held-out đã mất sau khi source pages được dùng để thiết kế quy tắc. Official evaluation cần một tập PDF/trang chưa từng được dùng để khảo sát hoặc sửa SG-STR/C2.

Một ablation bổ sung có thể chạy sau này là **OCR-only**: đồng thời tắt relative resolver của SG-STR và loại document context khỏi C2. Không được chỉ bỏ context ở một phương pháp.

## 7. Trạng thái kiểm tra

- C2 tests: 33 passed.
- Full C2 dry-run: 435 records, 901 values, không gọi Ollama.
- Common input schema: 435/435 valid.
- C2 target header candidates: 901/901 non-empty.
- C2/source column ordinals: 901/901 nhất quán.
- Không có inference thật hoặc Gold evaluation trong bước này.
- C2 vẫn ở trạng thái development open; chưa freeze.

## 8. Artifacts

- `inputs/independent_method_comparison/common_source_input.jsonl`
- `inputs/independent_method_comparison/c2_stage1_input.jsonl`
- `inputs/independent_method_comparison/c2_stage2_input.jsonl`
- `inputs/independent_method_comparison/record_registry.jsonl`
- `inputs/independent_method_comparison/manifest.json`
- `predictions/independent_method_comparison/sgstr_normalized_output.jsonl`
- `schemas/independent_temporal_method_input.schema.json`
- `schemas/independent_temporal_method_output.schema.json`
- `logs/sgstr_independent_common_input/manifest.json`
- `logs/c2/independent_shared_input_dry_run_v3/run_manifest.json`

Sau khi chạy C2 inference thật, dùng `scripts/normalize_independent_method_outputs.py --method c2` để tạo output cùng contract. Chỉ sau đó mới mở Gold độc lập và tính accuracy, recovery, false correction và abstention trên cùng `(chunk_id, source_column_ordinal)` population.
