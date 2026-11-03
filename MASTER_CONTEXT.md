# MASTER_CONTEXT.md

**Project:** Đồ án tốt nghiệp  
**Current priority version:** Nâng cao độ tin cậy và độ đầy đủ của bằng chứng trong hỏi–đáp báo cáo tài chính PDF tiếng Việt
**Version:** 1.3
**Last updated:** 2026-11-02

---

## 1. Phiên bản đề tài hiện tại

### Tiếng Việt

**Nghiên cứu nâng cao độ tin cậy và độ đầy đủ của bằng chứng trong hỏi–đáp báo cáo tài chính PDF tiếng Việt.**

### Tiếng Anh

**A Study on Improving Evidence Reliability and Sufficiency in Vietnamese Financial Report PDF Question Answering.**

> Multi-Agent/LangGraph không phải contribution chính. Nếu có sử dụng agent thì chỉ xem như implementation/orchestration.

---

## 2. Pipeline nghiên cứu tổng thể

```text
Financial Report PDF
        ↓
OCR / Document Parsing
        ↓
Provenance Extraction
        ↓
Provenance Normalization
        ↓
Source-Grounded Selective Temporal Reconciliation
        ↓
Provenance Metadata
        ↓
Evidence Retrieval / Candidate Generation
        ↓
RQ1: Provenance-aware Evidence Ranking
        ↓
RQ2: Evidence Sufficiency Evaluation
        ↓
Optional: Downstream QA / grounded answer generation
```

---

## 3. Bài toán nghiên cứu

Báo cáo tài chính có nhiều đoạn hoặc bảng tương tự nhau về mặt nội dung nhưng khác:

- công ty;
- kỳ của báo cáo;
- kỳ thực sự của fact/evidence;
- hợp nhất / riêng;
- loại báo cáo;
- bảng / dòng / cột;
- trang;
- kỳ so sánh.

Do đó content retrieval có thể tìm được chunk đúng chủ đề nhưng sai provenance.

Khóa luận nghiên cứu bốn vấn đề liên tiếp:

1. provenance chính xác có giúp ranking evidence tốt hơn hay không;
2. hiệu quả đó thay đổi thế nào khi candidate provenance được tự động trích xuất và có lỗi;
3. temporal provenance sai có thể được hiệu chỉnh có chọn lọc từ PDF nguồn mà không làm tăng sửa sai hay không;
4. ranking tốt hơn có dẫn đến một tập evidence đủ để hỗ trợ toàn bộ câu trả lời hay không.

Provenance là tín hiệu bổ sung cho content retrieval/ranking, không thay thế content relevance.

---

## 4. RQ1 — Provenance-aware Evidence Ranking

### RQ1a — Gold / Accurate Provenance

**Câu hỏi nghiên cứu:**

Khi Candidate Provenance là human-verified Gold provenance, việc sử dụng provenance thông qua Same-Information Hard Filtering hoặc Soft Provenance Reranking ảnh hưởng thế nào đến chất lượng ranking so với BM25 baseline?

Controlled experiment:

```text
same queries
same frozen BM25 Top-30
same Gold relevance
same required_fields
same matcher

→ BM25 baseline
→ Hard + Gold Candidate Provenance
→ Soft + Gold Candidate Provenance
```

### RQ1b — Extracted / Imperfect Provenance

**Câu hỏi nghiên cứu:**

Khi Candidate Provenance được tự động trích xuất từ PDF/document parsing và có thể thiếu hoặc sai, Hard Filtering và Soft Provenance Reranking suy giảm thế nào so với điều kiện Gold provenance, và phương pháp nào robust hơn trước extraction errors?

Controlled experiment:

```text
same queries
same frozen BM25 Top-30
same Gold relevance
same required_fields
same matcher
same Soft lambda / weights

RQ1a:
Candidate Provenance = Gold

RQ1b:
Candidate Provenance = Extracted
```

Không reretrieve candidate pool giữa RQ1a và RQ1b.

RQ1b hiện tại **không phải confidence-aware reranking experiment**.

Confidence chưa tham gia current Soft scoring.

### RQ1c — Source-Grounded Selective Temporal Reconciliation

**Câu hỏi nghiên cứu:**

Liệu một cơ chế đối chiếu temporal provenance dựa trên PDF nguồn, chỉ hiệu chỉnh khi ánh xạ giá trị–cột–tiêu đề–kỳ đầy đủ và vượt qua các kiểm tra an toàn, có thể khôi phục bằng chứng bị loại hoặc xếp hạng chưa phù hợp so với việc dùng trực tiếp Extracted provenance hay không?

RQ1c giữ nguyên frozen BM25 Top-30, Gold relevance, matcher và công thức Hard/Soft. Chỉ provenance của candidate được thay bằng kết quả SG-STR ở bước đánh giá downstream; Gold không được dùng để suy kỳ trong inference.

---

## 5. Same-Information Principle

Hard và Soft phải nhận cùng provenance information cho cùng query.

Ví dụ:

```text
required_fields(q) =
company
reporting_period
scope
statement_type
```

