# RQ1c — Hồ sơ audit cuối cùng

Ngày chốt hồ sơ: 2026-10-20 (Asia/Saigon)

Tài liệu này hợp nhất P0 và các khảo sát S1–S6, bộ quy tắc SG-STR, các kết luận PDF-verified và trạng thái thực nghiệm cuối. Những file trung gian ngoài `experiment/` đã được kiểm tra, tổng hợp vào đây và sau đó được xóa để tránh nhiều nguồn sự thật.

Kết quả triển khai và output máy đọc được được giữ riêng trong `experiment/`. Báo cáo thực nghiệm chi tiết là `experiment/RQ1C_FINAL_CONSOLIDATED_REPORT.md`; runner duy nhất là `experiment/run_rq1c.py`.

### Thuật ngữ hiển thị

| Tên hiển thị | Ý nghĩa |
|---|---|
| Định vị dòng số liệu gốc | Tìm đúng dòng và vùng bảng trong PDF |
| Khôi phục kỳ từ cấu trúc bảng | Liên kết giá trị, cột và tiêu đề để suy ra kỳ |
| OCR và quy tắc thời gian | Nhận diện thời gian trực tiếp từ văn bản OCR |
| Tái dựng cấu trúc bảng | Dựng lại cột và tiêu đề nhiều tầng từ hình học OCR |
| Kiểm tra xung đột kỳ thời gian | Không cho tiêu đề cha thiếu bằng chứng ghi đè kỳ rõ ràng ở cột con |
| Kiểm tra phạm vi tiêu đề cha | Không cho tiêu đề cha áp dụng sang các cột ngoài phạm vi được xác minh |

Tên file, JSON keys và code symbols lịch sử được giữ nguyên để bảo toàn khả năng tái lập; phần văn bản dành cho người đọc dùng các tên hiển thị ở trên.

## 1. Quy ước bằng chứng

- `OBSERVED`: đọc hoặc tính trực tiếp từ source/artifact/output.
- `PDF_VERIFIED`: đã đối chiếu trực tiếp với đúng PDF và trang nguồn.
- `INFERRED`: suy luận từ bằng chứng quan sát được nhưng không phải quan sát trực tiếp.
- `UNKNOWN`: chưa có đủ bằng chứng.
- `MISSING`: không tìm thấy artifact đúng đường dẫn đã kiểm tra; không tạo dữ liệu thay thế.

## 2. Repository, phạm vi và integrity

- Repository: `E:\DATN\Gold provenance`.
- Git HEAD tại thời điểm audit ban đầu: `bd1098d93f38d663c7b7dae70529ef7f385406aa`.
- Frozen pool: `data/output/rq1/shared/v2/query_candidates_v2.jsonl`.
- Frozen lock: `data/output/rq1/shared/v2/query_candidates_v2.lock.json`.
- Cấu hình hiện hành đặt `TOP_N = 30`, không rebuild chunks và chỉ chạy provenance stages trên frozen pool (`config.py:17-18,31-38`).
- Layout repository gọi `data/output/rq1/shared/v2/` là active frozen BM25 pool/lock (`data/output/README.md:23-26`).

Hash được kiểm tra trước và sau các khảo sát cũng như full experiment:

| Artifact | SHA-256 | Trạng thái cuối |
|---|---|---|
| Frozen candidate pool | `52aac0c1591f3aaec1f3d5c36f58bac4158016791a1020f40198d0ff7076548f` | `UNCHANGED`, khớp lock |
| Frozen lock | `3c7d59e28443fa1f20cfd6f9a4ed6f216c736146e333970ca9faf035cfba61be` | `UNCHANGED`, `LOCKED/FROZEN` |

`OBSERVED`: corpus, queries, metadata, RQ1 Gold, RQ1a/RQ1b outputs, frozen pool/lock và tám PDF đều tồn tại. Không chạy lại chunking hoặc BM25; không sửa PDF, chunks, pool, lock, Gold, matcher hay kết quả RQ1 cũ.

`MISSING`: lock còn nhúng đường dẫn lịch sử `E:\DATN\Gold provenance\data\output\query_candidates_v2.jsonl`. Artifact authoritative tồn tại ở đường dẫn `data/output/rq1/shared/v2/query_candidates_v2.jsonl`; đây được xem là relocation lịch sử theo `data/output/README.md:35-39`, không tạo file thay thế.

