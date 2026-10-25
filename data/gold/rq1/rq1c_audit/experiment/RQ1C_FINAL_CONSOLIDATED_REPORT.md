# RQ1c — Báo cáo tổng hợp cuối cùng

## Source-Grounded Selective Temporal Reconciliation cho bảng trong báo cáo tài chính PDF tiếng Việt

## 1. Kết luận điều hành

Khảo sát dữ liệu, hai thực nghiệm khả thi — Định vị dòng số liệu gốc và Khôi phục kỳ từ cấu trúc bảng — gate bổ sung 10 ca nguồn, đánh giá toàn bộ frozen candidates và vòng sửa lỗi bằng hai kiểm tra an toàn đã hoàn tất.

**Kết quả cuối cùng được quan sát trên frozen benchmark:**

- 841 unique candidates được đánh giá lại: 345 `table_row` và 496 text candidates.
- 496 text candidates được `SKIP` vì phương pháp hiện chỉ áp dụng cho cấu trúc bảng.
- Trong 345 table candidates: 160 `KEEP_VERIFIED`, 37 `RECONCILE` và 148 `ABSTAIN`; cộng với 496 `SKIP` thành đủ 841 candidates.
- Trong 92 table-row temporal mismatches, phương pháp sửa đúng 37 ca, tương đương **40,2%**, và abstain 55 ca.
- Sau Kiểm tra xung đột kỳ thời gian và Kiểm tra phạm vi tiêu đề cha, **37/37 quyết định `RECONCILE` đều đúng theo Gold**; không có mismatch bị sửa sai và không có candidate vốn đúng bị sửa sai.
- Bốn false corrections của phiên bản V1 đều được chuyển thành `ABSTAIN(INCOMPLETE_PARENT_GROUP_COVERAGE)` mà không làm mất bất kỳ ca sửa đúng nào.

Phán quyết cuối: **phương pháp khả thi ở mức experimental prototype và đạt safety trên benchmark hiện tại, nhưng coverage còn thấp**. Kết quả chứng minh selective reconciliation có thể phục hồi một phần temporal provenance của `table_row` candidates với precision quan sát được cao. Nó chưa chứng minh khả năng xử lý 229 text mismatches, chưa đo tác động lên ranking/answer quality và chưa phải bằng chứng generalization ngoài tám PDF hiện có.

## 2. Phạm vi và các nguyên tắc bất biến

Toàn bộ công việc sử dụng repository tại `E:\DATN\Gold provenance`, Git HEAD `bd1098d93f38d663c7b7dae70529ef7f385406aa` tại thời điểm audit ban đầu.

Các bất biến được giữ xuyên suốt:

- không sửa PDF, chunks, frozen candidate pool, lock, Gold labels, matcher hoặc kết quả RQ1a/RQ1b;
- không chạy lại chunking hoặc BM25;
- không dùng query text/query periods để gán period ngược cho candidate;
- inference không đọc Gold provenance hoặc Gold relevance;
- Gold chỉ được mở sau khi inference output hoàn tất và vượt qua hash gate;
- toàn bộ script và output mới nằm trong `data/gold/rq1/rq1c_audit/experiment/`.

Frozen artifact cuối cùng vẫn có SHA-256:

- candidate pool: `52aac0c1591f3aaec1f3d5c36f58bac4158016791a1020f40198d0ff7076548f`;
- lock: `3c7d59e28443fa1f20cfd6f9a4ed6f216c736146e333970ca9faf035cfba61be`.

`rq1c_final_integrity_post.json` xác nhận `integrity_ok=true`, `pool_unchanged_from_pre=true` và `lock_unchanged_from_pre=true`.

## 3. Population và vấn đề cần giải quyết

### 3.1. Quy mô benchmark

**OBSERVED, tái tính từ artifact:**

| Thành phần | Số lượng |
|---|---:|
| PDF | 8 |
| Corpus chunks | 2.383 |
| Queries | 87 |
| Query–candidate pairs | 2.610 |
| Unique candidate chunks | 841 |
| `table_row` candidates | 345 |
| Text candidates | 496 |

