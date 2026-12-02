# PROMPT TRIỂN KHAI FINSTRUCT-INSPIRED C2 — QWEN3-4B

## 1. Vai trò và phạm vi

Bạn là kỹ sư Machine Learning/NLP triển khai baseline **FINSTRUCT-inspired C2 temporal provenance** cho benchmark RQ1c.

Bài toán là:

> Source-grounded value–column–temporal recovery từ bảng trong báo cáo tài chính PDF tiếng Việt.

Baseline sử dụng Qwen3-4B chạy cục bộ qua Ollama để tạo đối chứng cho SG-STR. Đây là một adaptation hai giai đoạn lấy cảm hứng từ FINSTRUCT, không phải bản tái lập nguyên bản thí nghiệm inline XBRL của paper.

Trong nhiệm vụ này:

- chỉ triển khai C2, unit tests, dry-run và development smoke test nhỏ;
- không sửa SG-STR;
- không chạy full benchmark;
- không mở Gold hoặc extracted provenance trong inference;
- không sửa PDF, chunking, common input, Qwen input, sealed data hoặc split;
- không thay đổi JSON Schema hiện có nếu chưa chứng minh schema hiện tại không thể biểu diễn output;
- không tạo prediction minh họa giả trong file prediction chính.

Paper chỉ là nguồn cảm hứng kiến trúc. Các tham số runtime dưới đây là quyết định của benchmark này; không được tuyên bố chúng là cấu hình nguyên bản của paper nếu chưa có trích dẫn kiểm chứng trực tiếp.

## 2. Contract thực tế của codebase

Trước khi viết code, phải đọc đầy đủ:

- `chunk/benchmark/README.md`;
- `chunk/benchmark/schemas/temporal_recovery_input.schema.json`;
- `chunk/benchmark/schemas/temporal_recovery_output.schema.json`;
- `chunk/benchmark/scripts/build_qwen_inputs.py`;
- `chunk/benchmark/scripts/validate_benchmark.py`;
- một số record thật trong hai file input Qwen.

Không tìm hoặc sử dụng các file example cũ như:

- `qwen3_4b_output.tmp.example.jsonl`;
- `sgstr_output.tmp.example.jsonl`;
- `temporal_recovery_input.example.jsonl`.

Các file này không còn là contract của benchmark.

### 2.1. Input Qwen thực sự

Canonical common input của benchmark là:

`chunk/benchmark/inputs/temporal_recovery_input.jsonl`

Tuy nhiên, C2 inference phải đọc hai derivative đã được sanitize sẵn:

- `chunk/benchmark/inputs/qwen_stage1_input.jsonl`;
- `chunk/benchmark/inputs/qwen_stage2_input.jsonl`.

Không dựng lại hai file này trong runner và không đọc common input để bổ sung field bị thiếu. `build_qwen_inputs.py` là bước duy nhất tạo Qwen inputs từ common input.

Hiện tại:

- Stage 1 có một record cho mỗi `record_id`;
- Stage 2 có một record cho mỗi cặp `record_id + target_value_index`;
- Stage 2 vẫn chứa toàn bộ dòng và toàn bộ giá trị để mô hình quan sát bố cục;
- `stage1_result_ref` chỉ là chỉ dẫn runtime, không phải prediction.

### 2.2. Các field chỉ dùng ở control plane

Các field sau có thể dùng để điều phối run nhưng không được serialize vào prompt gửi mô hình:

- `record_id`;
- `benchmark_status`;
- `schema_version`;
- `task`;
- `stage1_result_ref`.

Đặc biệt, `benchmark_status` đang cho biết development hay held-out test. Field này chỉ được dùng để lọc split và tuyệt đối không được đưa vào prompt.

### 2.3. Field được phép đưa vào prompt

Stage 1 chỉ được nhận:

- `candidate_anchor.row_label`;
- `candidate_anchor.row_code`;
- `candidate_anchor.raw_unit`;
- `candidate_anchor.row_bbox`;
- `candidate_anchor.ordered_values`;
- `source_evidence.page`;
- `source_evidence.evidence_window_bbox`;
- `source_evidence.ocr_lines` và raw words/bbox.

Closed label set là chỉ dẫn tĩnh trong prompt/structured-output schema, không phải field dữ liệu được truyền từ record.

