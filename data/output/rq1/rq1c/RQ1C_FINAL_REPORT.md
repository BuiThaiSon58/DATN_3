# RQ1c — Báo cáo tổng hợp toàn bộ quá trình thực nghiệm

## Source-Grounded Selective Temporal Reconciliation cho bằng chứng bảng trong báo cáo tài chính PDF tiếng Việt

**Ngày tổng hợp:** 25/10/2026  
**Phạm vi:** thiết kế baseline, development smoke test, full inference, Gold evaluation, tác động lên query–candidate pairs, ranking và ablation an toàn.  
**Báo cáo nguồn đã hợp nhất:** các báo cáo Milestone 1–5, ba báo cáo downstream, báo cáo validation và hướng dẫn hình trong `data/output/rq1/rq1c/`.

## 1. Kết luận điều hành

`OBSERVED`: Toàn bộ chuỗi thực nghiệm RQ1c đã hoàn thành trên frozen BM25 Top-30 pool gồm 841 unique candidates: 345 `table_row` và 496 `text`. Ba phương pháp được so sánh là:

1. **OCR và quy tắc thời gian** (`b1_ocr_temporal_rules`);
2. **Tái dựng cấu trúc bảng** (`b2_table_structure_reparse`);
3. **SG-STR** — hiệu chỉnh kỳ thời gian có chọn lọc dựa trên tài liệu nguồn.

Hai baseline cùng dùng khâu **Định vị dòng số liệu gốc** đã làm sạch, nên đây là so sánh có điều kiện trên cùng kết quả localization, không phải so sánh hai pipeline PDF độc lập hoàn toàn.

Gold xác nhận 92/345 table-row candidates có period set Extracted sai. Kết quả cuối:

| Phương pháp | Sửa đúng trên 92 lỗi | Candidate vốn đúng bị sửa sai | Correct sau xử lý | Hard MRR trên 65 queries |
|---|---:|---:|---:|---:|
| Original Extracted | 0 | 0 | 253/345 | 0,606923 |
| OCR và quy tắc thời gian | 1 | 0 | 254/345 | 0,606923 |
| Tái dựng cấu trúc bảng | 19 | 0 | 272/345 | 0,622308 |
| SG-STR | **37** | **0** | **290/345** | **0,706923** |

`OBSERVED`: SG-STR khôi phục 10 Gold query–candidate pairs bị Hard Extracted loại, nâng Gold-pair survival từ 49/97 lên 59/97. Không có Gold pair đang được giữ bị mất. Soft MRR tăng nhẹ từ 0,714640 lên 0,719256.

`PDF_VERIFIED`: Phiên bản SG-STR trước hai kiểm tra an toàn từng sửa sai 4 candidates vốn đúng. **Kiểm tra phạm vi tiêu đề cha** và **Kiểm tra xung đột kỳ thời gian** chuyển bốn ca này sang `ABSTAIN`, giữ nguyên 37 ca sửa đúng.

`UNKNOWN`: Benchmark hiện không có PDF độc lập ngoài tám tài liệu đã tham gia phát triển. Vì vậy chưa thể khẳng định precision, coverage hoặc ranking gain trên doanh nghiệp, kỳ báo cáo và bố cục bảng mới.

## 2. Dữ liệu, phạm vi và nguyên tắc bất biến

### 2.1. Quy mô benchmark

| Thành phần | Số lượng |
|---|---:|
| PDF | 8 |
| Corpus chunks | 2.383 |
| Queries | 87 |
| Frozen query–candidate pairs | 2.610 |
| Unique candidates | 841 |
| `table_row` candidates | 345 |
| `text` candidates | 496 |
| Candidate-answerable queries dùng làm ranking view chính | 65 |
| Gold query–candidate pairs | 97 |

Trong 841 candidates có 322 temporal mismatches: 188 `EMPTY`, 41 `PARTIAL` và 93 `REPRESENTATION`. RQ1c hiện tập trung vào 92 `table_row` representation mismatches. Các text mismatches không thuộc phạm vi hiệu chỉnh của prototype và nhận `SKIP`.

### 2.2. Frozen integrity

| Artifact | SHA-256 | Trạng thái qua các full run |
|---|---|---|
| Frozen candidate pool | `52aac0c1591f3aaec1f3d5c36f58bac4158016791a1020f40198d0ff7076548f` | UNCHANGED |
| Frozen candidate lock | `3c7d59e28443fa1f20cfd6f9a4ed6f216c736146e333970ca9faf035cfba61be` | UNCHANGED |

Các nguyên tắc được giữ xuyên suốt:

