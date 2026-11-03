# RQ2 — Đặc tả sơ bộ Evidence Sufficiency Metrics

**Trạng thái:** DRAFT IMPLEMENTATION SPECIFICATION — chưa freeze K, Gold support hoặc protocol đánh giá chính thức  
**Ngày:** 2026-10-26  
**Phạm vi:** nền tảng metric và validation; không chứa kết quả thực nghiệm RQ2

## 1. Mục tiêu

RQ2 đánh giá liệu một ranking có đưa vào Top-k một **tập bằng chứng đủ** để bao phủ toàn bộ các đơn vị bằng chứng bắt buộc của truy vấn hay không. Khác với RQ1, đơn vị đánh giá chính không phải một chunk riêng lẻ mà là tập chunk ở phần đầu ranking.

Đặc tả này định nghĩa:

- `Evidence-unit Coverage@k`;
- `Sufficiency@k`;
- `Pool Sufficiency Rate`;
- `First Sufficient Rank` dùng cho chẩn đoán.

Module phải dùng được cho BM25, Hard/Soft Extracted và Hard/Soft SG-STR mà không hardcode tên phương pháp.

Đặc tả tách hai lớp đo lường: (1) chunk membership trong Gold support set và (2) bằng chứng thực sự dùng được sau khi xét provenance/alignment hiệu lực. Lớp thứ hai bị khóa cho đến khi temporal source eligibility được tạo và freeze bằng quy trình method-isolated; draft hiện tại không được phép chạy official benchmark.

## 2. Trạng thái dữ liệu và điều kiện phát hành

Các yêu cầu truy vấn và exclusions đã freeze, nhưng support mapping chưa freeze. Manifest hiện hành ghi:

```text
query_requirements_final = true
exclusions_final = true
support_mapping_final = false
evaluation_ready = false
whole_RQ2_gold_final = false
```

Do đó implementation hiện chỉ được kiểm thử bằng synthetic fixtures. Official evaluation phải fail closed cho đến khi cả năm cờ trên là `true`, support mapping không còn `null` và toàn bộ dữ liệu vượt qua validation.

`human_support_sets` trong `support_annotation/unit_support_draft.jsonl` là dữ liệu đang làm việc, không phải Gold support chính thức. Evaluator không tự đổi `null` thành `[]`, không tự dùng trường `support_sets` gợi ý thay cho lựa chọn của con người và không suy support từ RQ1 relevance/ranking.

## 3. Ký hiệu

Với truy vấn hợp lệ \(q\):

- \(R(q)\): tập required evidence units của \(q\);
- \(G_{repr}(q,u)=\{S_1,S_2,\ldots,S_m\}\): các minimal support sets tự đủ trong frozen candidate representation của unit \(u\);
- \(G_{src}(q,u)\): các minimal source-eligible sets được PDF adjudication xác nhận sẽ đủ nếu những điều kiện provenance/alignment ghi kèm được khôi phục đúng; ánh xạ này độc lập với phương pháp;
- mỗi \(S_i\) là một tập chunk IDs cần xuất hiện đồng thời;
- \(T_M(q,k)\): các chunk IDs thực sự xuất hiện trong tối đa k vị trí đầu của ranking do phương pháp \(M\) trả về;
- \(P(q)\): toàn bộ frozen BM25 Top-30 candidate pool của \(q\).
- \(A_M(q,u,c)\): chỉ báo output hiệu lực của phương pháp \(M\) đối với chunk \(c\) thỏa các ràng buộc provenance/alignment bắt buộc của unit \(u\). Giá trị này phải được kiểm tra từ output phương pháp; không được suy bằng Gold/query period trong inference.

Các support sets có ngữ nghĩa OR giữa các nhóm và AND trong một nhóm. Ví dụ:

```json
{
  "support_sets": [
    ["A"],
    ["B", "C"]
  ]
}
```

Unit được bao phủ nếu có `A`, hoặc có đồng thời `B` và `C`. Chỉ có `B` hoặc chỉ có `C` không tạo full coverage.

## 4. Unit coverage

Hàm chỉ báo một unit được bao phủ:

\[
C(q,u,k;M)=
\begin{cases}
1, & \exists S \in G_{repr}(q,u): S \subseteq T_M(q,k) \\
0, & \text{ngược lại.}
\end{cases}
\]

Quy tắc:

- `support_sets=[]` là hợp lệ và luôn cho kết quả không được bao phủ;
- `support_sets=null` là unresolved và làm validation thất bại;
- support set rỗng bên trong, ví dụ `[[]]`, là không hợp lệ;
- chunk lặp trong cùng support set là không hợp lệ;
- hai alternative sets trùng nhau, kể cả khác thứ tự, là không hợp lệ;
- mọi chunk trong support set phải thuộc frozen pool của đúng query;
- nhãn `PARTIAL` không tự tạo một support set đầy đủ.

Implementation: `is_unit_covered` và `validate_support_sets` trong `data/output/rq2/metrics_foundation/rq2_sufficiency.py`.

### 4.1. Hai lớp coverage