Các số liệu này được tái tính từ frozen artifacts và đã được hợp nhất vào `data/gold/rq1/rq1c_audit/RQ1C_AUDIT_FINAL.md`; chúng không được hardcode làm kết quả thực nghiệm.

### 3.2. Temporal mismatch population

So sánh Extracted provenance với Gold cho thấy 322/841 unique candidates có temporal mismatch:

| Loại mismatch | Số lượng | Chunk type chủ yếu |
|---|---:|---|
| `EMPTY` | 188 | 188 text |
| `PARTIAL` | 41 | 41 text |
| `REPRESENTATION` | 93 | 92 table, 1 text |
| **Tổng** | **322** | 229 text, 93 representation |

RQ1c prototype trong báo cáo này tập trung vào **92 `table_row` REPRESENTATION mismatches**, vì nhóm này có row/value/bbox và có thể quay lại cấu trúc bảng trong PDF. Nó không tuyên bố phục hồi 188 EMPTY hoặc 41 PARTIAL text chunks.

### 3.3. Ảnh hưởng tiềm năng đến matcher

**OBSERVED:** Hard Extracted loại 48 Gold query–chunk pairs thuộc 40 unique chunks mà Hard Gold vẫn giữ. Trong đó 39/48 là temporal-only về logic matcher; 9/48 còn mismatch `statement_type` và không thể được cứu chỉ bằng temporal reconciliation.

Matcher chuẩn hóa provenance tại `src/utils/provenance_matching.py:202-239`; scalar fields như `statement_type` dùng normalized exact compatibility, còn `evidence_periods` được so bằng semantic period keys. Vì vậy 39/48 chỉ là **oracle diagnostic opportunity**, không phải số pair mà prototype đã chứng minh sẽ phục hồi trong ranking.

## 4. Phương pháp thực nghiệm

Phương pháp nhận một candidate đã được truy hồi và PDF nguồn, sau đó thực hiện sáu bước:

| Bước | Chức năng | Kết quả an toàn |
|---|---|---|
| 1 | Chỉ nhận `table_row` | Non-table → `SKIP` |
| 2 — Định vị dòng số liệu gốc | Định vị source row và table region | Không có unique match → `ABSTAIN` |
| 3 — Khôi phục kỳ từ cấu trúc bảng | Căn value với child header, parent header và period | Hypothesis thiếu → `ABSTAIN` |
| 4 — Kiểm tra phạm vi tiêu đề cha | Kiểm tra parent-group coverage | Coverage thiếu → `ABSTAIN(INCOMPLETE_PARENT_GROUP_COVERAGE)` |
| 5 — Kiểm tra xung đột kỳ thời gian | Kiểm tra parent có ghi đè child RANGE rõ ràng không | Xung đột thiếu bằng chứng → `ABSTAIN(CHILD_PARENT_PERIOD_CONFLICT)` |
| 6 | So source-derived periods với extracted periods | Bằng nhau → `KEEP_VERIFIED`; khác → `RECONCILE` |

### 4.1. Định vị dòng số liệu gốc — Source Row and Table Localization

Định vị dòng số liệu gốc so từng OCR line với candidate bằng bbox, normalized row label, ordered numeric values và table title. Hàm định vị nằm tại `data/gold/rq1/rq1c_audit/experiment/run_rq1c.py:184-243`. Score sử dụng trong prototype:

\[
S = 0.25B + 0.30L + 0.40V + 0.05T
\]

Trong đó `B` là vertical bbox agreement, `L` là row-label similarity, `V` là ordered numeric-value similarity và `T` là table-title similarity. Một row chỉ được nhận khi đạt threshold thành phần, tổng score và margin với phương án thứ hai; table region còn phải chứa row đã chọn.

### 4.2. Khôi phục kỳ từ cấu trúc bảng — Header–Value–Period Alignment

