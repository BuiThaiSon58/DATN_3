# KẾ HOẠCH CÔNG VIỆC TIẾP THEO: GOLD ĐỘC LẬP, ĐỐI CHỨNG C2 VÀ ĐÁNH GIÁ LẠI PIPELINE

**Trạng thái:** Dự kiến sơ bộ, chưa phải thiết kế kiến trúc hoặc protocol thực nghiệm cuối cùng.  
**Ngày ghi nhận:** 29/10/2026.  
**Phạm vi:** Lưu kế hoạch công việc tương lai; chưa cho phép triển khai, chạy mô hình hoặc thay đổi các benchmark đã khóa.

## 1. Thứ tự ưu tiên đã chốt

Các công việc được thực hiện theo thứ tự sau:

1. **Ưu tiên 1 — Xây dựng Gold độc lập cho SG-STR:** hoàn thành trước 200–500 dòng `table_row` từ các báo cáo tài chính không được dùng để phát triển cơ chế SG-STR.
2. **Ưu tiên 2 — Thiết kế và triển khai đối chứng LLM lấy cảm hứng từ FINSTRUCT C2:** chỉ bắt đầu sau khi protocol và tập Gold độc lập đã được xác định.
3. **Ưu tiên 3 — Đánh giá lại pipeline từ RQ1 đến RQ2:** chạy SG-STR ở bước tiền xử lý corpus, tạo BM25 Top-100, sau đó so sánh BM25, Hard/Soft Extracted và Hard/Soft SG-STR.

Không đảo thứ tự ba giai đoạn này. Đặc biệt, không dùng output SG-STR hoặc C2 để lựa chọn, sửa hoặc suy ngược Gold độc lập.

## 2. Nhận xét chung về hướng đề xuất

Hướng mở rộng là hợp lý vì giải quyết ba hạn chế hiện tại:

- SG-STR mới được đánh giá chủ yếu trên các `table_row` thuộc frozen BM25 Top-30, nên chưa có bằng chứng đủ mạnh về khả năng khái quát sang tài liệu và bố cục mới.
- SG-STR hiện chạy sau khi candidate pool đã bị cắt ở Top-30, nên không thể đưa bằng chứng ở rank 31–100 vào kết quả cuối cùng.
- Hai baseline B1/B2 đều mang tính quy tắc hoặc tái dựng cấu trúc; một baseline LLM cùng bài toán đầu vào–đầu ra sẽ giúp kiểm chứng rõ hơn đóng góp của SG-STR.

Pipeline mở rộng phải được trình bày như một thực nghiệm mới. Nó không ghi đè hoặc thay đổi kết quả RQ1a, RQ1b, RQ1c và RQ2 trên frozen Top-30 hiện tại.

## 3. Giai đoạn 1 — Xây dựng 200–500 dòng Gold độc lập

### 3.1. Mục tiêu

Xây dựng một bộ đánh giá độc lập ở cấp dòng bảng và giá trị, dùng để đo khả năng khôi phục temporal provenance của SG-STR và đối chứng C2 trên các PDF chưa tham gia quá trình phát triển phương pháp.

Mốc đầu tiên là 200 dòng. Sau khi kiểm tra protocol và chi phí annotation, có thể mở rộng lên tối đa 500 dòng.

### 3.2. Điều kiện độc lập

- PDF phải khác các PDF đã được dùng để khảo sát lỗi, xây dựng quy tắc, điều chỉnh C7/C8 hoặc phát triển E1/E2 của SG-STR.
- Nên ưu tiên khác doanh nghiệp, kỳ báo cáo, đơn vị lập báo cáo hoặc kiểu bố cục; nếu có thể, chọn nhiều nguồn phát hành/PDF generator khác nhau.
- Chọn mẫu theo tài liệu và cấu trúc bảng trước khi chạy SG-STR/C2; không chọn ca dựa trên việc phương pháp sửa đúng hay sai.
- Tách dữ liệu theo PDF, không chia các dòng của cùng một PDF vào cả development và test.
- Nếu cần điều chỉnh prompt C2, phải dùng pilot/development PDFs riêng; không đọc nhãn của locked test để tối ưu prompt, threshold hoặc voting policy.

### 3.3. Thành phần mẫu

Tập dữ liệu cần bao phủ cả trường hợp vốn đúng, sai và không đủ bằng chứng nguồn. Việc phân tầng phải dựa trên annotation độc lập, không dựa trên output phương pháp.

Các nhóm cấu trúc nên có:

- Bảng cân đối hoặc báo cáo tình hình tài chính với kỳ `POINT_IN_TIME`.
- Báo cáo kết quả kinh doanh và lưu chuyển tiền tệ với kỳ `RANGE`.
- Bảng có header một tầng và nhiều tầng.
- Bảng có parent header lặp, merge cell, nhóm Quý/Lũy kế hoặc nhiều cột cùng endpoint.
- Bảng OCR rõ, OCR nhiễu và bảng có lỗi dấu phân nhóm số.
- Trường hợp parent-group coverage đầy đủ, thiếu một phần hoặc xung đột.
- Trường hợp nguồn đủ để xác định duy nhất và trường hợp thực sự mơ hồ cần `ABSTAIN`.

Không đặt trước tỷ lệ lỗi kỳ dựa trên SG-STR. Sau annotation có thể báo cáo phân bố tự nhiên hoặc lấy mẫu phân tầng bằng tiêu chí nguồn độc lập đã công bố trước.

### 3.4. Đơn vị annotation

Mỗi record tối thiểu cần lưu:

- `document_id`, `source_file`, trang và định vị bảng/dòng.
- `row_id` hoặc `chunk_id` độc lập của tập mới.
- `row_label`, `table_title`, đơn vị và loại báo cáo.
- Danh sách `value_index`, `raw_value` và thứ tự cột số.
- Header con, header cha, phạm vi hình học hoặc cấu trúc chi phối từng cột.
- Kỳ trích xuất ban đầu của từng giá trị.
- Gold period của từng giá trị: `POINT_IN_TIME`, `RANGE` hoặc `UNKNOWN/AMBIGUOUS`.
- Căn cứ PDF cho từng ánh xạ `value_index → source column → header path → canonical period`.
- Trạng thái `PDF_VERIFIED`, ghi chú lỗi OCR và mức độ chắc chắn.
- Người annotation, thời điểm, phiên bản protocol và lịch sử thay đổi.

Gold period phải được xác định từ PDF nguồn, không lấy từ query và không đọc output SG-STR/C2.

### 3.5. Kiểm tra chất lượng

- Kiểm tra uniqueness của record và value mapping.
- Kiểm tra số value trong candidate khớp số ánh xạ Gold hoặc ghi lý do ngoại lệ.
- Kiểm tra parent header không bị mở rộng ngoài phạm vi nguồn.
- Kiểm tra `POINT_IN_TIME` và `RANGE` có cùng endpoint vẫn là hai kỳ khác nhau.
- Thực hiện blind self-review hoặc second review cho một tỷ lệ mẫu đã định trước; ghi riêng agreement và adjudication.
- Khóa PDF list, annotation protocol, data split và SHA-256 trước khi mở đánh giá phương pháp.

### 3.6. Sản phẩm dự kiến

- Protocol annotation Gold độc lập.
- Worklist và Gold JSONL ở cấp value.
- Danh mục PDF cùng hashes.
- Manifest ghi counts, split, provenance và trạng thái freeze.
- Báo cáo phân bố bảng, loại kỳ, ca mơ hồ và kiểm tra chất lượng.

## 4. Giai đoạn 2 — Đối chứng LLM lấy cảm hứng từ FINSTRUCT C2

### 4.1. Cách gọi phương pháp

Tên làm việc nên là:

> **FINSTRUCT-inspired C2 temporal provenance baseline**

Không nên gọi là bản tái lập FINSTRUCT C2 nguyên bản. Paper FINSTRUCT dùng C2 để dự đoán chín trường cấu trúc, với Stage 1 dự đoán `section_title` từ 14 lớp và Stage 2 dự đoán tám trường còn lại. Cấu hình chính của paper dùng Qwen3-14B-AWQ, vLLM và GPU 16 GB. Kế hoạch hiện tại dùng Qwen3-4B 4-bit, Ollama, RTX 4060 8 GB và chỉ tập trung vào statement/temporal provenance, nên là một adaptation có phạm vi hẹp hơn.