Công thức \(C\) phía trên là **membership coverage**: nó chỉ kiểm tra thành viên chunk trong Top-k. Chỉ số này hữu ích để chẩn đoán candidate generation và ranking nhưng không phát hiện trường hợp chunk có đúng số liệu mà provenance hiệu lực vẫn sai/thiếu.

Đối với so sánh các phương pháp provenance, dùng **usable coverage**:

\[
C_{usable}(q,u,k;M)=1
\]

khi tồn tại \(S \in G_{src}(q,u)\) sao cho mọi \(c \in S\) đều nằm trong \(T_M(q,k)\), output phương pháp thỏa mọi điều kiện nguồn ghi kèm và \(A_M(q,u,c)=1\). Ngược lại nhận 0. Coverage@k và Sufficiency@k method-aware thay \(C\) bằng \(C_{usable}\).

Hai ánh xạ Gold vẫn độc lập với phương pháp. `SOURCE_VERIFIED` không đồng nghĩa `REPRESENTATION_FULL`; PDF xác nhận nguồn đúng có thể đưa nhóm vào \(G_{src}\), nhưng không đưa nhóm đó vào \(G_{repr}\) và không tự làm \(A_M=1\). Candidate `PARTIAL` do thiếu kỳ chỉ usable khi output phương pháp khôi phục đúng điều kiện kỳ/alignment đã annotate. Schema của \(G_{src}\) phải lưu cả chunk set và điều kiện thiếu; chỉ lưu danh sách chunk là chưa đủ.

`rq2_sufficiency.py` nhận \(G_{src}\), ánh xạ value-level của output phương pháp và tính \(A_M\) bằng `is_source_set_effective`, `is_unit_usable` và `aggregate_usable_rq2_metrics`. So khớp bắt buộc đúng `value_index`, `raw_value` và canonical period; `ABSTAIN` không được nâng thành `EFFECTIVE_FULL`. Official method-aware evaluation vẫn fail closed cho đến khi source-eligible Gold được rà toàn bộ/freeze và manifest bật thêm `source_eligibility_final=true`, `usable_evaluation_ready=true`.

## 5. Evidence-unit Coverage@k

Với truy vấn \(q\):

\[
Coverage@k(q;M)=
\frac{\sum_{u \in R(q)} C(q,u,k;M)}{|R(q)|}.
\]

Khoảng giá trị là \([0,1]\). Query hợp lệ phải có ít nhất một required unit.

Aggregate chính là macro-average theo query:

\[
MacroCoverage@k(M,Q)=
\frac{1}{|Q|}\sum_{q \in Q} Coverage@k(q;M).
\]

Mỗi query có trọng số bằng nhau, không phụ thuộc số required units. Đây không phải micro-average theo tổng số units.

## 6. Sufficiency@k

\[
Sufficiency@k(q;M)=
\prod_{u \in R(q)} C(q,u,k;M).
\]

Tương đương, query nhận 1 chỉ khi **mọi** required units đều được bao phủ đầy đủ; nếu thiếu một unit thì nhận 0. Không dùng majority rule hoặc partial coverage để kết luận sufficient.

Aggregate:

\[
SufficiencyRate@k(M,Q)=
\frac{1}{|Q|}\sum_{q \in Q} Sufficiency@k(q;M).
\]

## 7. Pool Sufficiency Rate

Pool sufficiency dùng toàn bộ frozen pool, không dùng ranking sau Hard/Soft:

\[
PoolSufficient(q)=1
\iff
\forall u \in R(q),\exists S \in G_{repr}(q,u):S\subseteq P(q).
\]

\[
PoolSufficiencyRate(Q)=
\frac{1}{|Q|}\sum_{q \in Q}PoolSufficient(q).
\]

Metric này phân biệt giới hạn candidate generation khỏi giới hạn ranking. `POOL_SUFFICIENT` không đồng nghĩa với “candidate-answerable” của RQ1, vì hai khái niệm dùng nhãn và điều kiện khác nhau.

## 8. First Sufficient Rank

\[
FirstSufficientRank(q;M)=
\min\{k:Sufficiency@k(q;M)=1\}.
\]

Nếu ranking hiện có không đạt đủ tại bất kỳ prefix nào, kết quả là `null`/`None`. Các query thất bại vẫn được giữ trong chẩn đoán; không tự loại chúng để tạo một giá trị trung bình thiên lệch.

Đặc tả hiện chưa định nghĩa aggregate chính cho First Sufficient Rank. Nếu sau này báo cáo trung bình/median, phải đồng thời báo số query có giá trị và số query `None`.

## 9. Định nghĩa K

K là tham số cấu hình, bắt buộc là số nguyên dương. Core logic không chứa K cố định.

- `k=5` đang là đề xuất cutoff chính để kiểm thử;
- `k=10` đang là đề xuất sensitivity cutoff;
- hai giá trị trên chưa phải quyết định nghiên cứu đã freeze.

Nếu ranking ngắn hơn K, dùng toàn bộ ranking hiện có. Không backfill từ BM25, đặc biệt đối với Hard Filtering. Nếu K lớn hơn độ dài ranking thì `T(q,k)` chính là toàn bộ ranking.

## 10. Hai quần thể báo cáo