Khôi phục kỳ từ cấu trúc bảng ưu tiên period candidates thuộc table region, sau đó mới dùng bounded upward search (`run_rq1c.py:313-361`). Parent assignment ban đầu chia child columns theo midpoint giữa detected parent centers (`run_rq1c.py:364-379`). Period được tạo từ child/parent structure tại `run_rq1c.py:382-407`; toàn bộ alignment và completeness gate nằm tại `run_rq1c.py:410-482`.

Canonical periods được so theo semantic identity thay vì raw label. Parser chuẩn hóa label tại `src/parsing/evidence_period_parser.py:41-76`, xử lý hierarchical table header tại `src/parsing/evidence_period_parser.py:79-101`, và matcher tạo semantic period key tại `src/utils/provenance_matching.py:186-199`.

### 4.3. Decision policy V1

Unified runner gán `SKIP`, `ABSTAIN`, `KEEP_VERIFIED` hoặc `RECONCILE` tại `run_rq1c.py:898-944`. Chỉ `RECONCILE` thay đổi final period set; `ABSTAIN` giữ extracted periods ban đầu.

Pha inference ghi marker `INFERENCE_COMPLETE_BEFORE_GOLD_ACCESS` trong manifest tại `run_rq1c.py:1087-1114`. Evaluator kiểm tra marker, script hash và output hashes tại `run_rq1c.py:1117-1130`; Gold chỉ được mở tại `run_rq1c.py:1151`.

### 4.4. Hai safety constraints cuối cùng

#### Kiểm tra phạm vi tiêu đề cha — Parent-group coverage phải đầy đủ

`c8_parent_group_coverage()` tại `run_rq1c.py:789-831` yêu cầu:

- không để child column nào thiếu parent khi parent semantics đang được dùng;
- mỗi parent group phải liên tục theo thứ tự cột;
- một parent duy nhất không được ngoại suy qua nhiều explicit child-range groups nếu nó chỉ khớp một phần các group đó.

#### Kiểm tra xung đột kỳ thời gian — Không ghi đè child RANGE rõ khi thiếu bằng chứng nguồn

Direct child RANGE được phục hồi độc lập tại `run_rq1c.py:749-766`. Parent chỉ được override khi có independently verified scope geometry từ ruled/merged cells; bbox của nhãn parent và midpoint assignment không được xem là đủ (`run_rq1c.py:768-787`). Xung đột được kiểm tra tại `run_rq1c.py:833-864`.

Kiểm tra phạm vi tiêu đề cha chạy trước Kiểm tra xung đột kỳ thời gian. Nếu một gate thất bại, quyết định chuyển thành `ABSTAIN` và final period set giữ nguyên extracted periods (`run_rq1c.py:914-944`). Hai ràng buộc có self-check tách biệt tại `run_rq1c.py:866-895`.

## 5. Chuỗi thực nghiệm

### 5.1. Development feasibility — 4 ca A–D

Bốn ca được lấy từ các case S5 đã kiểm tra nguồn, nên đây là development examples chứ không phải held-out test set.

| Thành phần | Kết quả |
|---|---:|
| Định vị dòng số liệu gốc unique source row + table region | 4/4 PASS |
| Khôi phục kỳ từ cấu trúc bảng complete period alignment | 4/4 PASS |
| Exact canonical period set so với S5 | 4/4 |

Các ca bao phủ repeated YEAR với Q2/YTD parent groups, repeated point endpoints với Q2/H1 hierarchy, balance-sheet POINT control và một hierarchical H1 control vốn đã đúng.

**OBSERVED:** Định vị dòng số liệu gốc và Khôi phục kỳ từ cấu trúc bảng có khả năng kỹ thuật để quay lại source row, phân biệt các cột có cùng year/endpoint bằng parent hierarchy và bảo vệ POINT control.

**Giới hạn:** kết quả 4/4 không phải ước lượng generalization vì case đã được dùng trong development.