thì Hard và Soft đều chỉ sử dụng bốn field đó.

`required_fields` là Gold query semantics được freeze trước ranking.

Runtime không được:

- tự suy lại required fields từ query text;
- cho Soft nhiều provenance field hơn Hard;
- thay required fields dựa trên ranking result.

Các query khác nhau có thể có `required_fields` khác nhau nếu semantics khác nhau.

---

## 6. Provenance Schema

Schema chuẩn hiện tại:

```text
company
reporting_period
evidence_periods
scope
statement_type
```

### 6.1 reporting_period

Xác định kỳ của tài liệu hoặc báo cáo nguồn.

Ví dụ:

```text
2025-Q1
2026-Q2
```

### 6.2 evidence_periods

Xác định temporal identity thực sự của fact/evidence được biểu đạt.

Ví dụ:

```text
POINT_IN_TIME 2025-03-31
RANGE 2025-Q1
RANGE 2026-H1
```

Nguyên tắc:

```text
reporting_period ≠ evidence_periods
```

và:

```text
POINT_IN_TIME ≠ RANGE
```

Hai temporal type không được coi equivalent chỉ vì POINT date bằng RANGE end date.

Matcher hiện dùng typed exact keys, không dùng endpoint equivalence hoặc interval overlap.

---

## 7. Khi nào evidence_periods là required?

`evidence_periods` được đưa vào `required_fields` khi temporal identity là một phần của fact cần trả lời.

Ví dụ:

```text
"số dư tại 30/06/2026"
→ POINT_IN_TIME required

"doanh thu trong Q2/2026"
→ RANGE required

"thay đổi từ 31/12/2025 đến 30/06/2026"
→ các temporal evidence tương ứng required
```

Nếu thời gian chỉ dùng để xác định đúng report chứa một non-temporal policy narrative:

```text
"Theo BCTC Q1/2025, chính sách hàng tồn kho là gì?"
```

thì:

```text
reporting_period = Q1/2025
evidence_periods = []
```

và `evidence_periods` không nằm trong `required_fields`.

Không dùng rule:

```text
statement_type = NOTES
→ evidence_periods = []
```

`statement_type` không quyết định temporal semantics.

---

## 8. Gold Provenance vs Extracted Provenance

### Gold Candidate Provenance

Gold Candidate Provenance:

- human-verified;
- là ground truth cho RQ1a;
- intrinsic to the chunk;
- không phụ thuộc query đang xét;
- annotate một lần theo unique `chunk_id`.

Không thay Candidate Gold Provenance để làm candidate match một query cụ thể.

### Extracted Candidate Provenance

Extracted Candidate Provenance được tạo từ machine-generated fields của document parsing pipeline.

Current sources:

```text
company
← document_metadata

reporting_period
← document_metadata / reporting_period_detail

scope
← document_metadata

evidence_periods
← context.evidence_periods

statement_type
← context.statement_type
```

Extracted Provenance:

- có thể thiếu hoặc sai;
- không fallback sang Gold;
- không được sửa thủ công bằng Gold để cải thiện RQ1b;
- giữ extraction error để đo degradation/robustness.

Ví dụ:

```text
Gold:
statement_type = REVIEW_REPORT
evidence_periods = POINT + RANGE

Extracted:
statement_type = INCOME_STATEMENT
evidence_periods = POINT only
```

Đây là extraction error.

Không giảm nhẹ Gold query requirement để làm Extracted Provenance pass.

---

## 9. Candidate Retrieval

Current controlled RQ1 benchmark sử dụng:

```text
BM25
→ Top-30 candidate pool
→ freeze
→ BM25 / Hard / Soft
```

Current Top-N:

```text
TOP_N = 30
```

Dense/Hybrid retrieval không phải first-stage retriever active của current RQ1 benchmark.

Frozen pool được chia sẻ cho:

```text
BM25 baseline
Hard Gold
Soft Gold
Hard Extracted
Soft Extracted
```

---

## 10. Retrieval Invalidation Rule

Nếu chỉ thay:

```text
gold_query_provenance
required_fields
annotation_note
annotator
```

mà không đổi query text, corpus hoặc retriever:

```text
→ không cần BM25 retrieval lại
```

Nếu thay:

```text
query text
corpus/searchable content
tokenizer
BM25/retrieval configuration
```

thì candidate retrieval có thể thay đổi và phải tạo candidate pool version tương ứng.

Không re-pin một pool được sinh từ query text cũ rồi coi đó là retrieval result của query text mới.

Metadata snapshot stale trong pool có thể được sync nếu candidate ranking thực tế đã được retrieve bằng query text đúng.

Metadata-only repair không làm thay:

```text
candidate IDs
BM25 score
BM25 rank
Top-30 membership
```

nhưng file hash/lock phải được regenerate.

---

## 11. Hard Provenance Filtering

Hard Filtering dùng strict constraints trên các field trong `required_fields`.

```text
all required field matches = 1
→ keep

otherwise
→ filter
```

Current behavior:

- giữ BM25 relative order giữa các candidate còn lại;
- không fallback;
- candidate fail Hard không nằm trong final Hard ranking;
- typed exact temporal matching;
- candidate có extra evidence periods không bị phạt nếu cover đủ required periods.

Rủi ro:

Nếu Extracted Candidate Provenance thiếu hoặc sai một required field, relevant candidate có thể bị loại hoàn toàn.

---

## 12. Soft Provenance Reranking

Current Soft không dùng confidence.

Trong frozen Top-30:

```text
B_i = min-max normalized BM25 score
```

Provenance score:

```text
P_i =
weighted average of field match scores
over required_fields only
```

Current field weights:

```text
company          = 1.0
reporting_period = 1.0
evidence_periods = 1.0
scope            = 1.0
statement_type   = 1.0
```

Current final score:

```text
S_i = (1 - λ) B_i + λ P_i
```

Current:

```text
λ = 0.5
```

Soft giữ toàn bộ candidate và rerank theo final score.

Tie-breaking:

```text
final_score descending
→ raw BM25 score descending
→ original rank ascending
→ chunk_id
```

Provenance compatibility không đồng nghĩa content relevance.

Một candidate có thể có provenance score hoàn hảo nhưng vẫn sai topic.

---

## 13. Candidate Provenance vs Query-specific Relevance

Hai loại annotation phải được tách.

### Candidate provenance

```text
chunk_id
→ Gold Candidate Provenance
```

Là intrinsic property của chunk.

Có thể reuse giữa các query hoặc benchmark version nếu:

- `chunk_id` giống;
- source/content identity không đổi.

### Relevance

```text
(query_id, chunk_id)
→ relevance
```

Là query-specific.

Không coi relevance là intrinsic property của chunk.

Khi query semantics thay đổi, relevance của retained candidates cũng phải được review.

Không reuse relevance chỉ vì `query_id` và `chunk_id` giống version trước.

`appears_in_queries` chỉ là audit metadata.

Frozen candidate pool là authoritative query ↔ candidate mapping.

---

## 14. RQ1c — Source-Grounded Selective Temporal Provenance Reconciliation

**Trạng thái:** Đã triển khai và đánh giá trên frozen benchmark hiện tại; chưa kiểm chứng trên tập PDF độc lập.

**Vai trò:** Đóng góp phương pháp phát triển từ các lỗi temporal provenance quan sát trong RQ1b.

### 14.1. Bối cảnh và động cơ

RQ1a và RQ1b cho thấy provenance ảnh hưởng trực tiếp đến lọc và xếp hạng bằng chứng. Trên frozen benchmark, Hard Extracted loại 48/97 Gold query–candidate pairs; toàn bộ 48 pairs có mismatch ở `evidence_periods`, và 9 pairs đồng thời mismatch ở `statement_type`.

Các sai khác temporal provenance có thể đến từ mất tiêu đề nhiều tầng, gán sai vai trò POINT/RANGE, thiếu duration semantics hoặc mở rộng sai phạm vi của tiêu đề cha. Vì vậy RQ1c đối chiếu candidate với dòng và cấu trúc bảng trong PDF nguồn trước khi quyết định có hiệu chỉnh hay không.

### 14.2. Câu hỏi nghiên cứu

> **RQ1c:** Liệu một cơ chế đối chiếu và hiệu chỉnh temporal provenance dựa trên ngữ cảnh nguồn, có khả năng phân biệt thông tin được xác minh, không đầy đủ và xung đột, có thể hạn chế việc loại bỏ hoặc xếp hạng không phù hợp các bằng chứng liên quan so với việc sử dụng trực tiếp Extracted provenance hay không?

### 14.3. Mục tiêu và phạm vi

SG-STR xử lý temporal provenance của `table_row` candidates nhằm:

1. Phát hiện các trường hợp `evidence_periods` thiếu, không đầy đủ hoặc có dấu hiệu không nhất quán.
2. Khai thác ngữ cảnh cấu trúc còn lưu trong candidate/chunk để đối chiếu thông tin kỳ số liệu.
3. Xác minh hoặc hiệu chỉnh provenance khi có đủ căn cứ nguồn.
4. Giữ trạng thái chưa xác định khi thông tin không đủ, tránh tự động suy diễn kỳ không có bằng chứng hỗ trợ.
5. Đánh giá tác động ở cấp candidate, query–candidate pair và evidence ranking.

Các `text` candidates nằm ngoài phạm vi hiệu chỉnh của prototype và nhận `SKIP`.

### 14.4. Phương pháp đã triển khai

**Tên:** Source-Grounded Selective Temporal Reconciliation (SG-STR).

SG-STR được đặt giữa bước trích xuất provenance và bước Hard/Soft ranking.

#### 14.4.1. Đầu vào

- Original Extracted Candidate Provenance tại bước quyết định cuối.
- Các trường candidate được phép từ frozen BM25 pool.
- Ngữ cảnh cấu trúc và vị trí nguồn:
  - `context.table_title`
  - `context.column_headers`
  - `context.row_label`
  - `context.values[*].period`
  - `context.values[*].period_label`
  - `header_groups` và `composite_headers` khi có;
  - `source_file`, `source_location` và PDF gốc.