## 3. Population đã tái tính

| Thành phần | Số lượng |
|---|---:|
| PDF / document | 8 |
| Corpus chunks | 2.383 |
| Queries | 87 |
| Query–candidate pairs | 2.610 |
| Unique candidate chunks | 841 |
| `table_row` candidates | 345 |
| Text candidates | 496 |
| Gold query–chunk pairs | 97 |
| Queries có Gold evidence trong pool | 65 |
| Queries không có Gold evidence trong pool | 22 |

Các số liệu là kết quả tái tính từ frozen artifacts, không phải số hardcode dùng làm đầu vào phương pháp.

## 4. S1 — Temporal data flow

### 4.1. Luồng dữ liệu

```text
PDF/OCR
  ├─ table path
  │   ├─ detect child period headers
  │   ├─ detect/compose temporal parent headers
  │   ├─ align child headers với numeric values
  │   └─ StructuredValue.period
  │       ├─ context.column_headers
  │       ├─ context.values[*].period / period_label
  │       └─ context.evidence_periods
  └─ text path
      └─ extract date candidates → classify semantic role
          └─ chỉ giữ TABLE_PERIOD/EVIDENCE_PERIOD/COMPARATIVE_PERIOD

Frozen candidate
  └─ build_extracted_candidate_provenance
      ├─ metadata → company/reporting_period/scope
      ├─ context.statement_type → statement_type
      └─ chỉ context.evidence_periods → evidence_periods

Extracted provenance + query Gold provenance
  └─ shared normalization/matching
      ├─ Hard: giữ khi mọi required field = 1
      └─ Soft: weighted provenance score + normalized BM25
```

### 4.2. Các kết luận logic đã xác minh

- Table parser căn spatially sorted headers với values và tạo `StructuredValue.period` (`src/parsing/table_layout_parser.py:169-180`).
- Table chunker tạo `column_headers`, `values` và `evidence_periods` từ cùng value objects (`src/chunking/table_chunker.py:65-105`). Vì vậy chúng nhất quán nội bộ nhưng không phải ba nguồn bằng chứng độc lập.
- Parent semantics có thể chuyển endpoint thành quarter/H1/year khi geometry và semantics hợp lệ (`src/parsing/evidence_period_parser.py:79-101`; `src/parsing/period_parser.py:158-209`).
- Khi parent assignment mơ hồ, parser trả child headers gốc và `NEEDS_REVIEW` (`src/parsing/period_parser.py:207-209`).
- Extracted adapter chỉ đọc `context.evidence_periods`; nó bỏ qua raw headers, `values[*].period`, `header_groups`, `composite_headers`, row/table text và sibling chunks (`src/utils/provenance_matching.py:279-295`).
- POINT, RANGE và YEAR là các semantic identities khác nhau vì type nằm trong `period_key` (`src/utils/provenance_matching.py:147-199`).
- Text dates bị lọc theo semantic role; bare dates thiếu cue thường thành `OTHER_DATE` và không được đưa vào evidence periods (`src/parsing/date_role_classifier.py:10-18,36-38,55-81`; `src/parsing/evidence_period_parser.py:180-194`).
- Hard là conjunction trên required fields (`src/hard_filtering/hard_filter.py:47-80`). Soft dùng cùng field matches, weighted mean rồi blend với BM25 (`src/soft_reranking/soft_reranker.py:70-119`; `src/utils/provenance_matching.py:266-276`).

`OBSERVED`: các khả năng normalize date/quarter/H1/year, nhận diện parent header, geometric alignment và shared semantic matching đã tồn tại trước RQ1c. Claim mới của RQ1c phải giới hạn ở source-grounded reconciliation, safety gates và selective abstention.

## 5. S2 — Context inventory

### 5.1. Field availability trên 841 unique chunks

| Tín hiệu | Non-empty | Tỷ lệ |
|---|---:|---:|
| `source_file`, page | 841 | 100% |
| bbox | 345 | 41,0% |
| `table_title`, `row_label`, `column_headers`, `values` | 345 mỗi field | 41,0% |
| `values[*].raw_value/period/period_label` đầy đủ | 345 | 100% table rows |
| `header_groups`, `composite_headers` | 40 mỗi field | 4,8% toàn pool |
| `evidence_periods` | 414 | 49,2% |

