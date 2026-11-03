# RQ2 — Báo cáo triển khai nền tảng Evidence Sufficiency Metrics

**Ngày:** 2026-10-26; cập nhật usable layer 2026-10-27  
**Trạng thái:** FOUNDATION + USABLE LAYER COMPLETE — OFFICIAL EVALUATION NOT RUN

## 1. Kết quả thực hiện

Đã xây dựng module độc lập để tính `Evidence-unit Coverage@k`, `Sufficiency@k`, `Pool Sufficiency Rate` và `First Sufficient Rank` từ required units, AND/OR support sets, frozen candidate pool và một ranking bất kỳ.

Sau khi làm rõ quy tắc ngày 2026-10-27, module được mở rộng bằng lớp **usable/representation-aware**. Lớp này kết hợp support tự đủ trong candidate với source-eligible sets có điều kiện, rồi kiểm tra output phương pháp ở cấp `value_index → raw_value → canonical period`. `ABSTAIN` không được nâng thành `EFFECTIVE_FULL`.

Implementation không hardcode tên phương pháp hoặc K. BM25, Hard và Soft được chuẩn hóa qua adapter có tên trường khai báo rõ. Hard ranking ngắn hơn K được dùng nguyên trạng và không backfill.

Không tạo kết quả benchmark RQ2, không reretrieve và không thay đổi bất kỳ output RQ1 nào. Temporal source eligibility được tách khỏi metric foundation và phải hoàn tất/freeze bằng quy trình method-isolated trước khi có bất kỳ đánh giá method-aware nào.

## 2. Kết quả khảo sát repository

### Dữ liệu RQ2

- `data/gold/rq2/query_requirements.jsonl`: 81 eligible queries, 155 required units.
- `data/gold/rq2/rq2_exclusions.jsonl`: sáu exclusions.
- `data/gold/rq2/manifest.json`: requirements/exclusions đã final, nhưng `support_mapping_final=false`, `evaluation_ready=false`, `whole_RQ2_gold_final=false`.
- Chưa có `data/gold/rq2/unit_support.jsonl`.
- `support_annotation/unit_support_draft.jsonl` có `support_sets` gợi ý và `human_support_sets` do người gán nhãn lựa chọn; vẫn còn unresolved `null` nên không đủ điều kiện official evaluation.

### Ranking inputs

- Frozen BM25 dùng `candidates[*].rank`.
- Hard/Soft dùng `ranking[*].final_rank`.
- Hard có thể trả ít hơn K; core metric không thêm candidate từ BM25.

### Code đã tồn tại

Repository đã có annotation validators và RQ1 ranking metrics, nhưng chưa có implementation Coverage/Sufficiency. Module mới không thay đổi hoặc gọi lại các bước annotation.

## 3. File đã tạo

| File | Vai trò |
|---|---|
| `data/output/rq2/metrics_foundation/rq2_sufficiency.py` | Core metrics, validation, official gate, normalization adapters và output aggregation. |
| `data/output/rq2/metrics_foundation/test_rq2_sufficiency.py` | 40 unit tests trên fixture tổng hợp. |
| `data/output/rq2/metrics_foundation/RQ2_EVIDENCE_SUFFICIENCY_METRICS.md` | Đặc tả công thức, population, K, validation và edge cases. |
| `data/output/rq2/metrics_foundation/RQ2_METRICS_FOUNDATION_REPORT.md` | Báo cáo triển khai này. |
| `data/output/rq2/metrics_foundation/plot_rq2_metrics.py` | Hàm vẽ bốn metric từ output interface; mặc định chỉ sinh minh họa tổng hợp có watermark. |
| `data/output/rq2/metrics_foundation/RQ2_METRIC_CHARTS_NOTE.md` | Giải thích cách đọc và tái tạo biểu đồ. |
| `data/output/rq2/metrics_foundation/charts/*.png` | Bốn biểu đồ minh họa; không phải kết quả benchmark. |

Không có file benchmark hoặc RQ1 output nào được sửa. Metric foundation không tạo hoặc sửa Gold source eligibility.

## 4. Cơ chế từng metric

### Evidence-unit Coverage@k

Với mỗi unit, ít nhất một support set phải nằm hoàn toàn trong Top-k. Coverage là tỷ lệ required units được bao phủ đầy đủ. Aggregate là macro-average theo query, không phải micro-average theo unit.

Logic AND/OR và validation `null`/`[]` bắt đầu tại `data/output/rq2/metrics_foundation/rq2_sufficiency.py:67`; phép tính query coverage bắt đầu tại `data/output/rq2/metrics_foundation/rq2_sufficiency.py:327`.

### Sufficiency@k

Nhận 1 chỉ khi Coverage bằng 1, tức mọi required units đều được bao phủ; thiếu một unit nhận 0. Không dùng majority hoặc partial support. Logic bắt đầu tại `data/output/rq2/metrics_foundation/rq2_sufficiency.py:342`.