Inference không dùng query text, query periods, Gold provenance hoặc Gold relevance để suy kỳ.

#### 14.4.2. Quy trình

1. **Định vị dòng số liệu gốc:** so candidate với các dòng OCR bằng bbox, nhãn dòng, dãy giá trị có thứ tự và tiêu đề bảng; chỉ nhận khi score, các ngưỡng thành phần và margin đủ mạnh.
2. **Khôi phục kỳ từ cấu trúc bảng:** liên kết từng giá trị với cột số, tiêu đề con và tiêu đề cha để tạo ánh xạ `value_index → source value → numeric column → raw temporal header → canonical period`.
3. **Kiểm tra phạm vi tiêu đề cha:** không mở rộng parent header sang các cột ngoài vùng hình học/cấu trúc được xác minh; thiếu bao phủ đầy đủ thì `ABSTAIN(INCOMPLETE_PARENT_GROUP_COVERAGE)`.
4. **Kiểm tra xung đột kỳ thời gian:** không cho một parent thiếu bằng chứng ghi đè temporal semantics rõ của child; xung đột không phân giải được thì `ABSTAIN`.
5. **Quyết định có chọn lọc:** so source-derived periods với Extracted periods ở bước cuối và phát hành `SKIP`, `KEEP_VERIFIED`, `RECONCILE` hoặc `ABSTAIN`.

`SKIP` và `ABSTAIN` giữ nguyên Extracted periods. `RECONCILE` chỉ được phát hành khi ánh xạ nguồn đầy đủ, duy nhất và vượt qua các kiểm tra an toàn.

Hai baseline dùng cùng khâu định vị nguồn đã làm sạch, nên so sánh B1/B2 là conditional comparison:

- **OCR và quy tắc thời gian:** nhận biểu thức thời gian trực tiếp từ OCR gần từng cột.
- **Tái dựng cấu trúc bảng:** tái dựng column clusters và đường tiêu đề cha–con từ hình học OCR.

#### 14.4.3. Đầu ra

- Reconciled provenance theo `chunk_id`.
- Quyết định và reason code.
- Ánh xạ cấp giá trị cùng bbox/cột/header evidence có thể truy vết.
- Kết quả Hard/Soft dùng SG-STR provenance.
- Manifest, hashes và báo cáo tổng hợp tại `data/output/rq1/rq1c/`.

### 14.5. Nguyên tắc kiểm soát thực nghiệm

RQ1c kế thừa thiết kế benchmark của RQ1a/RQ1b:

- Không thay đổi frozen BM25 Top-30.
- Không thay đổi nội dung chunk, `chunk_id` hoặc BM25 score.
- Không sửa Gold relevance hay Gold candidate provenance.
- Không sử dụng Gold provenance để tạo giá trị hiệu chỉnh trong quá trình suy luận.
- Không sử dụng kỳ mà câu hỏi yêu cầu để tự động gán kỳ cho candidate.
- Lưu Reconciled provenance thành artifact riêng có version.
- Gold chỉ được mở sau khi inference đã ghi, hash và vượt qua integrity gate.
- Phân biệt dữ liệu phát triển phương pháp và dữ liệu kiểm chứng.

Phương pháp tập trung cải thiện chất lượng provenance của những candidate đã được truy hồi, không giải quyết vấn đề Gold evidence nằm ngoài Top-30.

### 14.6. Kết quả đã xác minh trên frozen benchmark

#### 14.6.1. Đánh giá cấp provenance

Benchmark có 841 unique candidates, gồm 345 `table_row` và 496 `text`; 92/345 table rows có Extracted period set sai theo Gold.

| Phương pháp | Sửa đúng / 92 | Sửa sai candidate vốn đúng | Correct sau xử lý / 345 |
|---|---:|---:|---:|
| OCR và quy tắc thời gian | 1 | 0 | 254 |
| Tái dựng cấu trúc bảng | 19 | 0 | 272 |
| SG-STR | 37 | 0 | 290 |

SG-STR final phát hành 496 `SKIP`, 160 `KEEP_VERIFIED`, 37 `RECONCILE` và 148 `ABSTAIN`. Phiên bản trước hai kiểm tra an toàn có 41 reconciliations, gồm 37 sửa đúng và 4 sửa sai; hai kiểm tra chuyển bốn ca sai sang `ABSTAIN` mà không mất ca sửa đúng.

#### 14.6.2. Đánh giá cấp ranking

Trên 65 candidate-answerable queries, Hard MRR tăng từ 0,606923 với Extracted provenance lên 0,706923 với SG-STR; Soft MRR tăng từ 0,714640 lên 0,719256. Hard Gold-pair survival tăng từ 49/97 lên 59/97.

Ba mươi bảy corrected chunks xuất hiện trong 80 query–candidate pairs thuộc 30 queries; 37 pairs đổi temporal compatibility, 19 chuyển `FILTERED_TO_KEPT`, gồm 10 Gold pairs và 9 non-Gold pairs. Không có `KEPT_TO_FILTERED`.