- không chạy lại chunking hoặc BM25;
- không sửa PDF, frozen pool, lock, Gold labels, matcher hoặc kết quả RQ1 cũ;
- inference không dùng query text, query periods, Gold provenance hoặc Gold relevance để suy period;
- Gold chỉ được mở sau khi inference đã ghi, hash và vượt qua integrity gate;
- `SKIP` và `ABSTAIN` giữ nguyên Extracted periods; chỉ `RECONCILE` thay period bằng source-derived mapping đầy đủ.

Restricted loader và path guard nằm tại `baselines/baseline_common.py:35-79` và `baselines/baseline_common.py:150-215`. Gold-blind preflight của Milestone 5 nằm tại `milestone5/run_milestone5_evaluation.py:242-382`.

## 3. Cơ chế của các phương pháp

### 3.1. Định vị dòng số liệu gốc dùng chung

Khâu định vị so candidate với các dòng OCR bằng bốn nhóm tín hiệu: vị trí dọc/bbox, nhãn dòng, dãy giá trị số có thứ tự và tiêu đề bảng. Prototype SG-STR dùng:

\[
S = 0.25B + 0.30L + 0.40V + 0.05T
\]

trong đó `B` là bbox agreement, `L` là row-label similarity, `V` là ordered-value similarity và `T` là table-title similarity. Một dòng chỉ được nhận khi thỏa ngưỡng tổng, ngưỡng thành phần và margin với phương án đứng thứ hai. Logic SG-STR nằm tại `data/gold/rq1/rq1c_audit/experiment/run_rq1c.py:184-243`.

Adapter dùng cho hai baseline chỉ truyền raw row/table geometry, OCR lines/words, numeric source values và localization scores; không truyền temporal predictions, header groups hoặc composite headers (`baselines/shared_e1.py:135-157`, `baselines/shared_e1.py:248`).

### 3.2. OCR và quy tắc thời gian

Phương pháp đọc raw OCR trong vùng tiêu đề gần từng numeric column, nhận diện biểu thức quý, sáu tháng, năm và biểu thức thời điểm rõ ràng, rồi lưu ánh xạ:

```text
value_index → source value/bbox → numeric column → raw temporal header → canonical period
```

Ngày kết thúc đơn độc không được mặc định là POINT; POINT chỉ được phát hành khi có ngữ nghĩa thời điểm rõ như “Tại ngày”. Parser nằm tại `baselines/temporal_rules.py:122-202`; completeness/uniqueness gate và mapping nằm tại `baselines/b1_ocr_temporal_rules.py:262-285` và `baselines/b1_ocr_temporal_rules.py:287` trở đi. Quyết định cuối nằm tại `baselines/b1_ocr_temporal_rules.py:407-423`.

Điểm mạnh là đơn giản và xử lý tốt header thời gian trực tiếp. Điểm yếu là parent phrase có thể bị OCR tách qua nhiều cột, khiến duration semantics không đủ hoặc tạo nhiều header assignments.

### 3.3. Tái dựng cấu trúc bảng

Phương pháp dựng numeric columns từ các cụm căn phải lặp lại trên nhiều dòng, khử OCR duplicate tokens, tạo header bands/cells/spans, dựng parent–child header path riêng cho từng cột, rồi liên kết mỗi giá trị với path duy nhất.

Các bước chính nằm tại:

- numeric-column reconstruction: `baselines/b2_table_structure_reparse.py:176-197`;
- header bands/cells/spans: `baselines/b2_table_structure_reparse.py:323` và `:457`;
- header paths: `baselines/b2_table_structure_reparse.py:490`;
- value-level mappings: `baselines/b2_table_structure_reparse.py:578`;
- decision cuối: `baselines/b2_table_structure_reparse.py:790-800`.

Phương pháp xử lý được merged parent headers và bảng nhiều nhóm cột tốt hơn baseline OCR trực tiếp. Nó vẫn abstain khi column clustering không ổn định, header path rỗng/cạnh tranh hoặc temporal semantics không đầy đủ.

### 3.4. SG-STR

SG-STR thực hiện:

1. nhận `table_row`; non-table → `SKIP`;
2. định vị unique source row và table region;
3. liên kết value với child header, parent header và canonical period;
4. kiểm tra parent-group coverage;
5. kiểm tra xung đột giữa child period rõ ràng và parent hypothesis;
6. chỉ `RECONCILE` khi source-derived mapping đầy đủ, duy nhất và vượt qua hai kiểm tra an toàn.

Header–value–period alignment nằm tại `data/gold/rq1/rq1c_audit/experiment/run_rq1c.py:313-482`. Kiểm tra phạm vi tiêu đề cha nằm tại `:789-831`; kiểm tra xung đột kỳ thời gian nằm tại `:833-864`; decision policy nằm tại `:898-944`.