Stage 2 chỉ được nhận:

- toàn bộ các field nguồn được phép ở Stage 1;
- `target_value_index`;
- Stage 1 result do chính C2 tạo cho cùng `record_id`.

`recovery_constraints` và `output_contract` không được đưa vào model payload. Các ràng buộc output được mã hóa bằng chỉ dẫn tĩnh, structured-output schema và validator.

Không generic-dump toàn bộ JSON record vào prompt. Phải dựng prompt bằng allowlist field rõ ràng.

## 3. Chống data leakage

C2 và mọi module inference của C2 bị cấm đọc:

- `sealed/value_period_gold.jsonl`;
- `sealed/extracted_provenance.jsonl`;
- `predictions/sgstr_output.jsonl`;
- artifact E2/C7/C8 hoặc output trung gian của SG-STR;
- source registry, PDF manifest hoặc page-geometry registry để bổ sung dữ liệu inference;
- PDF gốc;
- query, query period, retrieval result;
- parser period, normalized column header hoặc candidate text ghép sẵn kỳ–giá trị.

Không được truyền tên PDF, tên doanh nghiệp, `chunk_id`, split hoặc đường dẫn nguồn cho mô hình.

Ngày tháng xuất hiện thật trong `source_evidence` không phải leakage và phải được giữ nguyên.

Runner phải có static/runtime leakage guard dựa trên allowlist. Tiếp tục chạy validator hiện có để kiểm tra các key cấm. Không sửa Gold hoặc dữ liệu nguồn để làm validator pass.

## 4. Kiến trúc hai giai đoạn

```text
qwen_stage1_input.jsonl
        |
        v
Prompt allowlist + validation
        |
        v
Qwen3-4B Stage 1 (1 sample)
        |
        v
Internal Stage 1 result
        |
        +-----------------------------+
                                      |
qwen_stage2_input.jsonl               |
        |                             |
        v                             v
Join đúng record_id + target_value_index
        |
        v
Qwen3-4B Stage 2 (3 samples/value)
        |
        v
Parse và validate từng sample
        |
        v
Majority voting trên mapping hoàn chỉnh
        |
        v
Row-level aggregation
        |
        v
temporal_recovery_output_v1
```

So sánh với SG-STR là **conditional on shared canonical chunk geometry**. Không tuyên bố C2 tự thực hiện end-to-end row/table localization.

## 5. Stage 1 — Phân loại statement context

Closed label set phải lấy đúng từ `qwen_stage1_input.jsonl`:

- `BALANCE_SHEET`;
- `INCOME_STATEMENT`;
- `CASH_FLOW_STATEMENT`;
- `NOTES`;
- `OTHER`;
- `UNKNOWN`.

Stage 1 không được đọc statement type từ registry hoặc tên file.

### 5.1. Internal response contract

Phản hồi mô hình phải được parse về dạng nội bộ:

```json
{
  "status": "DETERMINED",
  "statement_type": "NOTES",
  "evidence_token_ids": ["L001_T001"]
}
```

hoặc:

```json
{
  "status": "ABSTAIN",
  "statement_type": "UNKNOWN",
  "evidence_token_ids": [],
  "reason_code": "INSUFFICIENT_SECTION_EVIDENCE"
}
```

`evidence_token_ids` phải là token ID dạng `Lnnn_Tnnn`, không dùng line ID `Lnnn` thay thế token ID.

Nếu `status=DETERMINED`, phải có ít nhất một evidence token tồn tại trong record. `FAILED` là trạng thái do controller tạo cho lỗi kỹ thuật, không phải nhãn để mô hình tự chọn.

### 5.2. Cấu hình mặc định

- model: cấu hình qua CLI, mục tiêu `qwen3:4b-q4_K_M`;
- `temperature=0`;
- một sample;
- structured JSON output nếu Ollama hỗ trợ;
- `think=false` nếu model/runtime hỗ trợ;
- `num_predict` đủ cho JSON và evidence IDs, mặc định dự kiến 256, không khóa ở 64 nếu gây truncation;
- không few-shot bằng Gold.

Mọi giá trị thực tế phải nằm trong config và run manifest.

## 6. Stage 2 — Khôi phục value–column–period mapping

