# FINSTRUCT-inspired C2 — Implementation Report

## 1. Kết quả milestone

Baseline C2 đã được triển khai độc lập trong `chunk/benchmark/` và tạo output tương thích `temporal_recovery_output_v1`.

Phạm vi đã hoàn thành:

- Stage 1 phân loại statement context;
- Stage 2 khôi phục từng `record_id + target_value_index`;
- ba samples cho mỗi value;
- structured-output parsing, source-evidence validation và majority voting;
- row-level aggregation thành `COMPLETE`, `ABSTAIN` hoặc `FAILED`;
- Ollama client cục bộ;
- leakage guard theo allowlist;
- CLI, dry-run, run manifest và raw-generation logs;
- unit tests và development smoke test nhỏ.

Chưa chạy full development, held-out test, Gold evaluation hoặc ghi `predictions/qwen3_4b_output.jsonl`.

## 2. Kiến trúc thực tế

```text
qwen_stage1_input.jsonl
  -> allowlist prompt
  -> Qwen3-4B Stage 1
  -> statement context

qwen_stage2_input.jsonl + Stage 1 result
  -> deterministic geometry view phía trên target row
  -> 3 Qwen samples / target value
  -> parse và source-grounding validation
  -> majority vote trên (source column, canonical period)
  -> aggregate toàn dòng
  -> temporal_recovery_output_v1
```

Stage 2 không dùng period parser. Geometry view chỉ:

- xác định target numeric column từ bbox;
- giữ toàn bộ OCR line nằm phía trên target row;
- đánh dấu token có thể giao với numeric column nào;
- không gán header semantics hoặc temporal period trước cho mô hình.

So sánh với SG-STR vì vậy là conditional trên shared canonical chunk geometry.

## 3. Input và kiểm soát truy cập

C2 chỉ đọc:

- `inputs/qwen_stage1_input.jsonl`;
- `inputs/qwen_stage2_input.jsonl`;
- prompt và config C2.

Các field `record_id`, `benchmark_status`, `schema_version`, `task` và `stage1_result_ref` chỉ dùng ở control plane. Chúng không được đưa vào prompt.

Allowlist model input đã được siết lại ở prompt version `c2_prompt_v1_3`:

- Stage 1 chỉ nhận `candidate_anchor` và `source_evidence`;
- Stage 2 nhận `candidate_anchor`, `source_evidence` đã sanitized, kết quả Stage 1 và `target_value_index` là khóa điều khiển cho lượt suy luận từng giá trị;
- `output_contract` và `recovery_constraints` không còn được đưa vào model payload; output contract được thực thi bằng static prompt, structured-output schema và validator;
- không có parser-inferred period, extracted provenance, Gold period hoặc SG-STR prediction trong payload.

Runner không mở:

- reference labels;
- initial extracted/parser provenance;
- SG-STR predictions;
- PDF, query hoặc registry để bổ sung inference context.

Dry-run và run manifest đều ghi lại access-policy marker tương ứng.

## 4. Prompt và model response

### Stage 1

Closed labels:

- `BALANCE_SHEET`;
- `INCOME_STATEMENT`;
- `CASH_FLOW_STATEMENT`;
- `NOTES`;
- `OTHER`;
- `UNKNOWN`.

Stage 1 phải trả statement label và source token IDs.

### Stage 2

Model chỉ trả:

- target value index;
- source column ordinal;
- parent/child header token IDs;
- canonical period;
- evidence token IDs;
- mapped/abstain status và reason code.

`raw_value` được sao chép nguyên văn từ input. Header `raw_text` được dựng từ token nguồn; model không được tự viết lại OCR header.

## 5. Validation và voting

Mỗi sample được kiểm tra trước khi vote:

- JSON/response schema;
- target index và source-column ordinal;
- token ID tồn tại;
- header nằm phía trên target row;
- child header thuộc target numeric column;
- canonical date/range hợp lệ;
- không có field bị cấm.

Voting dùng khóa nguyên tử:

```text
(source_column_ordinal, normalized canonical_period)
```

Không ghép start/end/header từ nhiều sample khác nhau. Khi có majority, hệ thống chọn nguyên vẹn một sample thắng bằng tie-break cố định.

Phân loại cuối:

- `COMPLETE`: mọi value có mapping hợp lệ;
- `ABSTAIN`: thiếu mapping vì evidence/mapping ngữ nghĩa không đủ hoặc bị tranh chấp;
- `FAILED`: lỗi kỹ thuật làm không đủ samples hợp lệ.