Khác biệt chính của SG-STR không chỉ là cố gắng phục hồi nhiều kỳ hơn mà là **selective reconciliation**: khi bằng chứng cấu trúc chưa đủ, phương pháp giữ Extracted periods và trả `ABSTAIN` thay vì cưỡng ép một period set mới.

## 4. Giai đoạn 1 — Khảo sát dữ liệu và feasibility của SG-STR

### 4.1. Bốn development cases

Bốn ca A–D được chọn từ các trường hợp đã kiểm tra nguồn, gồm bảng có parent headers lặp, POINT endpoints, POINT control và một hierarchical control vốn đúng.

| Chỉ số | Kết quả |
|---|---:|
| Định vị đúng source row và table region | 4/4 |
| Khôi phục complete period alignment | 4/4 |
| Exact canonical period set so với reference PDF | 4/4 |

`OBSERVED`: pipeline có khả năng quay lại đúng dòng, phân biệt các cột có cùng year/endpoint bằng cấu trúc header và không suy RANGE cho POINT control.

`UNKNOWN`: Đây là development examples, không phải held-out test set.

### 4.2. Gate 10 ca nguồn bổ sung

Gate gồm 5 temporal mismatches và 5 matched controls, không trùng bốn ca A–D.

| Chỉ số | Kết quả |
|---|---:|
| Định vị dòng | 10/10 |
| Phát hành complete period set | 7/10 |
| Exact trong các ca đã phát hành | 7/7 |
| Mismatch sửa đúng | 2/5 |
| Mismatch safe abstain | 3/5 |
| Matched controls giữ đúng | 5/5 |
| Wrong period emission | 0 |

Ba abstentions đến từ OCR gộp token quý, inline half-year cue không được nhận thành parent hoặc parent nằm ngoài local search window. Kiểm tra người cho thấy cả 10 PDF cases đều determinate, nên gate chưa đại diện cho nguồn thật sự mơ hồ.

## 5. Giai đoạn 2 — Full SG-STR V1 và bổ sung kiểm tra an toàn

### 5.1. Full-candidate V1

| Decision | Count |
|---|---:|
| `SKIP` | 496 |
| `KEEP_VERIFIED` | 160 |
| `RECONCILE` | 41 |
| `ABSTAIN` | 144 |

V1 sửa đúng 37/92 mismatches nhưng đồng thời sửa sai 4/253 table candidates vốn đúng.

`PDF_VERIFIED`: Bốn lỗi nằm tại HPG Q2/2025 trang 5. Bảng có bốn cột Q2 2025, Q2 2024, H1 2025 và H1 2024. Detector chỉ tìm thấy một parent “QUÝ II”, rồi midpoint assignment mở rộng parent này sang hai cột H1 và ghi đè child semantics vốn đúng.

### 5.2. Phiên bản cuối sau hai kiểm tra an toàn

| Decision | V1 | Final | Thay đổi |
|---|---:|---:|---:|
| `SKIP` | 496 | 496 | 0 |
| `KEEP_VERIFIED` | 160 | 160 | 0 |
| `RECONCILE` | 41 | 37 | -4 |
| `ABSTAIN` | 144 | 148 | +4 |

Bốn false corrections được chuyển thành `ABSTAIN(INCOMPLETE_PARENT_GROUP_COVERAGE)`. Không mất ca sửa đúng nào.

| Outcome trên 92 mismatches | Count | Tỷ lệ |
|---|---:|---:|
| Correctly reconciled | 37 | 40,22% |
| Abstained | 55 | 59,78% |
| Reconciled wrong | 0 | 0% |

Phân bố 37 corrections: FPT Q1/2026 hợp nhất 10, FPT Q2/2026 công ty mẹ 10 và VNM Q2/2025 hợp nhất 17.

## 6. Giai đoạn 3 — Thiết kế hai baseline

Hai baseline được thiết kế để tách đóng góp của nhận diện temporal text và reconstruction cấu trúc bảng khỏi safety policy của SG-STR.

- Cả hai chỉ nhận restricted candidate fields và raw PDF/OCR evidence.
- Cả hai dùng chung source localization đã sanitized.
- Không baseline nào được đọc SG-STR predictions, hai kiểm tra an toàn, Gold hoặc query-level features trong inference.
- Extracted periods chỉ được đọc ở decision step cuối.
- Mọi `RECONCILE` phải có complete value-level mapping; ambiguity hoặc mapping thiếu phải `ABSTAIN`.

Đây là **conditional comparison** vì source localization dùng chung vẫn là một phần của pipeline hiện hành.

## 7. Giai đoạn 4 — Development của OCR và quy tắc thời gian

