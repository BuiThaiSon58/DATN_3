# C2 Stage 2 Grounding Audit

## 1. Phạm vi và kết luận chính

Audit này xử lý ba yêu cầu trên tập **development**:

1. đối chiếu PDF cho `R000113`, `R000260`, `R000275`;
2. kiểm tra prompt Stage 2 thực tế và cách truyền kết quả Stage 1;
3. sửa lỗi grounding, sau đó chạy lại pilot nhỏ mà không mở held-out test.

Kết luận chính:

- giả thuyết Stage 2 sao chép `evidence_token_ids` của Stage 1 là đúng đối với prompt `v1.4`;
- validator không phải nguyên nhân chính của ba ca được audit: phần lớn mapping cũ bị loại đúng vì chọn token sai cột, sai loại header hoặc sinh kỳ không được token nguồn hỗ trợ;
- prompt/context `v1.9` nâng kết quả trên ba ca audit từ `0/18` lên `15/18` valid samples và từ `0/3` lên `2/3` dòng `COMPLETE`;
- pilot tổng quát 10 development records đạt `33/60` valid samples, `11/20` values được ánh xạ và `3/10` dòng `COMPLETE`;
- kết quả trên chưa phải độ chính xác theo Gold. C2 chưa đủ điều kiện khóa cấu hình hoặc chạy held-out.

Không có output nào trong audit được chép vào `predictions/qwen3_4b_output.jsonl`.

## 2. Kiểm toán ba record bằng PDF nguồn

### 2.1. R000113

PDF trang 8 là **Báo cáo lưu chuyển tiền tệ**, có hai cột kỳ `Quý 1/2026` và `Quý 1/2025`. Ảnh kiểm tra được lưu tại:

`logs/c2/audit_stage2_grounding_v1_4/pdf_pages/R000113_p8.png`.

Trong `v1.4`, Stage 1 gán `INCOME_STATEMENT` và trích `L010_T002`–`L010_T008`. Stage 2 dùng lại đúng nhóm token này làm child header cho cả hai giá trị, rồi sinh cùng một kỳ `POINT_IN_TIME`. Đây là lỗi kết hợp giữa:

- phân loại ngữ cảnh báo cáo chưa ưu tiên tiêu đề báo cáo rõ ràng;
- truyền nguyên evidence IDs của Stage 1 sang Stage 2;
- mô hình chọn sai temporal header và sai ngữ nghĩa `POINT_IN_TIME`/`RANGE`.

Validator từ chối mapping là đúng: các token được trích không phải header thời gian hợp lệ của từng cột.

Ở `v1.9`, Stage 1 đã trả `CASH_FLOW_STATEMENT`. Tuy nhiên dòng vẫn `ABSTAIN`:

- value 0: ba phản hồi hợp lệ nhưng cùng chủ động `ABSTAIN(AMBIGUOUS_PARENT_HEADER_SCOPE)`;
- value 1: mô hình chọn đúng token `Quý 1/2025` nhưng sinh range có năm bắt đầu `2026`, nên cả ba mapping bị loại.

Không thêm quy tắc riêng cho record này. Đây là giới hạn suy luận còn lại của model 4B trên header kỳ dạng quý.

### 2.2. R000260

PDF trang 27 là bảng thuyết minh **Chi phí chờ phân bổ**, có hai cột `30/06/2026` và `01/01/2026`. Ảnh kiểm tra:

`logs/c2/audit_stage2_grounding_v1_4/pdf_pages/R000260_p27.png`.

OCR đã chứa hai ngày cần thiết; hình học đủ để phân biệt hai numeric columns. Trong `v1.4`, Stage 1 gán nhầm `BALANCE_SHEET`; Stage 2 lấy token ngoài cột hoặc nhóm token không đủ hỗ trợ canonical period. Đây là lỗi model/prompt selection, không phải thiếu OCR và không có bằng chứng cho thấy validator loại nhầm.

Ở `v1.9`, Stage 1 trả `NOTES`; cả hai value được ánh xạ đúng vào hai token ngày tương ứng và dòng đạt `COMPLETE` với đồng thuận `3/3` cho mỗi value.

### 2.3. R000275

PDF trang 5 là **Bảng cân đối kế toán**, có hai cột `30/09/2025` và `01/01/2025`. Ảnh kiểm tra:

`logs/c2/audit_stage2_grounding_v1_4/pdf_pages/R000275_p5.png`.

OCR và hình học nguồn đủ để phân biệt hai cột. Trong `v1.4`, ngoài lỗi chọn evidence/header, có một phản hồi chạm `num_predict=1024`, dừng do `length` và để lại JSON chưa hoàn chỉnh. Vì vậy ca này chứa cả lỗi model grounding và lỗi kỹ thuật output runaway.