| Chunk type | N | Có evidence periods | Có values/bbox | Alignment |
|---|---:|---:|---:|---|
| `table_row` | 345 | 345 | 345 | 345 `ALIGNMENT_EXPLICIT` |
| `text` | 496 | 69 | 0 | 496 `NOT_APPLICABLE` |

`OBSERVED`: 427/496 text chunks không có stored evidence periods. Trong 345 table rows, 312 có mapping explicit thông thường; 33 có duplicate column labels nhưng value-level mapping vẫn explicit. Có 107 chunks chứa ít nhất hai semantic period keys chung năm, chứng minh bare year không đủ phân biệt quarter/cumulative/point.

`OBSERVED`: 40/345 table rows có `multi_row_header_status=CONFIRMED`, `header_groups` và `composite_headers`; 305 là `NOT_DETECTED`; không có `NEEDS_REVIEW` trong frozen candidate subset. Internal alignment consistency không chứng minh semantics đúng với PDF vì tất cả fields có thể cùng xuất phát từ một parse sai.

### 5.2. Phân bố theo document

| Document | Unique | Table | Text | Period non-empty | Header groups |
|---|---:|---:|---:|---:|---:|
| FPT Q1/2026 hợp nhất | 165 | 83 | 82 | 97 | 0 |
| FPT Q2/2025 hợp nhất | 103 | 33 | 70 | 40 | 0 |
| FPT Q2/2026 công ty mẹ | 90 | 48 | 42 | 56 | 0 |
| HPG Q2/2025 công ty mẹ | 63 | 42 | 21 | 48 | 0 |
| HPG Q2/2026 hợp nhất | 66 | 26 | 40 | 37 | 0 |
| VNM Q1/2025 công ty mẹ | 98 | 27 | 71 | 34 | 0 |
| VNM Q2/2025 hợp nhất | 125 | 43 | 82 | 50 | 9 |
| VNM Q2/2026 hợp nhất | 131 | 43 | 88 | 52 | 31 |

Hierarchical metadata chỉ xuất hiện trong hai VNM Q2 documents ở frozen artifacts; điều này không chứng minh sáu PDF còn lại không có hierarchical headers.

## 6. S3 — Mismatch và context-only recoverability

Mismatch được tái dựng bằng semantic period-key sets:

| Class | Unique chunks | Tỷ lệ | Chunk type |
|---|---:|---:|---|
| `MATCHED` | 519 | 61,7% | 253 table, 266 text |
| `EMPTY` | 188 | 22,4% | 188 text |
| `PARTIAL` | 41 | 4,9% | 41 text |
| `REPRESENTATION` | 93 | 11,1% | 92 table, 1 text |
| Tổng mismatch | 322 | 38,3% | 229 text, 93 mostly table |

| Document | EMPTY | PARTIAL | REPRESENTATION | Tổng mismatch |
|---|---:|---:|---:|---:|
| FPT Q1/2026 hợp nhất | 31 | 4 | 24 | 59 |
| FPT Q2/2025 hợp nhất | 26 | 2 | 10 | 38 |
| FPT Q2/2026 công ty mẹ | 19 | 3 | 11 | 33 |
| HPG Q2/2025 công ty mẹ | 7 | 4 | 0 | 11 |
| HPG Q2/2026 hợp nhất | 13 | 7 | 8 | 28 |
| VNM Q1/2025 công ty mẹ | 23 | 6 | 23 | 52 |
| VNM Q2/2025 hợp nhất | 32 | 6 | 17 | 55 |
| VNM Q2/2026 hợp nhất | 37 | 9 | 0 | 46 |

Pilot context-only dùng seed `20261020`, gồm 8 EMPTY, 4 PARTIAL, 4 REPRESENTATION và 4 MATCHED controls; phủ cả tám documents, 14 text và 6 table rows. Gold/query text không được dùng để sinh hypotheses.

| Kết quả pilot | Số ca |
|---|---:|
| LOCAL source | 10 |
| RELATED_CHUNK source | 8 |
| PDF_REQUIRED | 2 |
| DETERMINATE | 2 |
| AMBIGUOUS | 16 |
| UNKNOWN | 2 |
| Post-hoc agrees with Gold | 2 matched controls |
| Gold nằm trong ambiguous hypotheses | 8 |
| Không giải quyết được context-only | 10 |
| Disagrees with Gold | 0 |