Unit suite cuối của Milestone 2 đạt **18/18 tests**, bao gồm Q2, H1, explicit POINT, bare end-date abstention, Q2/H1 cùng endpoint, missing/ambiguous header, incomplete/non-unique mapping, non-table `SKIP`, isolation và frozen hashes.

Development subset được chọn Gold-blind bằng quy tắc lấy trang nhỏ nhất có table candidate từ mỗi PDF: 8 trang, 54 candidates.

| Kết quả smoke test | Count |
|---|---:|
| Page processing PASS | 8/8 |
| Localization PASS | 54/54 |
| `KEEP_VERIFIED` | 48 |
| `RECONCILE` | 0 |
| `ABSTAIN` | 6 |
| Value–column links | 120 |
| Links có canonical period | 102 |

Sáu abstentions đều nằm ở bảng bốn cột VNM Q2/2026 trang 11, nơi hai parent semantics “Quý II” và “Giai đoạn sáu tháng” bị OCR chia qua nhiều column windows. Baseline không thể chứng minh scope của ba trong bốn cột nên từ chối phát hành partial mapping.

Ba lỗi triển khai được sửa trong development: cache path quá dài trên Windows, giả định sai về trường `right` của OCR bbox, và dùng nhầm scope line làm leaf header. Các sửa lỗi đều là generic implementation fixes, không dùng Gold.

## 8. Giai đoạn 5 — Development của Tái dựng cấu trúc bảng

Sau khi bổ sung 12 tests dành cho reconstruction, toàn suite đạt **30/30 tests**. Các test bao phủ bảng hai cột, bảng bốn cột với hai merged parent groups, incomplete parent coverage, shifted headers, duplicate values, duplicate OCR tokens, competing paths, incomplete semantics, mapping uniqueness, isolation và integrity.

Trên cùng subset 8 trang/54 candidates:

| Kết quả smoke test | Count |
|---|---:|
| Page processing PASS | 8/8 |
| Localization PASS | 54/54 |
| Column/header reconstruction PASS | 54/54 |
| `KEEP_VERIFIED` | 54 |
| `RECONCILE` | 0 |
| `ABSTAIN` | 0 |
| Complete value-level mappings | 120/120 |

Tái dựng cấu trúc bảng khôi phục đúng hai parent spans `[0,1]` và `[2,3]` cho bảng VNM bốn cột, nhờ đó sáu cases mà baseline OCR abstain đều hoàn thành mapping.

Một lỗi geometry được phát hiện: OCR duplicate tokens trong cùng row tạo hai column clusters giả. Sau khi thêm generic de-duplication trước clustering và regression test, final development run không còn lỗi này.

`UNKNOWN`: Subset là development-exposed; 54/54 agreement với Extracted không chứng minh Gold correctness hoặc generalization.

## 9. Giai đoạn 6 — Full inference Gold-blind trên 841 candidates

Trước full run, 30/30 unit/integrity tests và static isolation audit đều PASS. Cả hai baseline tạo đúng 841 records, 841 unique IDs và 496 `SKIP`; 84/84 source pages được xử lý thành công. Full runner kiểm tra record identity, decision domain và reconciliation invariants tại `baselines/run_full_baseline_inference.py:163-200`.

### 9.1. Decision và reconstruction coverage

| Decision | OCR và quy tắc thời gian | Tái dựng cấu trúc bảng |
|---|---:|---:|
| `SKIP` | 496 | 496 |
| `KEEP_VERIFIED` | 158 | 170 |
| `RECONCILE` | 1 | 19 |
| `ABSTAIN` | 186 | 156 |
| **Tổng** | **841** | **841** |

| Coverage trên 345 table candidates | Count | Tỷ lệ |
|---|---:|---:|
| OCR và quy tắc thời gian complete | 159 | 46,09% |
| Tái dựng cấu trúc bảng complete | 189 | 54,78% |
| Chênh lệch | +30 | +8,70 điểm % |

`OBSERVED`: Tái dựng cấu trúc bảng có reconstruction coverage cao hơn nhưng không phải superset của baseline OCR. Có 57 ca baseline OCR abstain nhưng Tái dựng cấu trúc bảng phát hành; đồng thời có 27 ca theo chiều ngược lại.

### 9.2. Chuyển trạng thái giữa hai baseline

| Transition | Count |
|---|---:|
| `SKIP → SKIP` | 496 |
| `ABSTAIN → ABSTAIN` | 129 |
| `ABSTAIN → KEEP_VERIFIED` | 39 |
| `ABSTAIN → RECONCILE` | 18 |
| `KEEP_VERIFIED → KEEP_VERIFIED` | 131 |
| `KEEP_VERIFIED → ABSTAIN` | 27 |
| `RECONCILE → RECONCILE` | 1 |