Nguồn tham khảo chính: [FINSTRUCT: LLM-Based Logical Structure Recovery for Financial Filings](https://aclanthology.org/2026.emnlp-industry.104/), Ahmed và cộng sự, EMNLP Industry Track 2026.

### 4.2. Pipeline dự kiến

```text
PDF nguồn + table_row đã trích xuất
                |
                v
[1] Chuẩn bị ngữ cảnh nguồn độc lập
    - Định vị dòng bảng
    - Lấy row label và các raw values
    - Lấy table title, child headers, parent headers và geometry
                |
                v
[2] Stage 1 — Nhận diện section/statement context
    Qwen3-4B
    - Chọn từ closed label set đã công bố
    - Ví dụ: BALANCE_SHEET, INCOME_STATEMENT, CASH_FLOW_STATEMENT, NOTES
                |
                v
[3] Stage 2 — Khôi phục value–column–period mapping
    Qwen3-4B
    - Phân tích từng value_index
    - Gán source column và header path
    - Xuất canonical period hoặc ABSTAIN
    - Trả JSON theo schema cố định
                |
                v
[4] Chuẩn hóa và kiểm tra đầu ra
    - POINT_IN_TIME, RANGE hoặc UNKNOWN
    - Kiểm tra schema, số lượng value và uniqueness
    - Bỏ phiếu theo từng field/value
    - Tie, JSON lỗi hoặc mapping thiếu → ABSTAIN
                |
                v
[5] Đánh giá trên locked independent Gold
```

### 4.3. Cấu hình sơ bộ

- Model: Qwen3-4B 4-bit.
- Runtime: Ollama trên RTX 4060 8 GB.
- Không fine-tuning.
- Stage 1: zero-shot, `temperature=0`, deterministic decode nếu runtime hỗ trợ.
- Stage 2: zero-shot, `temperature=0.7`, ba samples cho mỗi record.
- Tổng hợp Stage 2 bằng plurality voting theo từng value/field.
- Agreement label: `UNANIMOUS`, `MAJORITY`, `DISPUTED`; đây là tín hiệu agreement, không được gọi là xác suất đã hiệu chỉnh.
- `DISPUTED`, tie hoặc output không hợp lệ phải được chuyển thành `ABSTAIN` theo policy được khóa trước.

Việc lấy ba mẫu và bỏ phiếu phù hợp với tinh thần C2 của FINSTRUCT. Tuy nhiên, schema rút gọn và model 4B cần được kiểm thử feasibility trên pilot tách biệt trước khi khóa cấu hình.

### 4.4. Công bằng khi so sánh với SG-STR

- Chạy C2 và SG-STR trên cùng record, cùng PDF và cùng Gold.
- Input context phải được tạo trước prediction và không đọc output SG-STR.
- Có thể dùng chung E1 localization để tạo phép so sánh **conditional on shared localization**; khi đó không tuyên bố so sánh end-to-end localization.
- Nên báo cáo thêm một audit riêng về tỷ lệ E1 thành công để thấy giới hạn của shared frontend.
- C2 không đọc kỳ trong query, Gold period hoặc SG-STR prediction.
- SG-STR không được điều chỉnh quy tắc sau khi xem lỗi C2 trên locked test, và ngược lại.
- Lưu raw prompt, model digest, Ollama version, quantization, seed/options, raw generations và normalized output.

### 4.5. Metric chính

- Value-level period accuracy trước và sau xử lý.
- Exact row-level mapping accuracy: chỉ đúng khi toàn bộ values được ánh xạ đúng.
- Số temporal mismatches được sửa đúng.
- Số candidate vốn đúng bị sửa sai.
- Số lỗi còn sai.
- Tỷ lệ `ABSTAIN/UNKNOWN`.
- Coverage–accuracy trade-off trên các prediction được phát hành.
- Agreement-stratified accuracy của C2.
- Runtime trên mỗi record, mỗi trang và mỗi PDF.

Cần báo cáo mẫu số rõ ràng: toàn bộ records, chỉ records có mismatch ban đầu, và chỉ records mà phương pháp phát hành prediction.

## 5. Giai đoạn 3 — Đánh giá lại pipeline từ RQ1 đến RQ2

### 5.1. Pipeline mục tiêu

```text
PDF → OCR → Chunking
→ tạo toàn bộ table_row và text
→ chạy SG-STR offline trên toàn bộ table_row corpus
→ lưu Extracted provenance và SG-STR provenance riêng
→ BM25 lấy Top-100 theo nội dung văn bản
→ Hard/Soft dùng provenance tương ứng
→ chọn Top-30 cuối cùng
→ đánh giá RQ1 và RQ2
```

SG-STR chỉ chạy khi thêm hoặc cập nhật PDF. BM25, Hard và Soft chạy theo query. `text` chunks không được SG-STR sửa; policy xử lý text phải giữ nguyên và được công bố.

### 5.2. Năm pipeline so sánh trên cùng BM25 Top-100

| Phương pháp | Metadata | Chọn kết quả cuối |
|---|---|---|
| BM25 | Không dùng provenance để rerank | Top-30 theo BM25 |
| Hard Extracted | Extracted provenance | Lọc Top-100, giữ tối đa 30 theo BM25 |
| Hard SG-STR | SG-STR provenance | Lọc Top-100, giữ tối đa 30 theo BM25 |
| Soft Extracted | Extracted provenance | Rerank Top-100, lấy 30 |
| Soft SG-STR | SG-STR provenance | Rerank Top-100, lấy 30 |

Hard không backfill bằng candidate không đạt điều kiện. Nếu sau lọc còn 18 candidate thì output là 18.

Với SG-STR `ABSTAIN`, policy mặc định sơ bộ là giữ Extracted provenance, tương tự thiết kế an toàn hiện tại. Policy này phải được khóa trước evaluation.

### 5.3. Kiểm soát yếu tố gây nhiễu

Chuyển từ Top-30 sang Top-100 đồng thời thay đổi candidate generation và vị trí áp dụng SG-STR. Vì vậy cần giữ các đối chứng sau:

- Frozen Top-30 cũ làm baseline lịch sử.
- Top-100 → BM25 Top-30 để xác nhận BM25 Top-30 không đổi.
- Top-100 → Hard/Soft Extracted để đo riêng tác động mở rộng pool và provenance ban đầu.
- Top-100 → Hard/Soft SG-STR để đo phần tăng thêm do correction.

Không được quy toàn bộ mức tăng từ pipeline Top-100 cho SG-STR.

Công thức Soft, normalization và matcher phải giống giữa Extracted và SG-STR. `lambda=0.5` hiện chỉ là giá trị dự kiến. Trước khi trở thành cấu hình cuối, cần hoặc:

- khóa a priori với lý do phương pháp rõ ràng; hoặc
- chọn trên development set độc lập rồi khóa trước test.

Không tối ưu lambda trên locked test Gold.

### 5.4. Bổ sung Gold cho pool mở rộng

- Candidate rank 31–100 chưa annotation không được coi là negative.
- Chỉ các support set đã xác minh mới được dùng để tính mức tăng sufficiency.
- Cần tạo worklist query–unit–candidate cho candidate mới có khả năng liên quan.
- Gold mở rộng phải được annotation độc lập với Hard/Soft/SG-STR outcome.
- Báo cáo riêng verified lower bound nếu chưa annotation toàn bộ pool.

### 5.5. Metric đánh giá

**RQ1:**

- Gold retention/survival.
- Hit@k, MRR, nDCG nếu phù hợp với Gold relevance hiện có.
- False exclusion của Hard và thay đổi thứ hạng của Soft.
- Pair impact của các chunk được SG-STR sửa.

**RQ2:**

- Macro và micro Evidence Unit Coverage@k.
- Query Sufficiency Rate@k.
- First Sufficient Rank.
- Newly sufficient và lost sufficient queries.
- Pool Sufficiency@30 của candidate pool mới.

**SG-STR/C2:**

- Value-level và row-level temporal accuracy.
- Correct correction, false correction, remaining error và abstention.
- Runtime và failure modes.

## 6. Các quyết định còn mở

Trước khi triển khai cần chốt:

1. Danh sách PDF độc lập và tiêu chí loại trừ tài liệu từng dùng để phát triển SG-STR.
2. Mốc test chính là 200 hay 500 dòng; tỷ lệ pilot/dev/test theo PDF.
3. Có dùng shared E1 hay đánh giá thêm localization end-to-end cho C2.
4. Closed section label set của Stage 1.
5. JSON schema chính xác ở cấp value và canonical period.
6. Voting, tie và invalid-output policy của C2.
7. `ABSTAIN` fallback policy của SG-STR/C2.
8. Cách chọn hoặc khóa `lambda` của Soft.
9. Phạm vi annotation candidate rank 31–100.
10. Tiêu chí pass/fail để mở từng milestone.

## 7. Milestone và điều kiện chuyển bước

### Milestone A — Independent Gold ready

- Protocol được khóa.
- PDF list và split được khóa theo document.
- Ít nhất 200 dòng đã annotation và kiểm tra.
- Không dùng output phương pháp trong annotation.
- Manifest và hashes đầy đủ.

Chỉ khi Milestone A đạt mới chuyển sang C2.

### Milestone B — C2 design frozen

- Prompt/schema/config được hoàn thiện trên pilot/dev riêng.
- Inference không đọc Gold hoặc SG-STR output.
- Unit tests cho JSON, voting, tie và abstain đạt.
- Model/runtime hashes và raw-output logging đầy đủ.

Chỉ khi Milestone B đạt mới chạy locked-test comparison.

### Milestone C — Independent SG-STR vs C2 evaluation

- Cùng input records và cùng Gold.
- Báo cáo đầy đủ correct/false correction, accuracy, abstention và runtime.
- Không tuning sau khi mở locked test.

### Milestone D — Full Top-100 pipeline evaluation

- SG-STR full-corpus inference đã khóa.
- Top-100 prefix/retrieval integrity đạt.
- Gold mở rộng đủ cho metric được công bố.
- RQ1/RQ2 được chạy lại dưới version mới, không ghi đè kết quả Top-30 cũ.

## 8. Kết luận kế hoạch

Hướng nghiên cứu được giữ theo ba bước độc lập: trước hết chứng minh SG-STR trên Gold ngoài tập phát triển; tiếp theo xây dựng một LLM baseline thích hợp với cùng bài toán; cuối cùng mới đưa SG-STR lên trước bước chọn Top-K và đánh giá lại toàn pipeline. Cách sắp xếp này giúp tránh thay đổi nhiều thành phần cùng lúc, giảm rò rỉ Gold và cho phép tách đóng góp của temporal correction khỏi tác động của việc mở rộng candidate pool.