Ở `v1.9`, Stage 1 tiếp tục trả `BALANCE_SHEET`; hai value được ánh xạ lần lượt tới `30/09/2025` và `01/01/2025`, đều đồng thuận `3/3`, dòng đạt `COMPLETE`.

## 3. Kiểm tra prompt Stage 2 và handoff Stage 1

Prompt `v1.4` đã render cho `R000113`, value 0 được lưu tại:

- `logs/c2/audit_stage2_grounding_v1_4/R000113_value0_rendered_prompt_v1_4.txt`;
- `logs/c2/audit_stage2_grounding_v1_4/R000113_value0_rendered_prompt_v1_4.metadata.json`.

Prompt này xác nhận `STAGE1_RESULT` chứa nguyên `evidence_token_ids`. Phản hồi Stage 2 sau đó sao chép các ID đó vào `child_header_token_ids`. Vì evidence dùng để phân loại loại báo cáo không đồng nghĩa temporal header của cột, đây là một đường rò tín hiệu nội bộ giữa hai nhiệm vụ, dù không phải rò Gold.

Từ `v1.9`, Stage 2 chỉ nhận ba thuộc tính Stage 1:

- `status`;
- `statement_type`;
- `reason_code`.

Stage 1 evidence IDs không còn được truyền sang model Stage 2. Mọi token header phải được chọn lại từ `source_evidence.ocr_lines`.

## 4. Các điều chỉnh development từ v1.5 đến v1.9

Các thay đổi là quy tắc tổng quát, không phải ngoại lệ theo `record_id`:

- chỉ giữ OCR nằm phía trên target row và sắp theo thứ tự đọc từ trên xuống;
- ưu tiên tiêu đề báo cáo rõ ràng khi phân loại Stage 1; cụm chung như “Báo cáo tài chính riêng/hợp nhất” không đủ để xác định statement type;
- bỏ Stage 1 evidence IDs khỏi Stage 2 handoff;
- sửa numeric-column windows để cột số đầu tiên không tràn sang vùng row label;
- không cho phép trích token không thực sự xuất hiện trong payload Stage 2;
- lọc các dòng có tín hiệu temporal thay vì cho phép mọi OCR line làm header;
- xác định `target_child_header_token_ids` từ dòng temporal gần nhất nằm phía trên và giao với đúng numeric column;
- ràng buộc structured output để child header chỉ chọn từ danh sách trên;
- hướng dẫn rõ chuyển `DD/MM/YYYY` sang ISO và suy range cho Q1–Q4;
- cấm kế thừa năm/ngày từ target column trước;
- dựng raw header text theo `(line_id, left)` để tránh đảo thứ tự token do sai khác nhỏ ở tọa độ `top`.

Validator nguồn không được nới lỏng. Mapping vẫn bị loại nếu canonical period không được các token đã trích hỗ trợ.

Tiến triển trên cùng ba record audit:

| Prompt | Valid samples | Invalid samples | Values mapped | Rows complete | Rows abstain |
|---|---:|---:|---:|---:|---:|
| v1.4 | 0/18 | 18/18 | 0/6 | 0/3 | 3/3 |
| v1.5 | 0/18 | 18/18 | 0/6 | 0/3 | 3/3 |
| v1.6 | 6/18 | 12/18 | 2/6 | 0/3 | 3/3 |
| v1.7 | 6/18 | 12/18 | 2/6 | 1/3 | 2/3 |
| v1.8 | 12/18 | 6/18 | 4/6 | 1/3 | 2/3 |
| v1.9 | 15/18 | 3/18 | 4/6 | 2/3 | 1/3 |

Run `v1.9` của ba record nằm tại:

`logs/c2/pilot_dev_3_grounding_v1_9_20261104/`.

## 5. Pilot tổng quát 10 development records

Để tránh chỉ báo cáo ba record đã dùng để sửa prompt, `v1.9` được chạy nguyên trạng trên 10 development records khác:

`R000230`, `R000137`, `R000161`, `R000271`, `R000224`, `R000302`, `R000225`, `R000141`, `R000303`, `R000165`.

Run hoàn chỉnh:

`logs/c2/pilot_dev_10_generalization_v1_9_rerun_20261104/`.

Một run trước đó bị tiến trình điều phối ngắt sau 3 Stage 1 records và 14 Stage 2 requests. Run dở được giữ nguyên tại `logs/c2/pilot_dev_10_generalization_v1_9_20261104/`, có manifest `INFERENCE_STARTED`, và không được dùng để tính kết quả.