### 5.2. Gate bổ sung — 10 ca nguồn mới

Gate dùng 10 ca không trùng A–D: 5 temporal mismatches và 5 matched controls.

| Chỉ số | Kết quả |
|---|---:|
| Định vị dòng số liệu gốc | 10/10 |
| Khôi phục kỳ từ cấu trúc bảng phát hành complete period set | 7/10 |
| Khôi phục kỳ từ cấu trúc bảng exact so với PDF trong các ca đã phát hành | 7/7 |
| Mismatch sửa đúng | 2/5 |
| Mismatch safe abstain | 3/5 |
| Matched controls giữ đúng | 5/5 |
| Wrong period emission | 0 |

Ba abstentions là machine-evidence coverage failures: OCR gộp token quarter, inline half-year cue không được nhận thành parent, hoặc parent nằm ngoài local search window. Kiểm tra người cho thấy 10/10 PDF đều determinate; do đó gate này chưa chứa source thật sự ambiguous.

**OBSERVED:** phương pháp có xu hướng bảo thủ khi detector thiếu tín hiệu.

**INFERRED:** hạn chế chính là recall của parent detection/search, không phải khả năng biểu diễn canonical period sau khi cấu trúc đúng đã được tìm thấy.

### 5.3. Full-candidate V1 — phát hiện failure mode

V1 chạy trên 841 unique candidates; 345 table rows nằm trên 84 unique PDF pages được OCR và xử lý.

| Decision V1 | Số lượng |
|---|---:|
| `SKIP` | 496 |
| `KEEP_VERIFIED` | 160 |
| `RECONCILE` | 41 |
| `ABSTAIN` | 144 |

Trên 92 table mismatches, V1 sửa đúng 37 và abstain 55; không mismatch nào bị sửa sang một period set sai. Tuy nhiên, V1 sửa sai 4/253 table candidates vốn đúng.

**PDF_VERIFIED:** bốn lỗi cùng nằm tại trang 5 của `HPG_Baocaotaichinh_Q2_2025_Congtyme.pdf`. PDF có bốn cột Q2 2025, Q2 2024, H1 2025 và H1 2024. Child detector đã giữ đúng cả Q2/H1, nhưng chỉ phát hiện một parent `QUÝ II`; midpoint assignment mở rộng parent đó sang cả bốn cột và `period_from_source()` ưu tiên parent semantics. Kết quả H1 bị ghi đè thành Q2.

Failure mode này dẫn trực tiếp đến đặc tả Kiểm tra xung đột kỳ thời gian và Kiểm tra phạm vi tiêu đề cha.

### 5.4. Full-candidate sau Kiểm tra xung đột kỳ thời gian và Kiểm tra phạm vi tiêu đề cha — kết quả cuối

Kiểm tra xung đột kỳ thời gian và Kiểm tra phạm vi tiêu đề cha được áp dụng Gold-blind trong cùng unified inference flow với Định vị dòng số liệu gốc và Khôi phục kỳ từ cấu trúc bảng. Chỉ sau khi source evidence và final decisions được ghi, hash và khóa bằng manifest, evaluator mới đọc Gold (`run_rq1c.py:1057-1151`).

| Decision | V1 | Kiểm tra xung đột kỳ thời gian và Kiểm tra phạm vi tiêu đề cha cuối | Thay đổi |
|---|---:|---:|---:|
| `SKIP` | 496 | **496** | 0 |
| `KEEP_VERIFIED` | 160 | **160** | 0 |
| `RECONCILE` | 41 | **37** | -4 |
| `ABSTAIN` | 144 | **148** | +4 |
| **Tổng** | **841** | **841** | 0 |

Trong 201 table candidates vốn đủ điều kiện đi qua safety layer, Kiểm tra phạm vi tiêu đề cha pass 197 và fail 4. Kiểm tra xung đột kỳ thời gian được đánh giá trên 197 ca còn lại và không tạo thêm abstention trên dữ liệu thực.

## 6. Kết quả cuối trên 92 table mismatches