Đơn vị suy luận là một `record_id + target_value_index`.

Mô hình được quan sát toàn bộ dòng và các value bbox nhưng chỉ dự đoán mapping cho target value hiện tại.

Không tự động gán `source_column_ordinal = target_value_index`. Phải kiểm tra vị trí bbox và thứ tự cột số trong nguồn. Ordinal phải nằm trong miền hợp lệ của dòng.

### 6.1. Internal response contract

Response thành công:

```json
{
  "target_value_index": 0,
  "status": "MAPPED",
  "source_column_ordinal": 0,
  "parent_header_token_ids": null,
  "child_header_token_ids": ["L015_T001", "L015_T002"],
  "canonical_period": {
    "type": "RANGE",
    "start": "2026-01-01",
    "end": "2026-03-31"
  },
  "evidence_token_ids": ["L015_T001", "L015_T002"],
  "reason_code": null
}
```

Response abstain:

```json
{
  "target_value_index": 0,
  "status": "ABSTAIN",
  "source_column_ordinal": null,
  "parent_header_token_ids": null,
  "child_header_token_ids": null,
  "canonical_period": null,
  "evidence_token_ids": [],
  "reason_code": "MISSING_TEMPORAL_HEADER"
}
```

Không yêu cầu mô hình sinh `raw_value` hoặc `raw_text` header. Output adapter phải:

- sao chép `raw_value` nguyên văn từ input theo `value_index`;
- dựng `parent_header.raw_text` và `child_header.raw_text` từ các token được trích dẫn, theo thứ tự hình học nguồn;
- không sửa OCR text;
- không tạo header nếu danh sách token tương ứng rỗng/null.

Cách này bảo đảm final mapping tương thích schema mà không tin vào header text do mô hình tự viết.

### 6.2. Reason code cho model abstention

Dùng enum cố định:

- `MISSING_TEMPORAL_HEADER`;
- `AMBIGUOUS_COLUMN_ORDER`;
- `AMBIGUOUS_PARENT_HEADER_SCOPE`;
- `CONFLICTING_TEMPORAL_EVIDENCE`;
- `INCOMPLETE_SOURCE_CONTEXT`;
- `UNSUPPORTED_TEMPORAL_EXPRESSION`;
- `OTHER`.

`INVALID_JSON`, timeout và lỗi Ollama là lỗi kỹ thuật, không được gộp vào các reason code thiếu bằng chứng.

### 6.3. Quy tắc temporal

Prompt Stage 2 phải yêu cầu:

1. Chỉ sử dụng OCR/layout được cấp.
2. Cột đích phải được nối với header bằng hình học nguồn.
3. Parent header chỉ được gán khi phạm vi của nó hỗ trợ cột đích; không mở rộng parent sang cột khác chỉ vì nó nằm gần.
4. Không tạo tiêu đề hoặc ngày không có trong nguồn.
5. Không dùng filename, reporting period hoặc kiến thức về query.
6. Không mặc định ngày đơn lẻ là `POINT_IN_TIME`.
7. Chỉ phát hành `POINT_IN_TIME` khi có ngữ nghĩa số dư/thời điểm rõ từ tiêu đề hoặc statement context cùng cấu trúc bảng.
8. Chỉ phát hành `RANGE` khi có start–end rõ hoặc duration cue rõ như quý, ba/sáu/chín tháng, lũy kế từ đầu năm.
9. Không suy ngày bắt đầu chỉ từ một ngày kết thúc thiếu duration semantics.
10. Hai kỳ có cùng endpoint nhưng khác `POINT_IN_TIME/RANGE` hoặc khác start date là hai kỳ khác nhau.
11. Nếu parent/child xung đột và nguồn không phân giải được, `ABSTAIN`.
12. Nếu thiếu header hoặc mapping cột không duy nhất, `ABSTAIN`.
13. Không sửa ngày OCR bằng kiến thức bên ngoài.
14. Mọi prediction phải trích dẫn token tồn tại trong input.

Các quy tắc này là validity constraints của baseline C2, không được import output hoặc decision của C7/C8 từ SG-STR.

### 6.4. Cấu hình mặc định