Mỗi phương pháp/K phải hỗ trợ hai population:

### ALL_ELIGIBLE

Mẫu số gồm toàn bộ 81 query đủ điều kiện sau khi Gold support đã freeze. Sáu exclusions không tham gia.

### POOL_SUFFICIENT_ONLY

Mẫu số chỉ gồm các query có `PoolSufficient(q)=1`. View này đo ranking có đưa evidence khả dụng lên Top-k hay không, trong khi `ALL_ELIGIBLE` đồng thời phản ánh giới hạn của frozen pool.

Nếu population rỗng, `query_count=0` và aggregate metric là `null`; không đặt bằng 0 và không âm thầm bỏ population.

## 11. Validation contract

Trước khi tính metric phải kiểm tra:

1. Query ID, unit ID và method là chuỗi không rỗng.
2. Eligible/excluded IDs duy nhất, không giao nhau.
3. Mọi eligible query có ít nhất một required unit.
4. Mọi `(query_id, unit_id)` có đúng một support mapping.
5. Không có support mapping cho query/unit không thuộc requirements.
6. `null` và `[]` được phân biệt như Mục 4.
7. Không có support set rỗng, duplicate chunk hoặc duplicate alternative set.
8. Mọi support chunk thuộc frozen pool của đúng query.
9. Ranking không lặp chunk và không chứa chunk ngoài pool.
10. K là số nguyên dương và danh sách K không lặp.
11. Hard ranking ngắn được chấp nhận, không backfill.
12. Exclusions không tham gia per-query output hoặc aggregate denominator.
13. Official run chỉ được phép khi manifest phát hành đầy đủ các cờ final/readiness.
14. Khi chạy trên benchmark chính thức, caller phải yêu cầu đúng kích thước pool 30 qua `expected_pool_size=30`.

## 12. Input adapters

Core nhận các mapping chuẩn hóa và không phụ thuộc tên phương pháp. Adapter hiện hỗ trợ schema thực tế bằng cách buộc caller khai báo tên trường:

| Nguồn | Items field | Rank field |
|---|---|---|
| Frozen BM25 | `candidates` | `rank` |
| Hard | `ranking` | `final_rank` |
| Soft | `ranking` | `final_rank` |

Support adapter cũng yêu cầu khai báo `support_field`; implementation không tự đoán `support_sets` hay `human_support_sets`. Việc này ngăn bản gợi ý bị đọc nhầm thành Gold đã duyệt.

Lớp usable chỉ cung cấp schema và adapter tổng quát cho source conditions/value mappings; không có adapter chuyên biệt gắn với một phương pháp trong Gold workflow. Việc nối output phương pháp chỉ được thực hiện sau khi source eligibility đã freeze và phải nằm ở evaluation layer riêng.

## 13. Output interface

`aggregate_rq2_metrics` trả về bốn thành phần:

```text
per_query_metrics
aggregate_metrics
pool_diagnostics
validation_report
```

Mỗi per-query row:

```text
query_id
method
k
required_unit_count
covered_unit_count
coverage_at_k
sufficiency_at_k
pool_sufficient
first_sufficient_rank
```

Mỗi aggregate row:

```text
method
k
population
query_count
macro_coverage_at_k
sufficiency_rate_at_k
```

`pool_diagnostics` báo tổng query, số/tỷ lệ pool sufficient và chẩn đoán từng query. `validation_report` ghi trạng thái validation, method, K, số query/unit và trạng thái official gate.

## 14. Edge cases

| Trường hợp | Hành vi |
|---|---|
| Ranking rỗng | Coverage 0; Sufficiency 0; First Sufficient Rank `None`. |
| Một required unit | Coverage là 0 hoặc 1; Sufficiency bằng Coverage. |
| Một chunk hỗ trợ nhiều units | Chunk được phép làm mỗi unit tương ứng covered. |
| AND-set chỉ có một phần | Unit chưa covered. |
| `support_sets=[]` | Unit không covered; query có thể pool-insufficient. |
| `support_sets=null` | Validation error; không tính metric. |
| K lớn hơn ranking | Dùng toàn bộ ranking, không backfill. |
| Hard trả dưới K | Dùng đúng danh sách Hard đã giữ. |
| Query bị exclude | Không tạo per-query metric, không vào mẫu số. |
| POOL_SUFFICIENT_ONLY rỗng | `query_count=0`, aggregate metric `null`. |

## 15. Những nội dung chưa chốt

- K chính/phụ cuối cùng.
- Tên và schema phát hành của `unit_support.jsonl`.
- Quy trình human approval/freeze cho support mapping.
- Có báo cáo aggregate First Sufficient Rank hay chỉ dùng chẩn đoán từng query.
- Cách trình bày uncertainty/statistical comparison giữa các ranking methods.
- Bộ phương pháp chính thức ngoài BM25, Hard/Soft Extracted và Hard/Soft SG-STR.
- Kiểm tra độc lập lần hai và freeze temporal source eligibility từ worklist đầy đủ; draft hiện chưa phải Gold chính thức.

Mọi nội dung trên phải được chốt riêng trước official evaluation; implementation sơ bộ không làm thay đổi T002/T003.