`OBSERVED`: 8/8 EMPTY pilots có hypotheses ở same-page siblings nhưng không có stored relation chứng minh header đó chi phối chunk. 4/4 PARTIAL thiếu tín hiệu để xác định duy nhất phần còn thiếu. 4/4 REPRESENTATION vẫn mơ hồ về endpoint/year-versus-duration nếu không quay lại source. Không mismatch pilot nào được tuyên bố recovered đúng chỉ từ context.

`INFERRED`: phương pháp an toàn cần selective abstention và source augmentation có provenance rõ; không được lấy union sibling periods hoặc query period để backfill.

## 7. S4 — Matcher và ranking impact

Gold-loss pair được định nghĩa là Gold evidence pair được Hard Gold giữ nhưng Hard Extracted loại.

| Quantity | Kết quả |
|---|---:|
| Gold-loss pairs | 48 |
| Unique chunks | 40 |
| Queries bị ảnh hưởng | 44 |
| Temporal-only failures | 39 |
| Temporal + statement-type failures | 9 |

Temporal strata của 48 pairs: 23 EMPTY, 11 PARTIAL và 14 REPRESENTATION. Trong Soft outputs, 24 pairs có rank xấu hơn, 24 giữ nguyên, không pair nào cải thiện; Top-5 giảm từ 41 dưới Soft Gold xuống 34 dưới Soft Extracted.

`ORACLE_DIAGNOSTIC`: nếu chỉ đặt temporal match đúng bằng oracle thì 39 pairs có thể qua Hard về mặt logic; 9 pairs vẫn bị `statement_type` chặn. Đây không phải số pair SG-STR đã chứng minh phục hồi được.

15 negative controls gồm 10 candidates có temporal provenance vốn matched và 5 PARTIAL mismatches; tất cả có provenance score ≥ 0,8. Chúng phủ wrong metric, wrong statement, related component/subitem, wrong period và wrong company. Kết luận: provenance compatibility không đồng nhất với relevance; aggressive correction có thể tạo false correction hoặc thúc đẩy non-relevant candidates.

## 8. S5 — Đối chiếu PDF nguồn

Mười ca đã được đọc từ đúng PDF/trang bằng render trong bộ nhớ và OCR `vie+eng --psm 6`; không lưu ảnh trung gian và không sửa PDF. Tất cả 10/10 temporal conclusions là `PDF_VERIFIED`.

| Case | Source | Loại | Kết luận nguồn |
|---|---|---|---|
| S5-01 | VNM Q1/2025 p35 | EMPTY | Bảng có `31/3/2025`, `1/1/2025`; text còn ngày nhưng role filter loại khỏi evidence periods. |
| S5-02 | HPG Q2/2026 p26 | EMPTY | Header là `30/06/2026`, `01/01/2026`; regulation date khác trên trang cho thấy không thể giữ mọi ngày một cách mù quáng. |
| S5-03 | VNM Q1/2025 p5 | PARTIAL + statement type | Source đồng thời nói số dư tại ngày và giai đoạn ba tháng; temporal-only fix không đủ vì statement type cũng sai. |
| S5-04 | FPT Q2/2026 p6 | REPRESENTATION | Parent groups Q2 và lũy kế H1 trên năm 2026/2025; frozen chunk chỉ còn YEAR lặp. |
| S5-05 | FPT Q1/2026 p7 | REPRESENTATION | Parent groups Q1 và lũy kế; frozen chunk chỉ còn YEAR lặp. |
| S5-06 | VNM Q2/2025 p10 | REPRESENTATION | Parent Q2 và sáu tháng trên endpoints 2025/2024; source có bốn RANGE, artifact còn POINT lặp. |
| S5-07 | VNM Q1/2025 p10 | REPRESENTATION | Parent ba tháng trên `31/3/2025`, `31/3/2024`; artifact chỉ còn POINT. |
| S5-08 | VNM Q2/2025 p14 | Control | Frozen context giữ đúng H1 parent, composite headers và RANGE periods. |
| S5-09 | HPG Q2/2025 p22 | Control | Child headers ghi rõ Q2 2025/2024; frozen periods đúng. |
| S5-10 | FPT Q2/2026 p4 | Control | Balance sheet có `30/06/2026`, `31/12/2025`; hai POINT đúng và không được đổi thành RANGE. |

`PDF_VERIFIED`: cùng một endpoint có thể là point balance hoặc child endpoint của duration header. Do đó không được chuyển POINT/YEAR sang RANGE đại trà; cần source evidence và abstention.