### Pool Sufficiency Rate

Dùng toàn bộ frozen pool của từng query để kiểm tra candidate generation có chứa ít nhất một complete support set cho mọi required unit hay không. Logic cấp query bắt đầu tại `data/output/rq2/metrics_foundation/rq2_sufficiency.py:357`; tổng hợp population bắt đầu tại `data/output/rq2/metrics_foundation/rq2_sufficiency.py:561`.

### First Sufficient Rank

Tìm prefix nhỏ nhất của ranking làm query sufficient. Nếu ranking không bao giờ đủ thì giữ `None`, không loại query khỏi chẩn đoán. Logic bắt đầu tại `data/output/rq2/metrics_foundation/rq2_sufficiency.py:368`.

## 5. Validation và fail-closed policy

Module kiểm tra:

- ID không rỗng và không trùng;
- eligible/excluded không giao nhau;
- eligible query có required units không rỗng;
- support mapping đầy đủ theo đúng query/unit;
- `support_sets=null` gây `UnresolvedSupportError`;
- `support_sets=[]` hợp lệ nhưng không bao phủ unit;
- không có inner empty set, duplicate chunk hoặc duplicate alternative set;
- support/ranking chunks thuộc frozen pool của đúng query;
- ranking không lặp chunk;
- K là số nguyên dương;
- pool có thể buộc đúng 30 qua `expected_pool_size=30` trong official run.

Official gate bắt đầu tại `data/output/rq2/metrics_foundation/rq2_sufficiency.py:385` và usable gate tại dòng 419. Manifest hiện tại không đạt, nên official evaluation sẽ bị chặn trước khi tính metric.

Official usable gate còn yêu cầu `source_eligibility_final=true` và `usable_evaluation_ready=true`. Hai cờ này chưa có trong manifest hiện hành nên lớp usable cũng fail closed.

Validation bundle đầy đủ bắt đầu tại `data/output/rq2/metrics_foundation/rq2_sufficiency.py:441`. Adapter requirements/support/ranking và giao diện tổng quát cho source eligibility/method output nằm ở phần cuối module. Không còn adapter chuyên biệt theo tên B1, B2 hoặc SG-STR trong Gold workflow; các adapter tổng quát không tự đoán tên trường support.

## 6. Output interface

`aggregate_rq2_metrics` trả về:

```text
per_query_metrics
aggregate_metrics
pool_diagnostics
validation_report
```

Hai aggregate populations luôn được biểu diễn riêng:

- `ALL_ELIGIBLE`;
- `POOL_SUFFICIENT_ONLY`.

Sáu exclusions không tham gia per-query rows hoặc aggregate denominator. Nếu population rỗng, query count bằng 0 và metric bằng `null`.

## 7. Unit tests

Lệnh đã chạy:

```powershell
python -B -X utf8 -m unittest discover -s data/output/rq2/metrics_foundation -p 'test_*.py' -v
```

Kết quả hiện tại sau rollback: **40/40 tests PASS**. Các test bao phủ source-set conditions, nhóm nhiều chunk, đúng/sai value index, raw value, canonical period, selected prefix, ABSTAIN, giao diện phương pháp tổng quát, usable aggregate và official usable gate. Không có test nào nạp output SG-STR để tạo hoặc sửa Gold.

Regression suite hiện có của repository cũng đã được chạy bằng:

```powershell
python -B -X utf8 -m unittest discover -s scripts -p 'test_*.py' -q
```

Kết quả regression toàn repository được ghi nhận ở lần chạy trước rollback là **179 tests được chạy, 3 tests SKIPPED, 0 failures/errors**. Sau rollback, phạm vi liên quan trực tiếp đã được kiểm tra lại bằng 40 test của module metric và 15 test annotation/rebuild; cả hai nhóm đều không có failure/error. Không cộng hai mốc chạy khác thời điểm thành một tổng kiểm thử hiện hành.

Các nhóm test nằm tại:

- core AND/OR, coverage, sufficiency và edge cases: `data/output/rq2/metrics_foundation/test_rq2_sufficiency.py:33`;
- aggregate, populations và output interface: `data/output/rq2/metrics_foundation/test_rq2_sufficiency.py:120`;
- official gate và schema adapters: `data/output/rq2/metrics_foundation/test_rq2_sufficiency.py:205`;
- source-grounded usable layer: `data/output/rq2/metrics_foundation/test_rq2_sufficiency.py:258`.

Các trường hợp bắt buộc đã được bao phủ: singleton, AND, OR, partial AND, một chunk hỗ trợ nhiều units, đủ/thiếu unit, `[]`, `null`, Hard ranking ngắn, pool sufficient/insufficient, duplicate ranking, exclusions, K lớn hơn ranking, k=1, empty ranking và single-unit query.