Một dòng `ABSTAIN` vẫn có thể giữ mapping hợp lệ của các value khác.

## 6. Cấu hình runtime

Config: `configs/c2_default.json`.

- Model: `qwen3:4b-q4_K_M`;
- Runtime: Ollama;
- Stage 1: temperature 0, một sample, `think=false`, `num_predict=256`, tối đa 12 evidence IDs;
- Stage 2: temperature 0.7, top-p 0.9, ba seeds cố định, `think=false`, `num_predict=1024`;
- `num_ctx=32768` cho cả hai stage;
- không fallback model, không cloud API và không tự tải model.

Run manifest tự ghi model digest, Ollama version, input/prompt/source hashes và runtime options. Người dùng không phải sửa hash benchmark thủ công sau mỗi development run.

## 7. Unit tests

Lệnh:

```powershell
python -m pytest chunk/benchmark/tests/c2 -q
```

Kết quả cuối:

```text
19 passed
```

Tests bao phủ:

- prompt allowlist và field cấm;
- Stage 1 evidence IDs;
- duplicate numeric values;
- source-column validation;
- header geometry;
- explicit abstention;
- invalid JSON;
- canonical date không được source token hỗ trợ;
- unanimous/majority/disputed voting;
- không field-level merge;
- semantic invalid grounding -> `ABSTAIN`;
- technical invalid samples -> `FAILED`;
- partial và complete row output;
- held-out protection;
- dry-run không gọi Ollama.

## 8. Development dry-run

Lệnh:

```powershell
python chunk/benchmark/scripts/c2/run_c2.py `
  --dry-run `
  --split dev `
  --output-dir chunk/benchmark/logs/c2/dry_run_development_v1_2_20261104
```

Kết quả:

- 285 development records;
- 570 target values;
- không gọi Ollama;
- Stage 1 prompt lớn nhất: 52.285 ký tự;
- Stage 2 prompt lớn nhất: 69.931 ký tự;
- join và prompt construction hoàn tất.

## 9. Development smoke test

Final allowlist smoke run:

```powershell
python chunk/benchmark/scripts/c2/run_c2.py `
  --split dev `
  --record-id R000067 `
  --output-dir chunk/benchmark/logs/c2/smoke_dev_1_allowlist_v1_3_20261104
```

Môi trường quan sát:

- Ollama `0.40.13`;
- Qwen3 4B Q4_K_M;
- model digest `2bfd38a7daaf4b1037efe517ccb73d1a3bbd4822cf89f1a82be1569050a114e0`;
- 1 record, 2 target values;
- prompt version `c2_prompt_v1_3`;
- runtime khoảng 72,97 giây;
- final decision: `ABSTAIN`;
- output qua `temporal_recovery_output_v1` schema.

Mỗi `target_value_index` được chạy ba sample riêng với ba seed đã khóa. Output dòng vẫn giữ `source_reconstruction.value_period_mappings`, cùng cấu trúc cần thiết để so sánh với SG-STR.

`R000001` thuộc `HELD_OUT_TEST_PENDING_GOLD`. Record này không xuất hiện trong bất kỳ C2 development log nào và không được dùng để chọn prompt, validator hay quy tắc bỏ phiếu. Chuỗi `R000001` trong tài liệu đặc tả chỉ là JSON minh họa schema, không phải inference record.

Đây không phải metric accuracy. Smoke record cho thấy model 4B vẫn trích một số token từ cả hai numeric columns và tạo một số date representation không được nguồn hỗ trợ. Validator từ chối các mapping đó và chuyển thành `ABSTAIN(INVALID_SOURCE_GROUNDING)` thay vì phát hành prediction thiếu căn cứ.

### Lịch sử sửa lỗi development

- Smoke đầu tiên hoàn thành inference nhưng lỗi bước ghi relative output path; runner đã được sửa để resolve output directory và toàn bộ smoke được chạy lại.
- Các smoke trung gian phát hiện model sao chép target index từ JSON example và chọn target-row tokens làm header. Prompt/schema được sửa bằng target-bound structured schema và fixed geometry rendering.
- Không output trung gian nào được đưa vào canonical prediction hoặc dùng làm Gold.

## 10. CLI sử dụng

Dry-run một số record dev:

```powershell
python chunk/benchmark/scripts/c2/run_c2.py --dry-run --split dev --limit 5
```

Chạy một record dev cụ thể:

```powershell
python chunk/benchmark/scripts/c2/run_c2.py --split dev --record-id R000067
```

Held-out bị chặn mặc định. Nếu sau này đã chốt prompt/config và được phê duyệt:

```powershell
python chunk/benchmark/scripts/c2/run_c2.py `
  --split test `
  --allow-held-out `
  --output-dir <run-directory>
```

Runner không tự ghi canonical prediction. Sau khi một full run được kiểm tra, việc chuyển output sang `predictions/qwen3_4b_output.jsonl` phải là một bước riêng được phê duyệt.

## 11. Development pilot 20 records

Pilot thực tế đã chạy trên 20 development records/40 values với prompt version `c2_prompt_v1_4`. Kết quả tổng quát:

- Stage 1: 20/20 `DETERMINED`, không response bị cắt;
- Stage 2: 120/120 samples bị validator từ chối;
- 40/40 values `ABSTAIN(INVALID_SOURCE_GROUNDING)`;
- không có mapping đủ 2/3 valid samples để phát hành;
- runtime khoảng 32,06 phút;
- không truy cập Gold hoặc held-out.

Chi tiết có trong `C2_DEVELOPMENT_PILOT_REPORT.md`. Kết quả này là audit khả thi và failure modes, không phải accuracy metric.

## 12. Hạn chế và điểm dừng

- Một pilot 20 record dev đã được chạy bằng model thật, nhưng chưa có Stage 2 mapping nào vượt validator.
- Chưa xác định coverage hoặc accuracy của Qwen3-4B.
- Stage 2 prompt/context vẫn tương đối dài.
- Model 4B có thể tạo date format hợp schema nhưng không được token nguồn hỗ trợ; evaluator nguồn hiện ưu tiên an toàn và abstain.
- Chưa chạy full dev, held-out test hoặc Gold evaluator.

Milestone dừng tại development. C2 chưa đủ điều kiện khóa config hoặc mở held-out inference; cần audit/fix Stage 2 grounding trên development trước.

## 13. Follow-up Stage 2 grounding audit

Audit ba development records và pilot tổng quát 10 records đã được thực hiện bằng prompt `c2_prompt_v1_9`. Các thay đổi loại Stage 1 evidence IDs khỏi Stage 2, ràng buộc child header theo đúng numeric column và sửa thứ tự dựng token; validator không được nới lỏng.

Kết quả:

- ba record audit: `15/18` valid samples, `2/3` dòng `COMPLETE`;
- pilot tổng quát: `33/60` valid samples, `11/20` values `MAPPED`, `3/10` dòng `COMPLETE`, không technical failure;
- chưa chạy held-out và chưa tính Gold accuracy.

Chi tiết, bằng chứng PDF, lịch sử v1.4–v1.9 và giới hạn phương pháp nằm trong `C2_STAGE2_GROUNDING_AUDIT.md`. Kết luận dừng không thay đổi: C2 chưa được freeze và canonical prediction vẫn chưa được ghi.

## 14. Cập nhật trạng thái v1.12 — 05/11/2026

Kết luận ở mục 12–13 là trạng thái lịch sử của v1.4–v1.9. Sau audit candidate recall, kiểm tra 11 mapping bằng PDF/Gold dev và hai vòng kiểm tra false accept độc lập, `c2_prompt_v1_12` từng được khóa ở mức development nhưng trạng thái khóa này đã được gỡ theo quyết định của nghiên cứu viên.

- Unit tests: 25 passed.
- Pilot độc lập cuối: 5/20 value được phát hành, 5/5 đúng kỳ, 0 false accept; 15/20 abstain.
- Held-out test chưa chạy; canonical prediction vẫn chưa được ghi.
- C2 hiện ở trạng thái `DEVELOPMENT_REOPENED`; held-out test chưa chạy.
- Báo cáo và snapshot manifest mới nhất: `C2_V1_12_CANDIDATE_AND_MAPPING_AUDIT.md` và `configs/c2_v1_12_snapshot_manifest.json`.

## 15. Cập nhật vòng sửa có mục tiêu v1.13

Vòng chẩn đoán cuối đã audit 30 generation của cột thứ hai, sửa token-level selector, kiểm tra selector trên 285 development records/570 values, kiểm thử parent–child và replay validator trên pilot độc lập. Sau replay, 10/20 values được phát hành, 10/10 đúng, 2/10 dòng COMPLETE; cột thứ hai đạt 2/10. C2 vẫn là `DEVELOPMENT_OPEN_NOT_FROZEN`, chưa chạy held-out và chưa ghi canonical prediction.

Báo cáo mới nhất: `C2_V1_13_FINAL_TARGETED_AUDIT.md`. Snapshot phục hồi không khóa nằm tại `snapshots/c2_v1_13_development_open/`.
