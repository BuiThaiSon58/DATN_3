# MASTER_CONTEXT.md

**Project:** Đồ án tốt nghiệp  
**Current priority version:** Nghiên cứu xử lý OCR / provenance cho báo cáo tài chính  
**Version:** 1.1  
**Last updated:** 2026-09-15

---

## 1. Phiên bản đề tài hiện tại

### Tiếng Việt

**Trích xuất và chuẩn hóa thông tin nguồn từ báo cáo tài chính PDF để hỗ trợ xếp hạng bằng chứng và đánh giá độ đầy đủ trong hỏi–đáp.**

### Tiếng Anh

**OCR-Based Provenance Extraction and Normalization from Financial Report PDFs for Evidence Ranking and Sufficiency Evaluation in Question Answering.**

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

Khóa luận nghiên cứu ba vấn đề liên tiếp:

1. provenance chính xác có giúp ranking evidence tốt hơn hay không;
2. hiệu quả đó thay đổi thế nào khi candidate provenance được tự động trích xuất và có lỗi;
3. ranking tốt hơn có dẫn đến một tập evidence đủ để hỗ trợ toàn bộ câu trả lời hay không.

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

## 14. RQ2 — Evidence Sufficiency Evaluation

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

## 15. Financial PDF / OCR / Table Rules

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

## 16. Query Dataset Rules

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

## 17. Evidence Annotation Workflow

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

## 18. Khi nào cần PDF/page image?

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

## 19. Evaluation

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

## 20. Error Analysis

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

## 21. Contribution Framing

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

### C4 — Evidence-set sufficiency evaluation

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

## 22. Research Gap Rules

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
  and evidence-set sufficiency evaluation
```

---

## 23. Quy tắc làm việc với file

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

## 24. Quy tắc khi check dataset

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

## 25. Thứ tự ưu tiên nghiên cứu

1. Hoàn tất benchmark v2 annotation.
2. Resolve metadata/validator consistency.
3. Rebuild Gold Evidence.
4. Full validation.
5. Freeze final benchmark hashes/config.
6. Run final RQ1a.
7. Run RQ1b trên cùng frozen benchmark.
8. Error/robustness analysis.
9. Finalize exact RQ2 annotation/evaluation methodology.
10. Run RQ2.
11. Optional downstream QA nếu còn thời gian.

---

## 26. Rule for future sessions

Khi bắt đầu session mới:

- đọc MASTER_CONTEXT.md;
- đọc CURRENT_STATE.md;
- đọc DECISION_LOG.md;
- ưu tiên Current State và ACTIVE decision mới nhất;
- không quay lại DEPRECATED design;
- không coi historical metrics là final nếu benchmark version đã thay đổi.

Không cần tóm tắt lại toàn bộ context nếu task hiện tại không yêu cầu.