Các kết quả này là `OBSERVED` trên benchmark hiện tại, không phải bằng chứng về khả năng khái quát trên PDF mới.

### 14.7. Mối liên hệ với RQ2

RQ1c nghiên cứu việc xử lý temporal provenance không hoàn chỉnh và tác động đến evidence ranking.

RQ2 tiếp tục đánh giá liệu các tập bằng chứng Top-k từ BM25, Hard/Soft Extracted và Hard/Soft Reconciled có đủ hỗ trợ toàn bộ required evidence units của câu hỏi hay không.

RQ2 sử dụng cùng Gold support sets để so sánh khách quan, không giả định phương pháp đề xuất sẽ có Sufficiency@k cao hơn.

### 14.8. Đóng góp và giới hạn khẳng định

RQ1c đóng góp một phương pháp đối chiếu temporal provenance ở cấp bằng chứng tài chính dựa trên nguồn có thể truy vết, kết hợp cơ chế ra quyết định có chọn lọc khi thông tin không đầy đủ hoặc không nhất quán.

Giá trị khoa học cần được chứng minh thông qua:

1. Khả năng hiệu chỉnh provenance có căn cứ và bảo toàn candidate vốn đúng trên benchmark hiện tại.
2. Tác động cấp candidate, pair và ranking được đo trên cùng frozen candidate pool.
3. Quyền `ABSTAIN` và hai kiểm tra an toàn tách safety khỏi riêng metric ranking.

**Giới hạn:** chưa có PDF/query holdout độc lập; Gold chưa có nhãn `value_index → column → period`. Vì vậy chưa thể khẳng định precision, coverage, ranking gain hoặc tính mới so với toàn bộ công trình liên quan trên nguồn mới.

### 14.9. Công việc tiếp theo

1. Xây dựng tập PDF độc lập có doanh nghiệp, kỳ và layout mới; chia theo tài liệu, không chia ngẫu nhiên theo chunk.
2. Chỉ tối ưu trọng số định vị, Soft lambda/trọng số trường và decision thresholds trên development/validation; khóa trước khi mở test độc lập.
3. Bổ sung Gold alignment cấp giá trị nếu cần đánh giá correctness của từng ánh xạ.
4. Đưa các ranking đã chốt vào RQ2 khi Gold support annotations hoàn thành.

---

## 15. RQ2 — Evidence Sufficiency Evaluation