Toàn bộ unit-test fixture là dữ liệu tổng hợp. Không còn smoke test đọc output phương pháp hoặc source-eligible records thật trong metric foundation.

## 8. Kiểm tra tính toàn vẹn và phạm vi

- Frozen pool `data/output/rq1/shared/v2/query_candidates_v2.jsonl`: SHA-256 `52aac0c1591f3aaec1f3d5c36f58bac4158016791a1020f40198d0ff7076548f`.
- Frozen lock `data/output/rq1/shared/v2/query_candidates_v2.lock.json`: SHA-256 `3c7d59e28443fa1f20cfd6f9a4ed6f216c736146e333970ca9faf035cfba61be`.
- `query_requirements.jsonl`: SHA-256 `688b69b4a74353f282fa6cad82858dfd483aab93999f1ea98008c691e26252e3`, khớp manifest.
- `rq2_exclusions.jsonl`: SHA-256 `b7fff78e252058cf0f620af07e43e19976403e49a2f1e29c6571af074a90669d`, khớp manifest.
- `data/output/rq2/` chỉ chứa artifact nền tảng và biểu đồ minh họa có watermark trong `metrics_foundation/`; không có metric result của benchmark.
- `data/gold/rq2/unit_support.jsonl` vẫn chưa tồn tại. Temporal source-eligibility draft nằm riêng tại `data/gold/rq2/source_eligibility/`, chưa được kiểm tra độc lập lần hai, freeze hoặc dùng để chạy metric; không có frozen RQ1 artifact nào được sửa.

## 9. Giả định được sử dụng

1. Gold support phát hành sau này vẫn biểu diễn các alternative minimal sets bằng danh sách các danh sách chunk IDs.
2. Caller sẽ khai báo rõ support field thay vì để evaluator tự đoán.
3. Official manifest tiếp tục có các cờ final/readiness hiện hành hoặc được version hóa rõ nếu schema thay đổi.
4. Ranking rows giữ thứ tự liên tiếp bắt đầu từ 1; empty Hard ranking vẫn hợp lệ.
5. Pool size 30 được kiểm tra ở official orchestration bằng `expected_pool_size=30`, không ép trong pure core để synthetic fixtures và tái sử dụng vẫn đơn giản.

## 10. Vấn đề còn cần quyết định

- Freeze K chính/phụ; `k=5` và `k=10` hiện chỉ là đề xuất kỹ thuật.
- Freeze `unit_support.jsonl` và schema phát hành chính thức.
- Giải quyết toàn bộ `human_support_sets=null` và `NEEDS_REVIEW` bằng quy trình annotation riêng.
- Quyết định First Sufficient Rank chỉ là per-query diagnostic hay có aggregate được báo cáo.
- Chốt tập ranking methods chính thức và cách so sánh thống kê.
- Chốt cách báo cáo đồng thời `ALL_ELIGIBLE` và `POOL_SUFFICIENT_ONLY` trong luận văn.

Không quyết định nào trong danh sách này được tự động chuyển thành ACTIVE bởi implementation hiện tại.

## 11. Nội dung chưa triển khai

- Không tạo/freeze Gold support.
- Không tạo CLI chạy benchmark thật.
- Không chạy BM25, Hard, Soft hoặc SG-STR.
- Không tính Coverage/Sufficiency trên 81 query thật.
- Không tạo bảng kết quả, biểu đồ, kiểm định hoặc kết luận nghiên cứu RQ2.
- Không thay T002/T003, MASTER_CONTEXT, CURRENT_STATE hoặc DECISION_LOG.

## 12. Quy trình sau khi Gold support được freeze

1. Phát hành `unit_support.jsonl` cùng manifest/hash và đặt các cờ final/readiness sau human approval.
2. Chốt K và danh sách ranking methods trước khi mở evaluation.
3. Ghi adapter config cho từng ranking artifact; không hardcode trong core.
4. Chạy validation với `expected_pool_size=30` và xác nhận đúng 81 eligible/sáu exclusions.
5. Ghi/hashi normalized inputs và output manifest trước khi so sánh phương pháp.
6. Tính hai populations bằng cùng Gold support và cùng K.
7. Báo cáo pool sufficiency trước, sau đó Coverage/Sufficiency của từng ranking.
8. Chỉ diễn giải method differences sau khi kiểm tra per-query diagnostics và các query pool-insufficient.

## 13. Kết luận

Nền tảng metric đã đáp ứng AND/OR semantics, phân biệt chính xác `null` với `[]`, fail closed cho official evaluation, xử lý ranking ngắn không backfill và tạo interface thống nhất cho nhiều ranking methods. Trạng thái này đủ để review thiết kế và code, nhưng **chưa đủ để chạy hoặc công bố kết quả RQ2 chính thức**.