| Outcome | Số lượng | Tỷ lệ trên 92 |
|---|---:|---:|
| Correctly reconciled | **37** | **40,2%** |
| Abstained | **55** | **59,8%** |
| Reconciled wrong | **0** | **0%** |
| Kept unresolved | **0** | **0%** |

37 ca sửa đúng phân bố:

- VNM Q2/2025 hợp nhất: 17;
- FPT Q1/2026 hợp nhất: 10;
- FPT Q2/2026 công ty mẹ: 10.

**OBSERVED:** selective correction precision trên các `RECONCILE` cuối là 37/37 trong benchmark này. Correction coverage là 37/92; 55 mismatches còn lại không được sửa vì phương pháp abstain.

Không được diễn giải 37/37 thành precision kỳ vọng trên tài liệu mới hoặc tập ngoài benchmark.

## 7. Kiểm tra riêng bốn false corrections

Bốn chunk:

1. `HPG_Baocaotaichinh_Q2_2025_Congtyme_p0005_table_001`
2. `HPG_Baocaotaichinh_Q2_2025_Congtyme_p0005_table_002`
3. `HPG_Baocaotaichinh_Q2_2025_Congtyme_p0005_table_003`
4. `HPG_Baocaotaichinh_Q2_2025_Congtyme_p0005_table_006`

đều thay đổi từ:

```text
RECONCILE(SOURCE_PERIODS_DIFFER_FROM_EXTRACTED)
```

thành:

```text
ABSTAIN(INCOMPLETE_PARENT_GROUP_COVERAGE)
```

Kiểm tra phạm vi tiêu đề cha nhận diện một parent chỉ khớp hai cột Q2 nhưng đã bị ngoại suy sang hai explicit H1 child columns. Khi abstain, period gốc được giữ nên final output của cả bốn chunk tiếp tục đúng.

| Safety metric | V1 | Sau Kiểm tra xung đột kỳ thời gian và Kiểm tra phạm vi tiêu đề cha |
|---|---:|---:|
| Correct table candidates bị reconcile | 4 | **0** |
| False corrections | 4 | **0** |
| Wrong period emissions trên table candidates | 4 | **0** |
| Correct mismatch reconciliations | 37 | **37** |

**OBSERVED:** Kiểm tra phạm vi tiêu đề cha loại bỏ toàn bộ lỗi quan sát được mà không làm giảm correction recall trên 92 mismatches.

**INFERRED:** cải thiện quan sát được đến trực tiếp từ Kiểm tra phạm vi tiêu đề cha. Chưa thể định lượng đóng góp độc lập của Kiểm tra xung đột kỳ thời gian vì các conflict thực đều bị Kiểm tra phạm vi tiêu đề cha chặn trước.

## 8. Phân tích abstain cuối cùng

| Diagnostic category | Tổng | Vốn đúng | Mismatch | Classification |
|---|---:|---:|---:|---|
| `NO_DURATION_PARENT_FOR_POINT_ENDPOINTS` | 105 | 84 | 21 | INFERRED từ Khôi phục kỳ từ cấu trúc bảng evidence |
| `NO_DURATION_PARENT_FOR_YEAR_HEADERS` | 21 | 0 | 21 | INFERRED từ Khôi phục kỳ từ cấu trúc bảng evidence |
| `YTD_PARENT_WITHOUT_QUARTER` | 10 | 0 | 10 | INFERRED từ Khôi phục kỳ từ cấu trúc bảng evidence |
| `NO_UNIQUE_ROW_MATCH` | 8 | 5 | 3 | OBSERVED Định vị dòng số liệu gốc outcome |
| `INCOMPLETE_PARENT_GROUP_COVERAGE` | 4 | 4 | 0 | OBSERVED Kiểm tra phạm vi tiêu đề cha outcome, PDF_VERIFIED source pattern |
| **Tổng** | **148** | **93** | **55** | |