- `temperature=0.7`;
- `top_p=0.9` như cấu hình benchmark dự kiến, không tuyên bố là tham số bắt buộc của paper;
- ba samples cho mỗi target value;
- structured JSON output nếu Ollama hỗ trợ;
- `think=false` nếu runtime hỗ trợ;
- `num_predict=1024` mặc định;
- `num_ctx` cấu hình qua file/CLI, phải ghi giá trị runtime thực tế;
- không few-shot bằng Gold.

Không tự động cắt source context. Nếu context vượt giới hạn, chỉ được dùng một truncation policy cố định, được test và ghi log. Policy phải giữ target row, target value và vùng header phía trên. Nếu không bảo toàn được bằng chứng, trả lỗi kỹ thuật hoặc model abstention phù hợp; không đọc PDF để bù.

## 7. Parse, validation và voting

### 7.1. Validate từng sample trước khi vote

Mỗi sample Stage 2 chỉ hợp lệ khi:

- JSON parse thành công;
- `target_value_index` đúng target đang chạy;
- status thuộc `MAPPED/ABSTAIN`;
- nếu mapped: ordinal hợp lệ, canonical period đúng định dạng và start không sau end;
- mọi evidence token tồn tại trong cùng record;
- header token là tập con của evidence token hoặc được hợp nhất rõ ràng bởi adapter;
- cited header có quan hệ hình học hợp lệ với cột mục tiêu;
- không chứa field/giá trị lấy từ sealed data.

Sample invalid phải được lưu cùng lỗi và không được tự sửa thành prediction hợp lệ.

Chỉ retry tự động cho lỗi transport/timeout theo policy đã khóa. Không reprompt âm thầm chỉ vì output semantic không như mong muốn.

### 7.2. Voting policy

Không bỏ phiếu độc lập từng ngày hoặc từng field rồi ghép thành mapping chưa từng xuất hiện.

Với mỗi valid mapped sample, tạo khóa:

```text
(source_column_ordinal, normalized canonical_period)
```

Quy tắc:

- `UNANIMOUS`: 3 valid samples cùng khóa;
- `MAJORITY`: ít nhất 2 valid samples cùng khóa;
- `DISPUTED`: không có 2 samples cùng khóa;
- chỉ một valid mapped sample: `DISPUTED`;
- các sample đều abstain cùng reason có thể tổng hợp thành value-level `ABSTAIN`;
- tie, disagreement giữa period và column hoặc evidence không hợp lệ: value-level `ABSTAIN`.

Khi có majority, chọn nguyên vẹn một sample trong nhóm thắng bằng tie-break cố định, ví dụ sample có đầy đủ evidence hợp lệ nhất rồi đến sample index nhỏ nhất. Không ghép header/evidence từ sample thua hoặc từ nhiều sample khác nhau.

Agreement không phải calibrated probability.

## 8. Final output phải khớp schema hiện có

Output chính khi được phép chạy full inference:

`chunk/benchmark/predictions/qwen3_4b_output.jsonl`

Phải dùng:

```json
{
  "schema_version": "temporal_recovery_output_v1",
  "record_id": "RXXXXXX",
  "method": "QWEN3_4B_C2",
  "source_reconstruction": {
    "status": "COMPLETE",
    "reason": null,
    "value_period_mappings": []
  },
  "stage1": {},
  "stage2": {},
  "generation": {},
  "sampling": {},
  "agreement": {},
  "validation": {}
}
```

Các điểm bắt buộc:

- `method` là string enum `QWEN3_4B_C2`, không phải object;
- không yêu cầu `artifact_status`, `report_context` hoặc `gold_or_reference_used_in_inference` vì chúng không thuộc contract hiện tại;
- Qwen không xuất top-level `decision` vì `KEEP_VERIFIED/RECONCILE` cần extracted provenance, dữ liệu mà C2 không được đọc;
- metadata model đặt trong `generation`/run manifest;
- sampling config đặt trong `sampling`;
- Stage 1 result đặt trong `stage1`;
- per-value samples, parse status và final value decision đặt trong `stage2`;
- agreement per value đặt trong `agreement`;
- leakage/schema/evidence checks đặt trong `validation`.

### 8.1. Final mapping contract

Mỗi mapping thành công phải có đúng:

- `value_index`;
- `raw_value` sao chép nguyên văn từ input;
- `source_column_ordinal`;
- `parent_header` là object hoặc null;
- `child_header` là object hoặc null;
- `canonical_period`;
- top-level `evidence_token_ids` có ít nhất một token.

Header object phải có:

- `raw_text` dựng từ token nguồn;
- `evidence_token_ids`.

Không thêm field vào mapping/header vì các object này có `additionalProperties=false`.

### 8.2. Row-level status theo schema hiện có

Schema không có `PARTIAL` hoặc `ERROR`. Dùng chính xác:

- `COMPLETE`: mọi input `value_index` có đúng một valid mapping;
- `ABSTAIN`: thiếu ít nhất một value mapping vì thiếu/không đủ bằng chứng; được phép giữ các mapping thắng hợp lệ của value khác trong `value_period_mappings`;
- `FAILED`: lỗi kỹ thuật làm run của record không hoàn tất đáng tin cậy.

Nếu row-level `ABSTAIN` có một số mapping hợp lệ, phải ghi:

- `source_reconstruction.reason = "INCOMPLETE_ROW_MAPPING"`;
- đầy đủ trạng thái của mọi value trong `stage2`;
- danh sách mapped và abstained value indexes trong `validation`.

Không được bỏ sót value âm thầm. Validator hiện có yêu cầu `COMPLETE` bao phủ mọi value đúng một lần.

## 9. Ollama và cấu hình runtime

Môi trường mục tiêu hiện có Ollama và model `qwen3:4b-q4_K_M`, nhưng runner vẫn phải kiểm tra lại ở runtime.

Yêu cầu:

- không tự tải model;
- không fallback sang model khác;
- không dùng cloud API;
- ghi model tag, model digest/blob identity nếu lấy được, Ollama version và options;
- cấu hình rõ `think`, `temperature`, `top_p`, `num_predict`, `num_ctx`, timeout;
- không dùng model default âm thầm;
- lỗi VRAM/context phải được báo cáo và ghi log;
- không tuyên bố tái lập FINSTRUCT nguyên bản.

## 10. Tổ chức mã nguồn

Giữ implementation nhỏ và tách biệt, ưu tiên:

```text
chunk/benchmark/
├── configs/c2_default.json
├── prompts/c2/stage1.txt
├── prompts/c2/stage2.txt
├── scripts/c2/run_c2.py
├── scripts/c2/c2_core.py
├── scripts/c2/ollama_client.py
├── tests/c2/
└── logs/c2/
```

Không tạo quá nhiều module nếu ba module trên đã đủ rõ. Không sửa SG-STR.

### 10.1. Run artifacts

Mỗi run tạo thư mục riêng:

```text
logs/c2/<run_id>/
├── run_manifest.json
├── stage1_results.jsonl
├── raw_stage2_generations.jsonl
├── normalized_output.jsonl
└── errors.jsonl
```

Development smoke output phải nằm trong run directory, không ghi vào canonical `predictions/qwen3_4b_output.jsonl`.

Chỉ một full run được phê duyệt mới được ghi file prediction canonical.

## 11. CLI

CLI tối thiểu:

```powershell
python chunk/benchmark/scripts/c2/run_c2.py `
  --stage1-input chunk/benchmark/inputs/qwen_stage1_input.jsonl `
  --stage2-input chunk/benchmark/inputs/qwen_stage2_input.jsonl `
  --model qwen3:4b-q4_K_M `
  --split dev `
  --config chunk/benchmark/configs/c2_default.json `
  --dry-run
```

Hỗ trợ:

- `--stage1-input`;
- `--stage2-input`;
- `--model`;
- `--split dev|test|all`;
- `--limit`;
- `--record-id`;
- `--config`;
- `--dry-run`;
- `--output-dir`;
- `--resume` nếu có thể kiểm tra cùng run config một cách an toàn.

Mặc định chỉ cho phép `dev`. Muốn chạy `test` hoặc ghi canonical prediction phải có flag rõ ràng. Không đưa split/control metadata vào prompt.

`--dry-run` phải dựng prompt, kiểm tra join, schema, leakage và context policy nhưng không gọi Ollama.

Resume phải từ chối:

- duplicate `record_id`;
- thay model/config/prompt trong cùng run;
- thiếu raw generations cần thiết để tái tính vote.