### 9.3. Failure modes

| OCR và quy tắc thời gian reason | Count |
|---|---:|
| `DATE_WITHOUT_POINT_OR_DURATION_CUE` | 137 |
| `AMBIGUOUS_TEMPORAL_HEADER_ASSIGNMENT` | 34 |
| `NO_UNIQUE_ROW_MATCH` | 8 |
| `NO_TEMPORAL_EXPRESSION` | 6 |
| `E1_TABLE_REGION_INVALID` | 1 |

| Tái dựng cấu trúc bảng reason | Count |
|---|---:|
| `DATE_WITHOUT_POINT_OR_DURATION_CUE` | 82 |
| `EMPTY_TEMPORAL_TEXT` | 33 |
| `AMBIGUOUS_HEADER_PATH` | 13 |
| `NO_TEMPORAL_EXPRESSION` | 11 |
| `NO_UNIQUE_ROW_MATCH` | 8 |
| `AMBIGUOUS_COLUMN_CLUSTERING` | 4 |
| `INSUFFICIENT_MULTI_ROW_COLUMN_EVIDENCE` | 4 |
| `E1_TABLE_REGION_INVALID` | 1 |

`INFERRED`: Structure reparse giúp khi parent semantics bị chia qua nhiều column windows, nhưng bảo thủ hơn trong một số bảng mà OCR geometry không đủ để dựng một header path duy nhất.

### 9.4. Runtime và traceability

Full run từ cache mất khoảng 19 giây. Cả 159/159 baseline OCR emissions và 189/189 structure emissions đều có source value bbox, numeric column, raw/reconstructed header evidence và canonical period. Không có `RECONCILE` thiếu source periods; không có `SKIP`/`ABSTAIN` làm đổi effective periods.

Authoritative full-run metadata, source/config/PDF/OCR hashes, runtime và output hashes nằm trong `baselines/baseline_full_inference_manifest.json`.

## 10. Giai đoạn 7 — Gold evaluation của ba phương pháp

Gold được mở sau khi M4 inference hoàn tất và có marker `INFERENCE_COMPLETE_BEFORE_GOLD_ACCESS`.

| Phương pháp | Correct trước | Correct sau | Correct correction | False correction | Recovery/92 | Abstain | Mismatch còn lại |
|---|---:|---:|---:|---:|---:|---:|---:|
| Original Extracted | 253 | 253 | 0 | 0 | 0,00% | 0 | 92 |
| OCR và quy tắc thời gian | 253 | 254 | 1 | 0 | 1,09% | 186 | 91 |
| Tái dựng cấu trúc bảng | 253 | 272 | 19 | 0 | 20,65% | 156 | 73 |
| SG-STR | 253 | 290 | 37 | 0 | 40,22% | 148 | 55 |

### 10.1. Vì sao ba phương pháp có recovery khác nhau

- **OCR và quy tắc thời gian chỉ sửa 1 lỗi:** phần lớn temporal text không nằm đầy đủ trong window của từng cột. Bare dates thiếu point/duration cue tạo 137 abstentions; 34 ca khác có nhiều header assignments.
- **Tái dựng cấu trúc bảng sửa 19 lỗi:** reconstruction phục hồi parent–child paths cho 7 HPG Q2/2026 cases và 12 VNM Q1/2025 cases, nhưng vẫn bị giới hạn bởi empty/ambiguous paths và column stability.
- **SG-STR sửa 37 lỗi:** phương pháp dùng source localization cùng header–value alignment của pipeline chính, giải quyết ba nhóm bảng ở FPT Q1/2026, FPT Q2/2026 và VNM Q2/2025. Hai kiểm tra an toàn cho phép giữ 37 corrections đồng thời chặn bốn parent-overreach errors.

Đây là diễn giải từ failure logs và Gold evaluation trong workspace, không phải dự đoán khả năng tổng quát hóa.

### 10.2. Overlap corrections

| Partition trên 92 mismatches | Count |
|---|---:|
| Cả OCR và quy tắc thời gian lẫn Tái dựng cấu trúc bảng | 1 |
| Chỉ Tái dựng cấu trúc bảng | 18 |
| Chỉ SG-STR | 37 |
| Không phương pháp nào sửa | 36 |

Exact chunk IDs và reconciliation audits nằm trong `milestone5/overlap_analysis.json`.

### 10.3. Giới hạn annotation