`UNKNOWN`: chưa có second reviewer độc lập cho OCR transcript, chưa truy nguyên chính xác commit/config lịch sử tạo từng frozen chunk, và text chunks không có bbox đủ để tuyên bố cell-level coordinates.

## 9. S6 — Feasibility của evaluation design

Gold distribution:

| Document | Queries có Gold | Gold pairs |
|---|---:|---:|
| FPT Q1/2026 hợp nhất | 8 | 12 |
| FPT Q2/2025 hợp nhất | 8 | 11 |
| FPT Q2/2026 công ty mẹ | 12 | 19 |
| HPG Q2/2025 công ty mẹ | 9 | 14 |
| HPG Q2/2026 hợp nhất | 9 | 15 |
| VNM Q1/2025 công ty mẹ | 6 | 8 |
| VNM Q2/2025 hợp nhất | 7 | 10 |
| VNM Q2/2026 hợp nhất | 6 | 8 |
| Tổng | 65 | 97 |

`OBSERVED`: 479/841 candidates xuất hiện trong ít nhất hai queries. Graph nối queries dùng chung candidate chỉ có một connected component gồm cả 87 queries. Vì vậy strict query split không overlap là không khả thi trên frozen pool.

- Grouped document holdout/leave-one-document-out: `PARTIALLY_FEASIBLE`; mỗi fold chỉ có 6–12 Gold queries và 8–19 Gold pairs.
- Controlled query split cho phép overlap: chỉ `EXPLORATORY`; phiên bản strict component split là `INFEASIBLE`.
- Benchmark hiện tại + future external holdout: `FEASIBLE_NOW` cho exploratory; confirmatory holdout hiện `MISSING`.

Khuyến nghị: báo cáo kết quả hiện tại là exploratory; dùng leave-one-document-out như sensitivity analysis; đóng băng rules/thresholds/input policy trước dữ liệu mới; ưu tiên company/time/document mới; giữ nguyên Top-30; không dùng Gold/query periods trong inference.

## 10. Đặc tả SG-STR và bộ quy tắc an toàn

### 10.1. Boundary bắt buộc

Input inference hợp lệ: `chunk_id`, `chunk_type`, `source_file`, page/bbox, table title, row label, raw values, column headers, extracted value/evidence periods, stored header metadata và PDF nguồn.

Gold provenance, Gold relevance, mismatch labels, PDF-review reference và query-level outcomes chỉ được mở hậu kiểm. Inference phải hoàn tất, ghi output và khóa SHA-256 trước khi evaluator đọc Gold (`experiment/run_rq1c.py:1087-1114,1117-1130,1151`).

### 10.2. Rules

1. **C1 — Eligibility.** Chỉ `table_row` đi tiếp; non-table → `SKIP(UNSUPPORTED_NON_TABLE_CHUNK)`.
2. **C2 — Source identity.** Phải có candidate-specific source file/page/coordinates. Thiếu hoặc lỗi đọc → `ABSTAIN(MISSING_SOURCE_FILE_OR_PAGE)` hay typed `PAGE_PROCESSING_ERROR`.
3. **C3 — Unique source row.** Định vị dòng số liệu gốc dùng bbox, row label, ordered values và table title; yêu cầu score/margin đủ lớn (`experiment/run_rq1c.py:184-243`). Không unique → `ABSTAIN(NO_UNIQUE_ROW_MATCH)`.
4. **C4 — Complete alignment.** Source row phải thuộc valid table region; mỗi value phải có một aligned child header. Table-region candidates được ưu tiên, bounded upward search chỉ là fallback (`experiment/run_rq1c.py:313-361`). Thiếu → `ABSTAIN(CHILD_HEADERS_NOT_ALIGNED)` hoặc `ABSTAIN(TEMPORAL_HYPOTHESIS_INCOMPLETE)`.
5. **C5 — Source-grounded semantics.** Period phải đến từ explicit child expression, parent header, verified hierarchy/geometry hoặc statement structure. Canonicalization không được phát minh semantics; bare endpoint không tự biến thành Q/H1.
6. **C6 — Selective decision.** Source keys bằng extracted → `KEEP_VERIFIED`; khác và mọi gate pass → `RECONCILE`; thiếu/mơ hồ/xung đột → `ABSTAIN`. Chỉ `RECONCILE` thay final periods (`experiment/run_rq1c.py:898-944`).
7. **Kiểm tra xung đột kỳ thời gian — Không override explicit child RANGE nếu thiếu bằng chứng.** Khi child-derived RANGE xung đột parent-derived period, parent chỉ được override nếu có independently verified scope geometry; parent bbox/midpoint assignment không đủ. Không giải quyết → `ABSTAIN(CHILD_PARENT_PERIOD_CONFLICT)` (`experiment/run_rq1c.py:749-787,833-864`).
8. **Kiểm tra phạm vi tiêu đề cha — Complete parent-group coverage.** Mọi child trong group phải có assignment, group phải contiguous, và parent không được ngoại suy qua explicit child group khác. Không phục hồi đủ → `ABSTAIN(INCOMPLETE_PARENT_GROUP_COVERAGE)` (`experiment/run_rq1c.py:789-831`).

