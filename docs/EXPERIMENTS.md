# Tái lập SG-STR, RQ1 và RQ2

[Trang chính](../README.md) · [Cài đặt](INSTALLATION.md) · [Kiến trúc](ARCHITECTURE.md) · [Demo](DEMO.md)

Chạy các lệnh trong PowerShell tại thư mục chứa `main.py`, sau khi kích hoạt môi trường Python. `python main.py` mặc định chạy RQ1. Dùng `python main.py --help` để xem các lệnh, hoặc `python main.py rq1-rq2 --help` để xem tùy chọn của thí nghiệm ghép cặp.

| Mục đích | Điểm bắt đầu |
| --- | --- |
| Kiểm chứng bảng Top 5 trong README | [1. Chấm thứ hạng với Gold chính thức](#doi-chieu) |
| So sánh RQ1c và SG-STR v1.1 trên cùng tập ứng viên, phân biệt Raw và Usable | [Báo cáo đối chứng Top 30 và Top 100](../results/comparison_rq1c_sgstr/README.md) |
| Tạo lại BM25 Top 100 và bốn thứ hạng Hard/Soft | [2. Chạy ghép cặp OFF/ON](#thuc-nghiem) |
| Chỉ chạy RQ1 hoặc đánh giá một lượt đã lưu | [3. RQ1 và RQ2 độc lập](#cham-lai) |
| Đo độ chính xác của kỳ trên từng dòng | [4. Benchmark Final và phân tích thành phần](#benchmark) |
| Quan sát từng tệp trung gian từ PDF | [5. Xử lý một báo cáo](#pdf-rieng) |

<a id="doi-chieu"></a>
## 1. Kiểm chứng bảng Top 5 trong README

Dùng [thứ hạng đầu vào](../results/rq2/frozen-gold-20261224/) và so sánh hai JSON sau khi đọc với [kết quả ngày 24/12/2026](../results/rq1_rq2/final-official-20261224/ACCEPTANCE.md). Chọn thư mục đầu ra mới cho từng lần chấm.

```powershell
$score = "review_replay_$(Get-Date -Format yyyyMMdd_HHmmss)"
python main.py evaluate --run-dir results/rq2/frozen-gold-20261224 --official --output-dir $score
```

```powershell
$rq1 = Get-Content "$score/RQ1_METRICS.json" -Raw -Encoding UTF8 | ConvertFrom-Json
$rq2 = Get-Content "$score/RQ2_METRICS.json" -Raw -Encoding UTF8 | ConvertFrom-Json
foreach ($method in 'bm25','hard_off','hard_on','soft_off','soft_on') {
    $top = $rq1.aggregate.$method.'5'
    $ev = $rq2.usable_confirmed.$method.aggregate_metrics |
        Where-Object { $_.population -eq 'ALL_ELIGIBLE' -and $_.k -eq 5 }
    [pscustomobject]@{
        Method = $method
        Recall = '{0:P2}' -f $top.known_recall
        nDCG = '{0:P2}' -f $top.known_ndcg
        Coverage = '{0:P2}' -f $ev.macro_usable_coverage_at_k
        Sufficiency = '{0:P2}' -f $ev.usable_sufficiency_rate_at_k
    }
}
```

### Phạm vi của các kết quả

- **RQ1.** Recall@5 đo tỷ lệ đoạn liên quan đã biết xuất hiện trong năm vị trí đầu. nDCG@5 tính thêm vị trí của kết quả. [Gold chính thức](../data/gold/rq1/final_top100/manifest.json) gồm 87 câu × 100 đoạn, 119 cặp liên quan, 8.581 cặp còn lại và 0 cặp chờ. Có 75 câu có đoạn liên quan trong tập ứng viên. Bảng chính tính trên 87 câu.
- **RQ2.** [Gold](../data/gold/rq2/manifest.json) gồm 81 câu, 155 đơn vị và 6.482 cặp (92 FULL, 165 PARTIAL, 6.225 NONE), 131 nhóm và 17 ánh xạ kỳ đủ điều kiện. Trên `ALL_ELIGIBLE`, `usable_confirmed` tính Coverage trung bình theo câu và Sufficiency là tỷ lệ câu đủ mọi đơn vị. Soft ON đạt 39/81 so với 32/81 của Soft OFF.
- **Đối chứng.** Các trường truy vấn đã chú giải (`required_fields`, `gold_query_provenance`) cố định ở hai nhánh. BM25 dùng cùng văn bản, nhãn liên quan và nhóm bằng chứng chỉ dùng khi chấm. Chatbot tự phân tích câu hỏi theo [giao thức ứng dụng](../results/chatbot/experimental-release/CONFIGURATION.md).

### Đối chiếu lịch sử

[Báo cáo chú giải vòng đầu](../data/gold/rq1/RQ1_TOP100_ANNOTATION_REPORT.md) còn bốn cặp chờ, trước khi phân xử. Lượt 20/12 sử dụng phiên bản nhãn tại thời điểm đó. Với thứ hạng cũ, `--current-gold` chấm theo nhãn hiện có và có thể cho kết quả khác số lịch sử.

Để kiểm tra phiên bản nhãn, SHA-256 của `data/gold/rq1/candidate_annotations.jsonl` ở lượt 20/12 là `151821400de8b544522d33237470a10629057bc7df681a0a4e4e8eb519173adf`. Nếu tiếp tục cập nhật Gold, `--current-gold` sẽ chấm theo bản mới.

<a id="thuc-nghiem"></a>
## 2. Tái lập BM25 Top 100 → Hard/Soft → RQ1/RQ2

Thực nghiệm dùng bộ tài liệu, câu hỏi và nhãn trong `data/`. PDF tải lên trong chatbot được lưu riêng tại `storage/chatbot/`. Có thể chạy các lệnh nghiên cứu trong terminal thứ hai từ thư mục gốc, độc lập với webapp.

| Dữ liệu | Đường dẫn |
| --- | --- |
| PDF nguồn và metadata đã xác minh | `data/pdf/`, `data/metadata/documents.json` |
| Corpus đã tạo chunk và bộ câu hỏi | `data/chunks/chunks.jsonl`, `data/queries/queries.jsonl` |
| Pool Top 100, tệp khóa và nhãn RQ1 | `data/gold/rq1/` · [Đường dẫn RQ1](../configs/experiments/rq1.yaml) |
| Yêu cầu bằng chứng, support, điều kiện sử dụng nguồn và manifest RQ2 | `data/gold/rq2/` · [Đường dẫn RQ2](../configs/experiments/rq2.yaml) |

### Chọn một trong ba cách chạy

**A. Chạy từ corpus đã khóa.** Đây là cách mặc định để tái lập kết quả trên dữ liệu nghiên cứu. Runner suy luận SG-STR từ chunks và PDF, tạo pool BM25 và xếp hạng lại.

```powershell
$run = "results/rq1_rq2/paired-$(Get-Date -Format yyyyMMdd_HHmmss)"
python main.py rq1-rq2 --jobs 4 --output-dir $run
```

**B. Tái dùng kết quả suy luận SG-STR.** Dùng cách này khi cần tạo lại pool, thứ hạng và metrics nhanh. Thư mục suy luận phải có `input_manifest.json` và đủ `manifest.json`, `decisions.jsonl`, `source_evidence.jsonl` trong từng thư mục `document_*`. Lượt tham chiếu có 8 thư mục tài liệu. Git bỏ qua `source_evidence.jsonl`. Nếu thiếu tệp này, dùng cách A hoặc chấm lại theo mục 1.

```powershell
$inference = 'chunk/benchmark/results/rq1_rq2_sgstr_ablation_20261216/sgstr_inference'
Get-ChildItem $inference -Recurse -Filter source_evidence.jsonl
$run = "results/rq1_rq2/reuse-$(Get-Date -Format yyyyMMdd_HHmmss)"
python main.py rq1-rq2 --sgstr-predictions $inference --output-dir $run
```

Có thể thay `$inference` bằng thư mục `sgstr_inference` của lượt A đã hoàn tất.

**C. Dựng lại từ PDF.** Chạy thêm OCR và chunking vào thư mục mới. Tùy chọn `--jobs` điều khiển số tài liệu xử lý song song ở bước SG-STR. Đặt `--jobs 1` nếu máy ít RAM.

```powershell
$run = "results/rq1_rq2/rebuild-$(Get-Date -Format yyyyMMdd_HHmmss)"
python main.py rq1-rq2 --rebuild-chunks --jobs 4 --output-dir $run
```

Mỗi lần chạy cần thư mục đầu ra chưa tồn tại. Nếu bỏ `--output-dir`, runner tự sinh tên và in đường dẫn khi hoàn tất. Lệnh cũ `python main.py --sgstr-ablation` tương đương `python main.py rq1-rq2`.

### Đọc kết quả

Runner tạo một pool BM25 Top 100 cho mỗi câu hỏi, cố định provenance của câu hỏi giữa hai nhánh. OFF dùng kỳ trích xuất ban đầu. ON áp dụng các quyết định `RECONCILE` có ánh xạ đầy đủ. Cả hai dùng cùng văn bản BM25, ID đoạn và giá trị gốc. Hard giữ các ứng viên khớp mọi trường bắt buộc. Soft kết hợp điểm BM25 và provenance với `soft_lambda: 0.5`. [Cấu hình truy hồi](../configs/retrieval.yaml) · [Cấu hình SG-STR](../configs/sgstr.yaml)

| Tệp trong `$run` | Dùng để kiểm tra |
| --- | --- |
| `manifest.json` | Checksum, số câu hỏi, số pool khớp, thay đổi thứ hạng và trạng thái chấm |
| `sgstr_overlay_audit.jsonl`, `chunks_sgstr_on.jsonl` | Quyết định từng dòng và ánh xạ kỳ sau hiệu chỉnh |
| `bm25_top100.jsonl` | Pool ứng viên dùng chung |
| `hard_off_top30.jsonl`, `hard_on_top30.jsonl`, `soft_off_top30.jsonl`, `soft_on_top30.jsonl` | Bốn ranking, mỗi ranking tối đa 30 đoạn/câu |
| `RQ1_METRICS.json`, `TOP100_UNJUDGED_WORKLIST.jsonl` | Chất lượng thứ hạng theo nhãn đã biết và các cặp còn thiếu nhãn |
| `RQ2_METRICS.json` | Coverage và Sufficiency tại các mốc 1, 5, 10, 20, 30 |

Đọc manifest trước khi trích số liệu. Nếu chạy ở terminal mới, đặt lại `$run` bằng đường dẫn của lượt đã lưu.

```powershell
$manifest = Get-Content "$run/manifest.json" -Raw -Encoding UTF8 | ConvertFrom-Json
$manifest | Select-Object query_count, gold_top100_pool_matches, evaluation_status
$manifest.ranking_changes
```

- `NOT_SCORED_ANNOTATED_CORPUS_OR_POOL_CHANGED` xuất hiện khi checksum corpus hoặc thứ tự ứng viên khác bản đã gán nhãn. Runner lưu ranking và dừng trước khi chấm. Để tái lập số liệu cũ, kiểm tra bộ dữ liệu đã khóa và dùng cách A hoặc B.
- `TOP100_RQ1_PARTIAL` cho biết vẫn có cặp câu hỏi–ứng viên chưa gán nhãn. RQ1 báo các chỉ số trên phần đã biết.
- `DIAGNOSTIC_RQ2_SUPPORT` là trạng thái chẩn đoán của lượt cũ. Kết quả chính thức dùng `OFFICIAL_FROZEN_TOP100` ở mục 1. Lượt đối chiếu ngày 20/12/2026 khớp 87/87 pool, có 81 câu đủ điều kiện chấm RQ2 và 6 câu bị loại.

Để xem **Coverage@5** và **Sufficiency@5** trên toàn bộ câu đủ điều kiện, đọc nhánh `usable_confirmed`. Coverage đo tỷ lệ đơn vị bằng chứng được đáp ứng trung bình theo câu hỏi. Sufficiency đo tỷ lệ câu có đủ mọi đơn vị bắt buộc.

```powershell
$rq2 = Get-Content "$run/RQ2_METRICS.json" -Raw -Encoding UTF8 | ConvertFrom-Json
$rq2.usable_confirmed.PSObject.Properties | ForEach-Object {
    $_.Value.aggregate_metrics
} | Where-Object { $_.population -eq 'ALL_ELIGIBLE' -and $_.k -eq 5 } |
    Format-Table method, query_count, macro_usable_coverage_at_k, usable_sufficiency_rate_at_k
```

<a id="cham-lai"></a>
## 3. Chạy riêng RQ1 hoặc chấm lại kết quả

**RQ1 độc lập** dùng pool đã khóa và cấu hình `extracted`. Ranking và manifest xuất tại `results/rq1/<run_id>/`. Khi nhãn chưa đầy đủ, runner thông báo trạng thái và lưu hai ranking.

```powershell
python main.py check --target research --profile rq1
python main.py rq1
```

**RQ2 trên ranking đã lưu** cần thư mục ghép cặp từ mục 2, gồm pool, bốn ranking, chunks ON và manifest. Giữ biến `$run` từ lượt đó. Để chấm một lượt cũ, đặt lại biến theo đường dẫn thực tế, ví dụ `$run = 'results/rq1_rq2/bm100-hard-soft-20261220_173711'` nếu thư mục này có trên máy.

```powershell
python main.py check --target research --profile rq2 --saved-run $run
python main.py rq2 --run-dir $run
```

Để chấm lại **cả RQ1 và RQ2** từ cùng ranking, dùng lệnh sau. Mỗi lần chấm lại một lượt ghép cặp sẽ ghi vào thư mục mới dưới `results/rq2/`.

```powershell
python main.py evaluate --run-dir $run
```

Runner kiểm tra checksum của đầu vào và ranking. Chỉ thêm `--current-gold` vào `rq2` hoặc `evaluate` khi chủ đích là đánh giá lại bằng phiên bản nhãn mới. Manifest mới ghi nhận các tệp nhãn đã đổi.

<a id="benchmark"></a>
## 4. Benchmark SG-STR độc lập trên Final v1 và Final v2

Benchmark này đánh giá trực tiếp ánh xạ giá trị–kỳ trên dòng bảng, gồm PS-EM và VPM-EM. Runner dùng snapshot mã nguồn, evaluator, PDF, chunks, OCR cache và Gold theo [Method Freeze](../chunk/benchmark/results/method_freeze/METHOD_FREEZE_MANIFEST.json). Final v1 là bộ đánh giá chính. Final v2 dùng cho phân tích độ nhạy OCR.

Bộ Final dùng 44 PDF nguồn cho mỗi phiên bản. Các PDF này cần được bàn giao riêng trong `chunk/benchmark/data/final_test/pdf/` và `chunk/benchmark/data/final_test_v2/pdf/` tương ứng. Kiểm tra đường dẫn, phiên bản và checksum trong [Final v1](../chunk/benchmark/data/final_test/freeze/FINAL_GOLD_V1_FREEZE_MANIFEST.json) hoặc [Final v2](../chunk/benchmark/data/final_test_v2/freeze/FINAL_V2_FREEZE_MANIFEST.json). Trên Final v1, 3.621 dòng đủ điều kiện thuộc 41 PDF. Có 48 dòng bị loại khỏi mẫu số.

[Chấm lại Final v1 từ dự đoán](../results/chatbot/experimental-release/REPRODUCIBILITY.md) dùng gói độc lập lưu ở commit `546600b`. Các lệnh bên dưới dành cho chạy lại quy trình khi có đủ snapshot, bộ chấm, PDF và cache.

### Xem trước cấu hình

```powershell
$runner = 'chunk/benchmark/src/run_manual.py'
$dataset = 'final_v1'
$method = 'sgstr_v1_1'
$benchRun = "chunk/benchmark/results/$dataset-$method-$(Get-Date -Format yyyyMMdd_HHmmss)"
python -B $runner list
python -B $runner infer --dataset $dataset --method $method --run-dir $benchRun
```

Mặc định `infer` và `evaluate` chỉ in lệnh dự kiến. Chọn `final_v2` hoặc một phương pháp khác trước khi tạo `$benchRun` để chạy cấu hình tương ứng.

### Chạy suy luận rồi chấm

```powershell
python -B $runner infer --dataset $dataset --method $method --run-dir $benchRun --execute
```

Khi suy luận hoàn tất, kiểm tra `manual_run.json` và `manifest.json` trong `$benchRun`. Trạng thái cần có là `INFERENCE_COMPLETE_NO_GOLD_ACCESS`. Giữ nguyên kết quả suy luận để evaluator kiểm tra checksum. Chạy lệnh chấm với đúng bộ dữ liệu, phương pháp và thư mục vừa tạo.

```powershell
python -B $runner evaluate --dataset $dataset --method $method --run-dir $benchRun --execute
Get-ChildItem $benchRun
```

- Các cấu hình chạy riêng gồm `rule_based`, `semantic_v3`, `pre_hsv`, `sgstr_v1_0`, `sgstr_v1_1`. `extracted` được tính từ kỳ gốc khi chấm.
- Để chạy suy luận cho tất cả cấu hình, dùng `python -B $runner infer --dataset final_v1 --method all --execute`. Chấm từng thư mục con với đúng `--method` và `--run-dir`.
- Runner yêu cầu thư mục mới bên dưới `chunk/benchmark/results/` khi suy luận. Nếu lượt chạy đã có kết quả chấm, mở kết quả cũ hoặc tạo lượt suy luận mới. [Hướng dẫn benchmark](../chunk/benchmark/src/README.md)

### Đọc kết quả và phân tích thành phần

PS-EM so tập kỳ của dòng, VPM-EM so kỳ của từng ô theo thứ tự. Hoán đổi hai kỳ có thể giữ nguyên PS-EM nhưng làm sai VPM-EM. Phương pháp công bố kết quả khi chọn `KEEP_VERIFIED` hoặc `RECONCILE`. Với `ABSTAIN`, bộ chấm dùng kỳ gốc. Trên Final v1, v1.1 công bố 1.128/3.621 dòng, trong đó 1.050 đúng theo PS-EM. Vì vậy 93,09% là tỷ lệ đúng trong các dòng đã công bố.

Để phân tích từng thành phần, giữ cùng `$dataset` và chạy riêng từng `$method` trong các cặp sau. Tạo lại `$benchRun` mỗi lần đổi phương pháp.

| Cặp đối chiếu | Thành phần cần xem |
| --- | --- |
| `semantic_v3` → `pre_hsv` | Tác động của bước kiểm tra điều kiện công bố |
| `pre_hsv` → `sgstr_v1_1` | Tác động của kiểm tra phạm vi tiêu đề cha (HSV) |
| `sgstr_v1_0` → `sgstr_v1_1` | Tác động tổng hợp của thay đổi cách xử lý số đầu kỳ |

So sánh cả PS-EM, VPM-EM, tỷ lệ công bố đúng và độ phủ. [Thiết kế thực nghiệm](../chunk/benchmark/results/thesis_results/EXPERIMENTAL_DESIGN.md) · [Giao thức Final](../chunk/benchmark/results/method_freeze/FINAL_EVALUATION_PROTOCOL.md) · [Kết quả Final v1](CURRENT_STATE.md)

<a id="pdf-rieng"></a>
## 5. Chạy từng bước với một PDF riêng

Ví dụ dùng báo cáo FPT có trong bộ dữ liệu. Để thử tài liệu khác, thay `$pdf` bằng đường dẫn của PDF và bỏ `--metadata data/metadata/documents.json` nếu tài liệu chưa có bản ghi xác minh tương ứng.

```powershell
$pdf = Get-Item 'data/pdf/FPT_Baocaotaichinh_Q2_2026_Congtyme.pdf'
$work = "storage/manual/$(Get-Date -Format yyyyMMdd_HHmmss)"
python main.py parse --input $pdf.FullName --output-dir "$work/parsed"
python main.py chunk --input "$work/parsed/parse_manifest.json" --metadata data/metadata/documents.json --output-dir "$work/chunks"
python main.py sgstr --chunks "$work/chunks/chunks_clean.jsonl" --pdf-dir $pdf.DirectoryName --output-dir "$work/sgstr"
python main.py index --chunks "$work/sgstr/chunks_sgstr_on.jsonl" --output-dir "$work/index"
python -X utf8 main.py retrieve --index "$work/index" --query "Doanh thu bán hàng và cung cấp dịch vụ quý II/2026" --method soft
```

- `parse` lưu kết quả xử lý từng trang và cache OCR. `chunk` đọc lại manifest để tạo `chunks_clean.jsonl`. Giữ nguyên PDF, tên tệp và thư mục cho tới khi chạy xong SG-STR.
- `sgstr` cần ít nhất một đoạn kiểu `table_row`. Với PDF chỉ có văn bản, bỏ bước `sgstr` và chạy `python main.py index --chunks "$work/chunks/chunks_clean.jsonl" --output-dir "$work/index"`.
- `retrieve` hỗ trợ `bm25`, `hard` và `soft`. Lệnh này in các đoạn truy hồi của câu hỏi tự nhập. Dùng mục 2 khi cần tính metric trên bộ câu hỏi có nhãn.