Gold chỉ có candidate-level period set trong `gold_provenance.evidence_periods`; không có nhãn `value_index → column → period`. Do đó có thể kết luận period set khớp Gold nhưng **không thể** dùng Gold hiện tại để chứng minh mọi value-level alignment đúng. Trạng thái này được ghi là `NOT_ANNOTATED`.

## 11. Giai đoạn 8 — Tác động lên query–candidate pairs

37 reconciled chunks xuất hiện trong 80 query–candidate pairs thuộc 30 queries.

| Pair-level outcome | Count |
|---|---:|
| Evidence-period compatibility thay đổi | 37 |
| Hard `FILTERED_TO_KEPT` | 19 |
| Hard `KEPT_TO_FILTERED` | 0 |
| Hard không đổi | 61 |
| Soft promoted | 24 |
| Soft unchanged | 48 |
| Soft demoted | 8 |

Trong 19 pairs được Hard giữ mới có 10 Gold pairs và 9 non-Gold pairs. Non-Gold membership không tự động đồng nghĩa candidate sai; nó chỉ có nghĩa pair không thuộc Gold Evidence của query đó.

### 11.1. Vì sao 37 corrected chunks chỉ cứu 10 Gold pairs

Candidate correction và query-level rescue có mẫu số khác nhau:

- một corrected chunk có thể không xuất hiện trong Gold của bất kỳ query nào;
- cùng một chunk có thể xuất hiện trong nhiều queries nhưng chỉ là Gold cho một số query;
- temporal compatibility chỉ là một trong năm provenance fields;
- ranking còn phụ thuộc BM25 score, các field khác và tie-break.

Chi tiết đủ 80 pairs nằm trong `pair_impact.jsonl`; việc tạo in-memory SG-STR view và tính pair transitions nằm tại `run_downstream_evaluation.py:120-132` và `:278-324`.

## 12. Giai đoạn 9 — Ranking evaluation

### 12.1. Kết quả chính trên 65 candidate-answerable queries

| Method | MRR | nDCG@5 | Hit@1 | Hit@5 | Recall@5 |
|---|---:|---:|---:|---:|---:|
| BM25 | 0,570171 | 0,494653 | 0,476923 | 0,707692 | 0,589744 |
| Hard — Gold oracle | 0,902436 | 0,898866 | 0,846154 | 0,984615 | 0,969231 |
| Hard — Extracted | 0,606923 | 0,502100 | 0,569231 | 0,676923 | 0,507692 |
| Hard — OCR và quy tắc thời gian | 0,606923 | 0,502100 | 0,569231 | 0,676923 | 0,507692 |
| Hard — Tái dựng cấu trúc bảng | 0,622308 | 0,517485 | 0,584615 | 0,692308 | 0,523077 |
| Hard — SG-STR | **0,706923** | **0,607046** | **0,661538** | **0,784615** | **0,623077** |
| Soft — Gold oracle | 0,749494 | 0,737088 | 0,615385 | 0,953846 | 0,889744 |
| Soft — Extracted | 0,714640 | 0,684029 | 0,584615 | 0,923077 | 0,830769 |
| Soft — OCR và quy tắc thời gian | 0,714640 | 0,684029 | 0,584615 | 0,923077 | 0,830769 |
| Soft — Tái dựng cấu trúc bảng | 0,715922 | 0,685096 | 0,584615 | 0,923077 | 0,830769 |
| Soft — SG-STR | **0,719256** | **0,690577** | **0,584615** | **0,923077** | **0,835897** |

Hard dùng conjunction tại `src/hard_filtering/hard_filter.py:29-92`. Soft dùng `lambda=0,5`, equal field weights và tie-break cố định tại `src/soft_reranking/soft_reranker.py:46-122` và `config.py:47-53`. Metric aggregation và conditional view nằm tại `src/evaluation/ranking_metrics.py:516-619`.

### 12.2. Gold-pair survival

| Method | Survived | Filtered |
|---|---:|---:|
| Gold oracle | 97/97 | 0 |
| Extracted | 49/97 | 48 |
| OCR và quy tắc thời gian | 49/97 | 48 |
| Tái dựng cấu trúc bảng | 50/97 | 47 |
| SG-STR | 59/97 | 38 |

### 12.3. Diễn giải

`OBSERVED`: SG-STR cải thiện rõ hơn trong Hard filtering vì một thay đổi temporal compatibility có thể chuyển pair trực tiếp từ filtered sang kept. Soft reranking trộn BM25 với provenance nên cùng thay đổi chỉ điều chỉnh score tương đối; vì vậy metric tăng nhỏ hơn.

`OBSERVED`: Không có phương pháp nào tạo reciprocal-rank degradation trên benchmark hiện tại. Tuy nhiên đây là in-sample observation, không chứng minh mọi non-Gold promotion đều vô hại.