RQ2 nằm downstream của RQ1 và trả lời câu hỏi: 
**liệu một phương pháp ranking có đưa vào Top-k một tập evidence đủ để hỗ trợ toàn bộ thông tin cần thiết cho câu trả lời hay không**.
Khác với RQ1 đánh giá relevance của từng chunk, RQ2 đánh giá **evidence ở set level**, vì một chunk relevant có thể chỉ chứa một phần thông tin cần thiết.
Quy trình RQ2 được mô hình hóa thành: `query → required evidence units → unit support → ranked Top-k → Coverage@k → Sufficiency@k`.
Trước tiên, mỗi canonical query được human phân tích để xác định **required_evidence_units**, tức các fact hoặc substantive assertions bắt buộc phải có để trả lời query đầy đủ.
Các evidence units mô tả **query cần biết những gì**, không mô tả chunk nào cung cấp thông tin đó.
Với calculation query như `DIFFERENCE`, `PERCENT_CHANGE` hoặc `RATIO`, các operands là evidence units; kết quả tính toán cuối cùng không phải evidence unit riêng.
Với enumeration hoặc narrative query, units được tách theo substantive information dimensions chứ không theo số câu hoặc số clause.
Nếu semantics của query không đủ để xác định duy nhất required information ngay cả sau khi kiểm tra source/PDF, query được exclude khỏi RQ2 nhưng vẫn được giữ trong RQ1.
Current frozen population gồm **87 RQ1 queries, 81 RQ2-eligible queries, 6 exclusions và 155 required evidence units**, trong đó có 117 `NUMERIC_FACT` và 38 `NARRATIVE_ASSERTION`.
Sau khi query requirements được freeze, bước tiếp theo là annotate `unit_support` để xác định candidate chunk nào thực sự cung cấp evidence cho từng `(query_id, unit_id)`.
Support annotation chỉ sử dụng **frozen BM25 Top-30 candidate pool** của từng query; không reretrieve, không thêm passage ngoài pool và không dùng PDF như một evidence candidate mới.
PDF hoặc page image chỉ được dùng để hiểu layout, kiểm tra OCR hoặc adjudicate ambiguity; nếu thông tin chỉ tồn tại trong PDF nhưng không được candidate representation giữ lại thì candidate đó không được coi là support.
RQ2 tách **sự thật tại nguồn** (`SOURCE_VERIFIED`) khỏi **độ đầy đủ của biểu diễn** (`REPRESENTATION_FULL`). PDF xác nhận một dòng/giá trị đúng không làm candidate thành `FULL` nếu candidate thiếu kỳ, liên kết cột hoặc ngữ nghĩa thiết yếu; trường hợp đó giữ `PARTIAL` ở Gold support của frozen representation.
Khi so sánh phương pháp, Gold support không thay đổi theo phương pháp. Temporal source eligibility phải được tạo bằng một lượt rà độc lập trên toàn bộ cặp `PARTIAL`, chỉ dùng candidate, query-unit requirement và PDF; không dùng output hoặc mức thành công của bất kỳ phương pháp nào để chọn ca. Không dùng Gold/query period để gán ngược trong inference.
Lượt rà method-isolated ngày 28/10/2026 hiện bao phủ 146/146 cặp `PARTIAL`, ghi 19 cặp có ánh xạ temporal nguồn duy nhất và 127 cặp không chỉ thiếu temporal mapping. Q017/U1/C21 thuộc nhóm thứ hai vì cần suy ra tổng từ ba thành phần; Q026/U1–U2/C27 cũng thuộc nhóm thứ hai vì cần đẳng thức kế toán mã 440→280. Các unit này có thể được phê duyệt `DERIVED_SUPPORT` nhưng không trở thành temporal source-eligible. Q077/U1/C23 thuộc nhóm thứ nhất: PDF xác nhận duy nhất giá trị ở cột thứ nhất là Q2/2025. Đây là draft cần kiểm tra độc lập lần hai vì người adjudicate đã từng tiếp xúc với kết quả phương pháp; chưa phải Gold source eligibility đã freeze và chưa được dùng để tính metric chính thức.
Canonical support được biểu diễn dưới dạng `support_sets`, ví dụ `[["A"], ["B","C"]]`, trong đó các alternative sets là **OR** và các chunks trong cùng một set là **AND**.
Mỗi support set phải là **minimal**: nếu chunk `A` một mình đã đủ thì không lưu `[A,B]`; nếu chỉ `B+C` cùng nhau mới đủ thì `[B,C]` là một valid joint support set.
Đối với `NUMERIC_FACT`, support phải đủ để xác định metric/row identity, numerical value, relevant date hoặc period, value-to-column association và unit/scale khi cần; entity, scope hoặc financial role cũng phải đúng nếu chúng cần thiết để phân biệt fact.
Đối với `NARRATIVE_ASSERTION`, candidate không cần giống nguyên văn nhưng phải truyền đạt đầy đủ substantive meaning của required assertion.
RQ1 relevance không được tự động chuyển thành RQ2 support; `resolution_basis`, BM25 rank, provenance score và Hard/Soft result cũng không được dùng để quyết định support.
Support annotation nên được thực hiện theo blinded worklist gồm query, frozen required units và candidate content, đồng thời ẩn rank, score, method outcome và RQ1 relevance để tránh leakage.
Nếu một required unit đã được xác định rõ nhưng không có candidate nào hoặc tổ hợp candidate nào trong Top-30 đủ support thì `support_sets = []`.
Sau khi toàn bộ **155 unit-support records** được annotate, human-review và freeze, RQ2 mới xác định query nào là `POOL_SUFFICIENT`, tức mọi required unit của query đều có ít nhất một valid support set trong frozen pool.
Một evidence unit được xem là covered tại cutoff `k` nếu tồn tại ít nhất một support set của unit nằm hoàn toàn trong `TopK` của ranking method.
`Coverage@k(q)` là tỷ lệ required evidence units của query được Top-k cover, còn `Sufficiency@k(q) = 1` chỉ khi tất cả required units đều được cover.
RQ2 dự kiến sử dụng `k=5` làm cutoff chính và `k=10` làm sensitivity analysis, nhưng cấu hình evaluation phải được freeze trước khi xem kết quả.
Kết quả nên được báo cáo trên cả **81 RQ2-eligible queries** để phản ánh end-to-end behavior và trên **POOL_SUFFICIENT subset** để tách candidate-generation failure khỏi ranking failure.
Primary comparison của RQ2 là **BM25 vs Soft Extracted**; secondary comparison là **Soft Extracted vs Hard Extracted**, còn Soft Gold chỉ đóng vai trò optional diagnostic/upper-bound.
Nếu Hard Filtering trả về ít hơn `k` candidates thì không backfill các candidate đã bị loại, nhằm giữ RQ2 nhất quán với actual Hard ranking behavior.
Toàn bộ required units và support Gold phải được freeze trước khi chạy Coverage/Sufficiency; không được sửa Gold dựa trên method winner, metric value hoặc statistical significance.
Current state của RQ2 là: **query requirements và exclusions đã frozen; unit-support mapping chưa hoàn tất; pool sufficiency chưa được tính; RQ2 evaluation chưa được chạy**.

## 16. Financial PDF / OCR / Table Rules

Có thể gặp:

- native PDF;
- scanned PDF;
- bảng dọc;
- bảng ngang;
- bảng nhiều cột;
- continuation table;
- header lặp;
- thuyết minh;
- bảng cân đối;
- KQKD;
- lưu chuyển tiền tệ.