Ở mức coarse reason, ba dòng temporal đầu được ghi là `TEMPORAL_HYPOTHESIS_INCOMPLETE` với tổng 136 cases. Việc tách chúng thành diagnostic categories chỉ sử dụng child-header type trong frozen inference output, không dùng Gold; logic hiện nằm trong unified runner tại `run_rq1c.py:1133-1144`.

Điểm nghẽn recall lớn nhất là thiếu duration parent cho endpoint/year headers. Đây chủ yếu là machine-evidence insufficiency, không phải bằng chứng rằng PDF nguồn thật sự mơ hồ.

## 9. Separation, integrity và tái lập

### 9.1. Định vị dòng số liệu gốc và Khôi phục kỳ từ cấu trúc bảng full inference

- Input: frozen candidate records + source PDFs.
- Không truyền query fields hoặc Gold vào Định vị dòng số liệu gốc và Khôi phục kỳ từ cấu trúc bảng.
- Đã xử lý 84 trang; output gồm 841 decisions và 345 source-evidence records chứa cả Định vị dòng số liệu gốc lẫn Khôi phục kỳ từ cấu trúc bảng.
- Không có page-processing error.
- Runtime quan sát được ở lần chạy cuối: khoảng 425,804 giây cho full Định vị dòng số liệu gốc và Khôi phục kỳ từ cấu trúc bảng inference trên môi trường hiện tại.

### 9.2. Unified final inference

- `run_rq1c.py --phase infer` có thể chạy trực tiếp candidate + PDF qua toàn bộ chuỗi quy tắc SG-STR.
- Bộ output hiện tại được tạo lại trực tiếp từ frozen candidates + source PDFs qua 84 trang; inference không đọc Gold.
- `rq1c_source_evidence.jsonl` SHA-256: `3ef21efae3066ff0de944469ac400dada376c3c4a3a8c7828c638fbc3d60d9f0`.
- `rq1c_final_decisions.jsonl` SHA-256: `85a332ae13844a1067f10ac3538dd394df5f98f26d064486d0f323141a41fb7a`.
- `rq1c_final_evaluation.csv` SHA-256: `07f2d1b606aa1a421b8d0aa48e4542a3f6952d34681a6a571279ca50e961a893`.

Evaluator kiểm tra phase marker, unified script hash và inference hashes tại `run_rq1c.py:1117-1130`; Gold chỉ được mở sau gate tại `run_rq1c.py:1151`.

## 10. Những gì đã xác minh và chưa xác minh

### Đã xác minh

- **OBSERVED:** Định vị dòng số liệu gốc định vị đúng 4/4 development cases và 10/10 additional source cases.
- **OBSERVED:** Khôi phục kỳ từ cấu trúc bảng tạo exact period set cho 4/4 development cases và 7/7 ca được phát hành trong gate 10.
- **OBSERVED:** full run bao phủ đủ 841/841 candidates và 345/345 table candidates.
- **OBSERVED:** 37/92 table mismatches được sửa đúng.
- **OBSERVED:** sau Kiểm tra xung đột kỳ thời gian và Kiểm tra phạm vi tiêu đề cha không có false correction hoặc wrong period emission trong benchmark.
- **PDF_VERIFIED:** bốn false corrections V1 có chung lỗi incomplete parent coverage; Kiểm tra phạm vi tiêu đề cha chặn đúng cả bốn.
- **OBSERVED:** frozen pool, lock và V1 inference inputs không thay đổi.

### Chưa xác minh

- **UNKNOWN:** generalization trên PDF ngoài tám tài liệu hiện tại.
- **UNKNOWN:** tác động độc lập của Kiểm tra xung đột kỳ thời gian trên source có parent scope geometry đầy đủ nhưng child RANGE thực sự bị OCR/parse sai.
- **UNKNOWN:** hành vi trên PDF thật sự ambiguous; 10 source-reviewed gate cases đều determinate đối với người kiểm tra.
- **UNKNOWN:** khả năng phục hồi 188 EMPTY và 41 PARTIAL text mismatches.
- **UNKNOWN:** tác động cuối lên hard-filter recall, soft-ranking, Gold survival, answer correctness và evidence sufficiency.
- **UNKNOWN:** độ ổn định qua nhiều OCR runs, cấu hình OCR khác, median runtime hoặc p95 latency.