## 13. Giai đoạn 10 — Ablation và vai trò của hai kiểm tra an toàn

| Variant | Reconcile | Corrected mismatch | False correction | Hard MRR | Soft MRR |
|---|---:|---:|---:|---:|---:|
| Extracted | 0 | 0 | 0 | 0,606923 | 0,714640 |
| Không có hai kiểm tra an toàn | 41 | 37 | 4 | 0,706923 | 0,719256 |
| Chỉ kiểm tra xung đột kỳ thời gian | 37 | 37 | 0 | 0,706923 | 0,719256 |
| Chỉ kiểm tra phạm vi tiêu đề cha | 37 | 37 | 0 | 0,706923 | 0,719256 |
| SG-STR final với cả hai kiểm tra | 37 | 37 | 0 | 0,706923 | 0,719256 |

`OBSERVED`: Trên failure pattern hiện có, từng gate riêng đều chặn đủ bốn false corrections và cho cùng aggregate ranking metrics với final. Hai gate được giữ trong đặc tả vì chúng bảo vệ hai bất biến khác nhau.

### 13.1. Vì sao safety không nhất thiết thể hiện qua MRR

Bốn false corrections của phiên bản không có safety gate không làm thay đổi các Gold ranking metrics được báo cáo. Nguyên nhân là candidate có thể không phải Gold cho query, không nằm ở vị trí ảnh hưởng reciprocal rank hoặc còn bị quyết định bởi provenance fields khác. Do đó MRR không thay thế candidate-level false-correction audit.

Chi tiết ablation nằm trong `ablation_summary.json` và `ablation_decisions.jsonl`. Variants được tạo Gold-blind từ cùng source evidence; Gold chỉ được mở sau khi outputs được ghi và hash (`run_downstream_evaluation.py:135-191`).

## 14. Failure modes cuối cùng của SG-STR

| Diagnostic category | Tổng | Vốn đúng | Mismatch |
|---|---:|---:|---:|
| `NO_DURATION_PARENT_FOR_POINT_ENDPOINTS` | 105 | 84 | 21 |
| `NO_DURATION_PARENT_FOR_YEAR_HEADERS` | 21 | 0 | 21 |
| `YTD_PARENT_WITHOUT_QUARTER` | 10 | 0 | 10 |
| `NO_UNIQUE_ROW_MATCH` | 8 | 5 | 3 |
| `INCOMPLETE_PARENT_GROUP_COVERAGE` | 4 | 4 | 0 |
| **Tổng** | **148** | **93** | **55** |

`INFERRED`: Điểm nghẽn coverage lớn nhất là thiếu duration parent hoặc temporal hypothesis đầy đủ trong machine evidence, không phải bằng chứng rằng PDF nguồn thực sự mơ hồ.

## 15. Hình minh họa và cách sử dụng

Các hình nằm trong `figures/`, mỗi hình có bản PNG và PDF:

| Hình | Nội dung | Mục đích chính |
|---|---|---|
| `00_rq1_research_story_dashboard` | Tổng hợp RQ1a–RQ1c | Slide tổng quan |
| `01_rq1a_rq1b_rq1c_ranking_heatmap` | So sánh ranking metrics | So sánh các giai đoạn RQ1 |
| `02_hard_gold_pair_survival` | Gold pairs sống sót qua Hard | Hiệu quả lọc |
| `03_candidate_temporal_recovery` | 1/19/37 corrections | So sánh ba phương pháp |
| `04_correct_correction_overlap` | Giao corrections | Complementarity |
| `05_sgstr_chunk_to_pair_impact` | 37 chunks → 80 pairs → 10 Gold rescues | Giải thích khác biệt cấp chunk/pair |
| `06_c7_c8_safety_vs_mrr` | Safety và ranking | MRR không phản ánh hết false corrections |
| `07_abstain_failure_modes` | Nguyên nhân abstain | Phân tích hạn chế |
| `08_document_level_recovery` | Recovery theo tài liệu | Độ tập trung của corrections |

Nguồn và hash của các hình nằm trong `figures/figure_manifest.json`; script tái sinh là `plot_rq1c_figures.py`.

## 16. Threats to validity và những điều chưa thể khẳng định