Một financial value phải được hiểu theo:

```text
row identity + column identity + cell value
```

Không lấy số mà làm mất row/column context.

Ví dụ:

```text
Các khoản phải thu ngắn hạn
| 30/06/2025: 641.540.446.977
| 01/01/2025: 382.019.681.921
```

Với scan ngang:

- phát hiện orientation;
- rotate khi cần;
- không tin raw OCR order nếu layout bị phá.

---

## 17. Query Dataset Rules

Query cần:

- intended document rõ;
- evidence tồn tại;
- xác định được Gold evidence/relevance;
- không mơ hồ không cần thiết;
- không yêu cầu thông tin ngoài document;
- company/reporting_period/scope nhất quán;
- đủ operands nếu là calculation query.

Workflow:

```text
proposal generation
→ query filtering / selection
→ schema normalization
→ evidence annotation
→ retrieval benchmark freeze
```

Nếu các query batch khác schema:

```text
normalize schema trước khi annotate
```

Query provenance và Candidate Provenance có vai trò khác nhau:

```text
Query Provenance:
what source/context does the query require?

Candidate Provenance:
what source/context does this chunk actually have?
```

Không query-condition Candidate Gold Provenance.

---

## 18. Evidence Annotation Workflow

Workflow:

1. AI có thể hỗ trợ annotation batch.
2. Human/ChatGPT review.
3. Kiểm tra label/provenance/evidence.
4. Chỉ yêu cầu PDF/page image khi extracted text không đủ.
5. Không sửa machine-extracted fields để làm giống Gold.
6. Gold correction phải có evidence.

Khi correction annotation phải ghi:

```text
record
field
current value
proposed value
reason
PDF needed YES/NO
```

Batch review khoảng 40 records/lần khi phù hợp.

---

## 19. Khi nào cần PDF/page image?

Chỉ yêu cầu khi:

- OCR phá bảng;
- row-column mapping không xác định;
- header mất;
- continuation table;
- rotation;
- hai cột bị trộn;
- period/cell association ambiguous;
- ambiguous statement type;
- bbox/text extraction có vẻ sai;
- text hiện tại không đủ xác minh Gold.

Nếu cần PDF phải chỉ rõ:

```text
document
page
```

Không dùng PDF để repair Extracted Provenance cho RQ1b.

---

## 20. Evaluation

Current RQ1 metrics:

```text
MRR
nDCG@5
Hit@1
Hit@5
Recall@5
```

Báo cáo hai view:

```text
All queries
Candidate-conditional queries
```

Candidate-conditional query là query có ít nhất một Gold relevant candidate trong frozen pool.

Phải tách:

```text
candidate-generation failure
≠
reranking failure
```

Nếu Gold evidence không nằm trong Top-N:

```text
Hard/Soft cannot recover it
```

Nếu Gold Evidence chỉ được annotate trong frozen Top-30 thì không gọi candidate-answerable rate là corpus-level recall.

---

## 21. Error Analysis

Quan tâm:

- đúng metric sai year;
- đúng company sai quarter;
- đúng period sai scope;
- đúng statement sai company;
- đúng row sai comparison column;
- same provenance nhưng sai topic;
- missing evidence period;
- wrong statement type;
- partial temporal extraction;
- Gold relevant candidate outside Top-30.

RQ1b cần đặc biệt phân tích:

```text
Gold Candidate Provenance match = full
Extracted Candidate Provenance match = partial / mismatch
```

và liên kết loại extraction error với thay đổi ranking.

---

## 22. Contribution Framing

Không trình bày contribution là:

> “So sánh Hard và Soft.”

Không claim current Hard/Soft formula là novel neural reranker.

Không claim confidence-aware contribution khi confidence không tham gia experiment.

Current contribution framing:

### C1 — Operational financial provenance representation

Biểu diễn provenance bằng:

```text
company
reporting_period
evidence_periods
scope
statement_type
```

với distinction giữa report period và evidence period.

### C2 — Controlled provenance-aware ranking evaluation

So sánh:

```text
BM25
Hard
Soft
```

trên cùng frozen candidate pool và Same-Information principle.

Đánh giá cả:

```text
Gold Candidate Provenance
vs
Extracted Candidate Provenance
```

### C3 — Robustness and extraction-error analysis

Đo mức degradation khi provenance tự động không hoàn hảo và phân tích loại lỗi gây ảnh hưởng cho Hard/Soft.

### C4 — Source-grounded selective temporal reconciliation

Định vị bằng chứng bảng trong PDF, khôi phục ánh xạ giá trị–cột–tiêu đề–kỳ và chỉ hiệu chỉnh temporal provenance khi có đủ căn cứ nguồn cùng các kiểm tra an toàn.

### C5 — Evidence-set sufficiency evaluation

Đánh giá liệu retrieved/reranked evidence set có đủ hỗ trợ toàn bộ information requirement của query hay không.

### Supporting contribution — Reproducible benchmark methodology

Bao gồm:

- versioned query set;
- frozen candidate pool;
- Gold Candidate Provenance;
- Extracted Candidate Provenance;
- pair-specific relevance;
- validation;
- file hashes;
- run manifest.

Phải tách research contribution khỏi engineering implementation.

---

## 23. Research Gap Rules

Literature review/research gap phải:

- ưu tiên peer-reviewed/foundational work;
- kiểm tra paper gốc;
- không phụ thuộc quá nhiều vào preprint mới;
- không claim “chưa ai làm” nếu chưa đủ evidence.

Gap nên đi từ:

```text
financial PDF complexity
+ similar content across different reports
+ source/provenance ambiguity
+ automatic provenance extraction errors
+ brittleness of hard provenance constraints
+ relevance not equal to sufficiency
→ need for controlled provenance-aware ranking
  + selective source-grounded temporal reconciliation
  + evidence-set sufficiency evaluation
```

---

## 24. Quy tắc làm việc với file

Khi có file mới:

- đọc schema thực tế trước;
- không invent field;
- không tự rename;
- không ép file mới về schema cũ;
- ưu tiên version mới nếu rõ ràng newer.

Context priority:

1. instruction/file mới nhất;
2. CURRENT_STATE;
3. ACTIVE decision mới nhất trong DECISION_LOG;
4. MASTER_CONTEXT;
5. chat cũ.

Không sử dụng decision DEPRECATED.

---

## 25. Quy tắc khi check dataset

Kiểm tra tối thiểu:

- schema consistency;
- missing field;
- invalid label;
- duplicate;
- provenance consistency;
- temporal consistency;
- document consistency;
- query ↔ evidence consistency;
- annotation coverage;
- source/content identity;
- suspicious OCR/table extraction.

Dataset lớn:

```text
statistics first
→ delta audit
→ exact human-action list
```

Không yêu cầu annotate lại toàn bộ nếu old annotation có thể reuse một cách có kiểm chứng.

---

## 26. Thứ tự ưu tiên nghiên cứu

1. Giữ nguyên benchmark RQ1 v2, frozen hashes và các kết quả RQ1a/RQ1b đã chốt.
2. Giữ nguyên implementation/artifact RQ1c hiện tại; xây dựng holdout độc lập trước khi đưa ra tuyên bố khái quát.
3. Đặc tả và thực hiện tối ưu trọng số/threshold chỉ trên development/validation, rồi khóa trước test độc lập.
4. Hoàn tất annotation hỗ trợ RQ2 và chốt Gold support mapping.
5. Chốt Coverage/Sufficiency và K, sau đó chạy RQ2 trên các ranking đã chốt.
6. Hoàn thiện backend/database, tích hợp demo và kiểm thử hệ thống.
7. Viết luận văn, tài liệu và slide; downstream QA nâng cao vẫn là tùy chọn nếu đủ thời gian.

---

## 27. Rule for future sessions

Khi bắt đầu session mới:

- đọc MASTER_CONTEXT.md;
- đọc CURRENT_STATE.md;
- đọc DECISION_LOG.md;
- ưu tiên Current State và ACTIVE decision mới nhất;
- không quay lại DEPRECATED design;
- không coi historical metrics là final nếu benchmark version đã thay đổi.

Không cần tóm tắt lại toàn bộ context nếu task hiện tại không yêu cầu.
## Final persisted-schema cleanup — 2026-11-02

The active chunk, candidate provenance and frozen Top-30 pool schemas no longer persist the parsing-time diagnostics `layout_confidence`, `geometry_confidence`, `structure_confidence`, `geometry_score`, `structure_score`, and `table_quality_score`. These values were used only inside parsing/chunking to decide whether a structured row could be emitted; no downstream BM25, Hard/Soft, SG-STR, RQ2 annotation or RQ2 metric consumer read them from the persisted records. The duplicated `geometry_score`/`structure_score` fields and the remaining persisted confidence/quality values were therefore removed together so that they cannot be mistaken for documented ranking features.

`lexical_score` and `base_score` remain in the frozen candidate pool because they are the BM25 score representation used by pool validation, Soft reranking and tie-breaking. Candidate membership, query-specific rank order, both retained scores, provenance semantics, Gold labels and RQ2 support annotations are unchanged.

Current final hashes after the schema-only migration:

- chunks: `8367312300443b7aaf5204d8c540be2f8bac26c768f58152c23183118efc7a84`;
- frozen Top-30 pool: `0560bb6ff6efc7e7a1c4450e49284a9d93cb1fc9c1f14d1d7fe541ad2351f678`;
- frozen pool lock: `68e4731663c4bb80f0c582a9312914ec70ee489f5f114991b734daafd4714d2a`;
- RQ1 candidate provenance: `8ec3f85d255e547c2322970f89fb6c2dccc0f80090c0c7de08eec050c33a7061`.

Historical result manifests retain the old hashes that were actually used when their runs were produced. Their `current_schema_binding` points to the new, content-equivalent lock without claiming that the historical metrics were rerun. The exact old/new mapping and pre-cleanup copies are stored under `data/migrations/final_schema_cleanup_20261102/`.

\n