## 11. Threats to validity

1. Bốn development cases A–D đã tham gia phát triển, nên kết quả 4/4 không phải held-out evidence.
2. Gate 10 ca được source-review nhưng vẫn là sample có chủ đích và không chứa human-ambiguous PDF.
3. Kiểm tra xung đột kỳ thời gian và Kiểm tra phạm vi tiêu đề cha được đánh giá trên cùng frozen Định vị dòng số liệu gốc và Khôi phục kỳ từ cấu trúc bảng evidence đã dùng để phát hiện failure mode V1; kết quả safety cần được xác nhận trên một tập mới trước khi tuyên bố generalization.
4. Gold chỉ dùng hậu kiểm đúng quy trình, nhưng các metric vẫn đo agreement với benchmark Gold, không tự động tương đương answer-level correctness.
5. Final correction precision 37/37 có mẫu nhỏ và chỉ áp dụng cho `table_row` candidates.
6. Kiểm tra xung đột kỳ thời gian hiện yêu cầu verified scope geometry mà V1 chưa phát ra; vì vậy override một explicit child RANGE đang được xử lý rất bảo thủ.

## 12. Kết luận nghiên cứu

**OBSERVED:** Source-grounded temporal reconciliation khả thi cho một phần table-row mismatches. Sau khi bổ sung Kiểm tra xung đột kỳ thời gian và Kiểm tra phạm vi tiêu đề cha, prototype giữ được 37 ca sửa đúng, chặn cả bốn false corrections V1 và không tạo wrong emission trên benchmark hiện tại.

**INFERRED:** thiết kế selective/abstaining phù hợp hơn forced reconciliation. Rủi ro lớn nhất không còn là parent override đã biết mà là coverage thấp của parent detection và temporal hypothesis construction.

**Phán quyết:** có thể chuyển sang giai đoạn thiết kế evaluation chính thức hoặc held-out validation, nhưng chưa nên dùng output này để ghi đè frozen candidate pool hay tuyên bố cải thiện RQ1c end-to-end. Bước tiếp theo hợp lệ phải giữ nguyên Kiểm tra xung đột kỳ thời gian và Kiểm tra phạm vi tiêu đề cha, đóng băng implementation, xây dựng tập test độc lập—đặc biệt gồm source thật sự ambiguous—và đo thêm ranking/Gold survival cùng Coverage/Sufficiency của RQ2.

## 13. Artifact index

### Báo cáo cuối

- `RQ1C_FINAL_CONSOLIDATED_REPORT.md` — tài liệu tổng hợp này.

### Script

- `run_rq1c.py` — unified inference cho toàn bộ chuỗi quy tắc SG-STR, hash gate và post-hoc evaluation.

### Final outputs

- `rq1c_source_evidence.jsonl`
- `rq1c_final_decisions.jsonl`
- `rq1c_final_manifest.json`
- `rq1c_final_evaluation.csv`
- `rq1c_final_summary.json`
- `rq1c_final_evidence.json` — hợp nhất các bảng evidence/evaluation nhỏ theo section, giữ nguyên schema, record và SHA-256 gốc.
- `rq1c_final_integrity_pre.json`
- `rq1c_final_integrity_post.json`

Audit P0/S1–S6, rules và manifest của các nguồn trung gian đã được hợp nhất vào `../RQ1C_AUDIT_FINAL.md`. Các output `rq1c_*` ở trên là bộ máy đọc được duy nhất được giữ; khi trích dẫn kết quả cuối, ưu tiên số liệu sau Kiểm tra xung đột kỳ thời gian và Kiểm tra phạm vi tiêu đề cha trong báo cáo này.