1. `UNKNOWN`: Không có PDF/query holdout độc lập; tám PDF hiện tại đều đã tham gia khảo sát hoặc phát triển.
2. `UNKNOWN`: Gold không có alignment cấp giá trị, nên chưa xác minh được từng value đã nối đúng column/header dù period set khớp.
3. `UNKNOWN`: Hành vi trên source thực sự ambiguous; 10 additional source cases đều determinate khi kiểm tra người.
4. `UNKNOWN`: Khả năng phục hồi 188 `EMPTY` và 41 `PARTIAL` text mismatches nằm ngoài scope hiện tại.
5. `UNKNOWN`: Khả năng khái quát của hai kiểm tra an toàn sang parent-layout mới.
6. `OBSERVED`: 148 SG-STR abstentions và 156/186 baseline abstentions cho thấy coverage còn hạn chế.
7. `OBSERVED`: Correct corrections chỉ đến từ một số tài liệu; không nên suy rộng 37/37 precision sang nguồn mới.
8. Paired bootstrap trên cùng benchmark chỉ là exploratory uncertainty, không thay thế external validation.

## 17. Bước tiếp theo hợp lệ

- Thu thập PDF độc lập có doanh nghiệp, kỳ báo cáo và layout mới; bao gồm cả bảng determinate và thực sự ambiguous.
- Chia theo tài liệu thành development, validation và test; không chia ngẫu nhiên theo chunk.
- Chỉ tối ưu trọng số localization, Soft lambda/field weights và decision thresholds trên development/validation.
- Khóa code/config/hash trước khi mở test độc lập.
- Bổ sung Gold alignment cấp `value_index → source bbox → column → header path → period` nếu muốn đánh giá correctness ở cấp giá trị.
- Đánh giá đồng thời correction, false correction, abstention, Gold-pair survival, ranking và tác động đến Coverage/Sufficiency của RQ2.

## 18. Bộ artifact giữ lại sau khi dọn dẹp

### 18.1. Mã nguồn và cấu hình

- `baselines/baseline_common.py`, `shared_e1.py`, `temporal_rules.py`;
- `baselines/b1_ocr_temporal_rules.py`, `b2_table_structure_reparse.py`;
- `baselines/run_full_baseline_inference.py` và các runner development để có thể tái kiểm tra;
- `baselines/baseline_config.json`, `b2_config.json`;
- `baselines/tests/`;
- `milestone5/run_milestone5_evaluation.py`;
- `run_downstream_evaluation.py`, `plot_rq1c_figures.py`.

### 18.2. Authoritative machine-readable outputs

- Full baseline inference: `baselines/b1_full_inference.jsonl`, `b2_full_inference.jsonl`, `b2_full_intermediates.jsonl`;
- full manifest: `baselines/baseline_full_inference_manifest.json`;
- SG-STR views và validation: `sgstr_provenance_view.jsonl`, `ablation_decisions.jsonl`, `ablation_summary.json`, `downstream_summary.json`, `pair_impact.jsonl`, `manifest.json`, `inference_manifest.json`;
- Gold/ranking evaluation: các JSON/JSONL/CSV, rankings và manifest trong `milestone5/`;
- OCR cache hợp lệ theo PDF/config hash trong `baselines/raw_ocr_cache/`;
- figures và `figures/figure_manifest.json`.

`manifest.json` và `milestone5/evaluation_manifest.json` đã được cập nhật hậu-cleanup. Danh mục output hiện hành chỉ chứa các file còn tồn tại; hash của báo cáo/derived outputs đã xóa được bảo tồn riêng trong `post_run_consolidation` và `post_evaluation_consolidation` để truy vết lịch sử. `milestone5/evaluation_manifest.json` tiếp tục được khóa bằng `evaluation_manifest.sha256`.

### 18.3. Nội dung đã loại bỏ sau khi hợp nhất

- Các báo cáo kế hoạch, unit test, development smoke, full inference, Milestone 5 và downstream riêng lẻ đã được hợp nhất vào tài liệu này.
- Development inference/intermediate outputs đã bị full 841-candidate artifacts thay thế.
- Thư mục ranking evaluation cũ chỉ chứa subset phương pháp đã bị Milestone 5 evaluation thay thế.
- Hai root-level ranking JSONL trùng byte với bản authoritative trong `milestone5/rankings/` đã được loại bỏ.

## 19. Phán quyết cuối

`OBSERVED`: Trên frozen benchmark hiện tại, SG-STR đạt recovery cao nhất, sửa đúng 37/92 table temporal mismatches, không ghi nhận false correction sau hai kiểm tra an toàn và cải thiện rõ Hard ranking so với Extracted provenance.

`INFERRED`: Selective reconciliation với quyền `ABSTAIN` phù hợp hơn forced correction trong bối cảnh OCR và cấu trúc header không ổn định.

`UNKNOWN`: Chưa có đủ bằng chứng để khẳng định các trọng số, thresholds, correction precision hoặc ranking gain sẽ giữ nguyên trên tài liệu độc lập. Bước nghiên cứu tiếp theo phải là đóng băng phương pháp và kiểm thử trên holdout mới.