Runtime order bắt buộc: C1 → C2 → Định vị dòng số liệu gốc/C3 → Khôi phục kỳ từ cấu trúc bảng/C4/C5 → Kiểm tra phạm vi tiêu đề cha → Kiểm tra xung đột kỳ thời gian → C6 → ghi/hash inference → mở Gold. Kiểm tra phạm vi tiêu đề cha chạy trước Kiểm tra xung đột kỳ thời gian vì coverage đầy đủ là tiền điều kiện để diễn giải parent–child conflict.

| Decision | Ý nghĩa | Thay final periods? |
|---|---|---|
| `SKIP` | Ngoài phạm vi | Không |
| `KEEP_VERIFIED` | Source đồng ý extracted periods | Không |
| `RECONCILE` | Source đầy đủ/nhất quán và khác extracted | Có |
| `ABSTAIN` | Không đủ bằng chứng an toàn | Không |

Mỗi abstention phải có machine-readable reason. Gold chỉ dùng để xác định original/final correctness, corrected mismatch và false correction; không dùng tạo hypothesis, chọn parent hay backfill period.

## 11. Kết quả thực nghiệm cuối

Runner hợp nhất xử lý trực tiếp frozen candidates + source PDFs qua toàn bộ chuỗi quy tắc SG-STR. Full inference xử lý 84 PDF pages, 841 candidates và 345 table source-evidence records; không có page-processing error.

| Decision | Số lượng |
|---|---:|
| `SKIP` | 496 |
| `KEEP_VERIFIED` | 160 |
| `RECONCILE` | 37 |
| `ABSTAIN` | 148 |

Trong 92 table-row mismatches:

| Outcome | Số lượng |
|---|---:|
| Correctly reconciled | 37 (40,2%) |
| Abstained | 55 (59,8%) |
| Reconciled wrong | 0 |
| Kept unresolved | 0 |

Không có correct table candidate bị reconcile sai; false corrections = 0; wrong period emissions = 0. Bốn false corrections của V1 trên HPG Q2/2025 p5 được Kiểm tra phạm vi tiêu đề cha chuyển thành `ABSTAIN(INCOMPLETE_PARENT_GROUP_COVERAGE)` mà không làm mất 37 correct reconciliations.

Abstain diagnostics:

| Reason | Count |
|---|---:|
| `NO_DURATION_PARENT_FOR_POINT_ENDPOINTS` | 105 |
| `NO_DURATION_PARENT_FOR_YEAR_HEADERS` | 21 |
| `YTD_PARENT_WITHOUT_QUARTER` | 10 |
| `NO_UNIQUE_ROW_MATCH` | 8 |
| `INCOMPLETE_PARENT_GROUP_COVERAGE` | 4 |

Các số cuối được lưu trong `experiment/rq1c_final_summary.json`; candidate-level evaluation nằm trong `experiment/rq1c_final_evaluation.csv`.

## 12. Kết luận và giới hạn

`OBSERVED`: source-grounded selective reconciliation khả thi cho một phần table-row representation mismatches. Sau Kiểm tra xung đột kỳ thời gian và Kiểm tra phạm vi tiêu đề cha, 37/37 emitted reconciliations đúng theo Gold trong benchmark này và không có false correction quan sát được.

`INFERRED`: selective abstention phù hợp hơn forced reconciliation. Nút thắt recall chính là parent detection/search và construction của complete temporal hypotheses.

`UNKNOWN`:

- generalization ngoài tám PDF;
- hành vi trên source thật sự ambiguous;
- đóng góp độc lập của Kiểm tra xung đột kỳ thời gian vì bốn observed conflicts đều bị Kiểm tra phạm vi tiêu đề cha chặn trước;
- khả năng xử lý 188 EMPTY và 41 PARTIAL text mismatches;
- tác động cuối lên hard-filter recall, soft ranking, answer correctness và RQ2 Coverage/Sufficiency;
- độ ổn định qua OCR runs/configurations và latency distribution.

Kết quả hiện tại là exploratory, không phải held-out confirmatory evidence. Không được dùng output để ghi đè frozen pool hoặc tuyên bố cải thiện end-to-end trước một independent holdout.

## 13. Artifact cuối được giữ

Ngoài `experiment/`, chỉ tài liệu này là nguồn sự thật của audit P0/S1–S6 và rules.

Trong `experiment/` giữ:

- `run_rq1c.py` — runner inference/evaluation duy nhất;
- `RQ1C_FINAL_CONSOLIDATED_REPORT.md` — báo cáo thực nghiệm chi tiết;
- `rq1c_source_evidence.jsonl`;
- `rq1c_final_decisions.jsonl`;
- `rq1c_final_manifest.json`;
- `rq1c_final_evaluation.csv`;
- `rq1c_final_summary.json`;
- `rq1c_final_evidence.json`;
- `rq1c_final_integrity_pre.json` và `rq1c_final_integrity_post.json`.

## 14. Manifest của nguồn trung gian đã hợp nhất

Các nguồn dưới đây đã được kiểm tra trước khi xóa. Những kết luận độc nhất đã được đưa vào các mục tương ứng phía trên; row-level CSV/JSONL là derived intermediate audit views, không phải frozen benchmark hay Gold gốc.

| File nguồn | Records / vai trò | SHA-256 trước khi xóa |
|---|---|---|
| `computed_statistics.json` | aggregates S2/S3/S4/S6 | `ebd7cdff1a7cb7ab30fb3adfa9b55110e2719a28d1f07286e2514d747468cc79` |
| `S2_context_inventory.csv` | 841 unique candidates | `40fcb4cf07e7326e789ae3d8cac43c4103c38952ab8cd8c9f3d2165d3c2db017` |
| `S2_representative_cases.jsonl` | 12 context cases | `709d23ffa4d2da4f3798dfb3657bd11b97f8f61774e0ad43c17c2157d51abf55` |
| `S3_all_mismatches.csv` | 322 mismatches | `7be13d785aa744d055a16561e527b6329efe64f8f840e7f26bffc080ef10f14b` |
| `S3_pilot20_context_only.jsonl` | 20 blinded cases | `b2050583ba8e8f68d9007be4216fe20eee62b74926ca3c55fb8a0a151d7f6360` |
| `S3_pilot20_audit.csv` | 20 post-hoc rows | `93163feb71bb52cce1db6fc8a73927f11418d3673c37e3a8255d95baf5276ad9` |
| `S4_gold_loss_pairs.csv` | 48 Gold-loss pairs | `e87ea761d41ae0d60edb820b4faf5b80fa6af19afdcaba18a0d94c3d331f8d46` |
| `S4_negative_controls.csv` | 15 controls | `e25421c1654dcb6b6fb313b38c5f1604911c69e4d39b9b902e6def22334619e2` |
| `S5_pdf_verification.csv` | 10 PDF-verified cases | `9c16c13c4fd4c537271ba35d4174276df79cd5911a3b8884acfb2cd045432210` |
| `build_audit_artifacts.py` | tạo derived S2–S6 views | `692aae0a1ad59e3883ce85e99fd2a2a57cecd7f1483c18ddcc3ff425cc7c4e8e` |
| `check_frozen_integrity.py` | tạo integrity snapshots | `3fc1180b019dd6cd90d01af7184b388ced61d7778104a5156eee23a179d7531d` |
| `inspect_pdf_cases.py` | source-review helper | `dc34490886483ad87251b65db8198e65656110b50cbfad85676dfb1425737c76` |

Các báo cáo P0/S1–S6, `RQ1C_RULES.md` và 11 integrity snapshots cũng đã được hợp nhất. Các snapshot chỉ khác label/timestamp và đều xác nhận cùng frozen pool/lock; snapshot cuối có `integrity_ok=true`, `pool_unchanged_from_pre=true`, `lock_unchanged_from_pre=true`.