### 5.1. Kết quả inference không dùng Gold

| Chỉ tiêu | Kết quả |
|---|---:|
| Records | 10 |
| Target values | 20 |
| Stage 1 `DETERMINED` | 10/10 |
| Rows `COMPLETE` | 3/10 |
| Rows `ABSTAIN` | 7/10 |
| Rows `FAILED` | 0 |
| Values `MAPPED` | 11/20 |
| Values `ABSTAIN` | 9/20 |
| Valid Stage 2 samples | 33/60 |
| Invalid Stage 2 samples | 27/60 |
| `UNANIMOUS` values | 8/20 |
| `MAJORITY` values | 3/20 |
| `DISPUTED` values | 9/20 |

Ba dòng `COMPLETE` là `R000137`, `R000165`, `R000271`. Bảy dòng còn lại `ABSTAIN`; không có lỗi transport hoặc lỗi JSON.

Toàn bộ 27 invalid samples là lỗi semantic `canonical period is not supported by cited source tokens`. Điều này cho thấy nút thắt còn lại là suy luận kỳ từ temporal expression, đặc biệt value/cột thứ hai, không còn là output truncation trong pilot này.

### 5.2. Runtime và giới hạn token

- runtime tổng: `541,20` giây;
- runtime trung bình: `54,12` giây/record;
- 70/70 Ollama requests kết thúc bằng `done_reason=stop`;
- không request nào chạm giới hạn output;
- `think=false` có hiệu lực, không có thinking content;
- Stage 2 prompt có 2.254–3.313 tokens trong 60 requests;
- Stage 2 output có 108–142 tokens;
- manifest ghi `INFERENCE_COMPLETE_BEFORE_REFERENCE_ACCESS`.

## 6. Diễn giải phương pháp

Các pilot chỉ đo khả năng tạo mapping **hợp lệ theo nguồn**, không đo mapping đúng theo Gold. `COMPLETE` nghĩa là mọi value có mapping vượt schema, grounding validator và vote 2/3; nó chưa chứng minh canonical period khớp nhãn độc lập.

Tương tự, `ABSTAIN` không nhất thiết là sai: đây là quyết định an toàn khi không đủ hai samples hợp lệ và đồng thuận. Do đó không được dùng tỷ lệ `COMPLETE` như temporal accuracy.

Kết quả tổng quát 3/10 cho thấy `v1.9` đã khắc phục lỗi hệ thống của `v1.4`, nhưng chưa tạo coverage đủ ổn định để khóa baseline. Không tăng số samples, không đổi model và không nới validator dựa trên kết quả này.

## 7. Kiểm soát rò rỉ và giới hạn audit

- Không chạy held-out inference.
- Runner chỉ mở hai input Qwen, prompt và config; manifest xác nhận không mở common input, reference labels, initial parser provenance hoặc SG-STR output.
- Ba record audit là development cases và được đối chiếu trực tiếp PDF để chẩn đoán implementation.
- Trong một thao tác tìm kiếm repository khi phát triển, kết quả tìm kiếm đã hiển thị các dòng reference thuộc ba development records. Các dòng này không được đưa vào prompt, inference hay validator; thay đổi được thiết kế từ PDF/source/log và áp dụng dưới dạng quy tắc tổng quát. Sự kiện này được ghi công khai để không mô tả sai mức độ blind của quá trình development.
- Chưa có Gold accuracy, false-correction rate hoặc so sánh SG-STR–C2.

## 8. Quyết định hiện tại

C2 `v1.9` đạt yêu cầu **development grounding audit**, nhưng chưa đạt điều kiện freeze. Trước khi mở held-out cần:

1. kiểm tra thêm các failure modes của value/cột thứ hai trên development mà không tạo quy tắc theo record;
2. quyết định chấp nhận coverage hiện tại như một baseline selective hay thực hiện thêm đúng một vòng prompt-development đã định trước;
3. chạy lại unit tests và khóa prompt/config/hash sau quyết định;
4. chỉ sau đó mới chạy held-out một lần và đánh giá bằng Gold độc lập.

## 9. Cập nhật trạng thái v1.12 — 05/11/2026

Tài liệu này mô tả lịch sử đến v1.9. Audit mới nhất và sửa lỗi v1.10–v1.12 nằm trong `C2_V1_12_CANDIDATE_AND_MAPPING_AUDIT.md`. Trạng thái khóa development của v1.12 sau đó đã được gỡ; C2 hiện là `DEVELOPMENT_REOPENED`. Held-out test vẫn chưa chạy và canonical prediction vẫn chưa được ghi.