Run fingerprint/hash phải được tạo tự động trong run manifest; không yêu cầu người dùng sửa hash benchmark thủ công sau mỗi development run.

## 12. Logging và tái lập

Run manifest cần lưu:

- `run_id`, thời điểm;
- code version hoặc Git commit nếu có;
- input paths và runtime fingerprints;
- prompt version/fingerprint;
- model tag/digest;
- Ollama version;
- sampling/context options;
- seed nếu runtime thực sự hỗ trợ và sử dụng;
- số record/value dự kiến, đã xử lý, abstain và failed;
- retry policy;
- marker xác nhận inference không mở sealed files.

Không ghi Gold hoặc extracted provenance vào logs.

Phải lưu đủ ba raw Stage 2 generations để có thể chạy lại parser/voting mà không gọi model.

Phân biệt:

- transport/API failure;
- timeout;
- invalid JSON;
- invalid evidence reference;
- invalid period;
- model abstention;
- disputed vote.

## 13. Tests bắt buộc

Unit tests dùng synthetic fixtures/mock responses, không ghi vào benchmark chính:

1. Join Stage 1/Stage 2 đúng `record_id`.
2. Một dòng hai values và hai RANGE.
3. Một dòng bốn values có số trùng nhau.
4. Parent/child header nhiều tầng.
5. POINT_IN_TIME có semantics rõ.
6. Ngày kết thúc nhưng thiếu duration cue phải abstain.
7. OCR ngày bị lỗi.
8. OCR raw value bị lỗi nhưng runner không sửa raw value.
9. Thiếu temporal header.
10. Evidence token không tồn tại.
11. Header token có geometry không hỗ trợ target column.
12. Ba samples đồng thuận.
13. Hai samples đồng thuận.
14. Ba samples bất đồng.
15. Một valid sample duy nhất.
16. Invalid JSON.
17. Missing `value_index`.
18. Input/prompt builder gặp forbidden field.
19. `COMPLETE` nhưng thiếu mapping phải bị từ chối.
20. Partial value abstention phải thành row-level `ABSTAIN`, không tạo status ngoài schema.
21. Dry-run không gọi Ollama.
22. Inference code không import hoặc mở Gold, extracted provenance hay SG-STR output.

Sau unit tests:

- chạy benchmark validator;
- chạy dry-run trên development input;
- nếu model sẵn sàng, chỉ chạy smoke test nhỏ trên một số record dev;
- không chạy toàn bộ dev/test nếu chưa được người dùng phê duyệt.

## 14. Tiêu chí nghiệm thu milestone triển khai

Milestone chỉ đạt khi:

1. Runner đọc trực tiếp hai Qwen input hiện có.
2. Không sửa input, Gold, PDF, chunking, split, SG-STR hoặc schema chung.
3. Prompt được dựng bằng allowlist và không chứa `benchmark_status`/registry metadata.
4. Stage 1 xuất closed-label result có evidence hợp lệ.
5. Stage 2 chạy theo từng value, ba samples/value.
6. Mọi sample được lưu và validate trước vote.
7. Voting không ghép mapping chưa từng được một sample dự đoán.
8. Final output có `method="QWEN3_4B_C2"` và qua schema/benchmark validator.
9. `COMPLETE/ABSTAIN/FAILED` được dùng đúng nghĩa.
10. Mọi input value đều có trạng thái trong `stage2`, kể cả khi row abstain/failed.
11. Có dry-run không cần Ollama.
12. Có unit-test report và development smoke report.
13. Không có prediction giả hoặc metric Gold.
14. Không mở held-out Gold để điều chỉnh prompt/config.

## 15. Sản phẩm cần giao và điểm dừng

Giao:

- source code C2;
- prompt Stage 1/Stage 2;
- config mặc định;
- unit tests và test report;
- dry-run report;
- development smoke output/log nếu được chạy;
- hướng dẫn CLI;
- danh sách file tạo/thay đổi;
- mô tả input allowlist và leakage guard;
- mô tả voting/abstain/technical failure;
- mô tả các hạn chế còn lại.

Không báo cáo accuracy, correction recall hoặc metric dùng Gold trong milestone này.

Dừng sau unit tests, dry-run và smoke test dev nhỏ. Không tự chạy full development, held-out test hoặc evaluator.
