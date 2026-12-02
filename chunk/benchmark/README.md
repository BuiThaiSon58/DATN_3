# Benchmark temporal provenance cho SG-STR và C2

**SG-STR v1.1 là phương pháp Final.** [Release v1.1](releases/v1.1/RELEASE_INDEX.json) · [Mã nguồn](src/README.md) · [Kết quả](results/README.md) · [Hồ sơ cần giữ](docs/BENCHMARK_ARTIFACT_RETENTION.md)

**Báo cáo chung SG-STR v1.1** gồm Phase 1, Phase 2, Phase 3 và chấm lại trên Gold hiệu chỉnh. [Đọc báo cáo](docs/SGSTR_PHASE_REPORT.md)

## Bố cục hiện hành

```text
chunk/benchmark/
├── src/          # SG-STR, ablations và evaluator
├── configs/      # Cấu hình phương pháp, dữ liệu, thực nghiệm và prompt
├── data/         # PDF, chunks, Gold và bằng chứng nguồn theo tập
├── scripts/      # Lệnh inference, evaluation và công cụ dữ liệu
├── results/      # Kết quả theo tập và hồ sơ từng cổng nghiên cứu
├── archive/      # Artifacts lịch sử và gói workspace audit
├── releases/     # Snapshot mã nguồn và manifest freeze
├── docs/         # Thiết kế, giao thức và báo cáo chung
├── tests/        # Kiểm thử benchmark và hành vi phương pháp
├── schemas/      # Schema JSON cho provenance, Gold và trao đổi kết quả
└── evaluation/   # Đường dẫn tương thích với regression v1.0 đã khóa
```

Hồ sơ Phase 1–3 của v1.1, những lần hiệu chỉnh Gold Adaptation và lần chấm lại nằm trong `results/begin_period_v1_1/`. Manifest lịch sử vẫn trỏ đến đúng artifacts theo SHA-256. [Bảng ánh xạ artifact](results/artifact_paths.json) giúp các công cụ tìm đầu ra theo đường dẫn cũ. Chọn thư mục output mới khi chạy lại để bảo toàn kết quả đã lưu.

`evaluation/sgstr_freeze_20261125/` là đường dẫn legacy ghi trong release v1.0. [Gói workspace audit](archive/sgstr-freeze-audit-20261125.tar.gz) chứa dữ liệu cần để tái lập lượt audit đó.

## Lệnh thực nghiệm

Chạy từ thư mục gốc repository. Ví dụ sau dùng `adaptation_test` và tạo thư mục output mới.

```powershell
python chunk/benchmark/scripts/run_inference.py --method sgstr --dataset adaptation_test
python chunk/benchmark/scripts/run_evaluation.py --method sgstr --dataset adaptation_test
python chunk/benchmark/scripts/compare_methods.py --dataset adaptation_test --methods sgstr
```

`compare_methods.py` đọc các lượt đã chấm và lấy mốc Extracted từ các kỳ ban đầu trên đúng tập Gold. Bỏ `--methods` sau khi đã chạy và chấm đủ SG-STR, Pre-HSV, RB và Semantic V3. Các lệnh inference và evaluation nhận `--run-dir` để chỉ định thư mục output riêng. Code C2 và runner exact vẫn dùng các entry point tương thích bên dưới.

## Tái lập bản kỹ thuật v1.0

Gói mã nguồn, môi trường, SHA-256 và kết quả đối chiếu từng record nằm trong [releases/v1.0](releases/v1.0). Giải nén `sgstr_source.tar.gz` vào một thư mục riêng. Để chạy đủ suite, cung cấp ba fixture development theo đúng đường dẫn và checksum trong `test_fixture_sha256` của manifest. Để tái lập hồi quy, cung cấp các đầu vào adaptation theo `configs/datasets/adaptation_test.json` và dùng thư mục kết quả riêng.

```powershell
python -m pytest -q chunk/benchmark/tests
python chunk/benchmark/scripts/verify_data_layout.py
```

Lệnh kiểm tra bố cục dữ liệu chạy ở workspace đã migration và đối chiếu tệp hiện tại với hash trong manifest gốc. Khi chạy trực tiếp mã trong snapshot cũ ở workspace riêng, đặt PDF và dữ liệu final theo đường dẫn ghi trong manifest của snapshot. Prompt C2 nằm sẵn trong gói nguồn v1.0. Tập final gồm 44 PDF chưa có kết quả inference hoặc evaluation trong bản kỹ thuật này.

Trong phần phương pháp, SRL tương ứng E1, TPR tương ứng E2, HSV là C8 cuối, TCC tương ứng C7, SD là bước ra quyết định. RB dùng selector `ABC`. Các trường JSON, reason code và cấu trúc output lịch sử dùng tên cũ để phục vụ đối chiếu.

Thư mục này chứa benchmark PDF tài chính, chunk, temporal Gold, mã chạy SG-STR/C2 và kết quả đánh giá hiện hành.

## Population

- `data/development/pdf/dev/`: 4 PDF đã dùng để phát triển và chẩn đoán.
- `data/development/pdf/test/`: 16 PDF cũng đã được dùng trong quá trình phát triển và thuộc tập development.
- `data/adaptation/`: tập 35 PDF với hai split Adaptation dev và Adaptation test. `archive/adaptation_history/` giữ hồ sơ lịch sử liên quan.
- `data/development/gold/value_period_gold.jsonl`: Gold temporal của tập development.
- `data/development/extracted/extracted_provenance.jsonl`: provenance được trích xuất trước reconciliation.

## Đường dẫn lịch sử

```text
chunk/benchmark/
|-- docs/
|   |-- SGSTR_DESIGN.md
|   `-- E2_DESIGN.md
|-- schemas/
|-- configs/
|-- scripts/
|-- tests/
|-- results/development/sgstr_comparison/
`-- archive/adaptation_history/
```

## Tài liệu chuẩn

- [Thiết kế tổng thể SG-STR](docs/SGSTR_DESIGN.md)
- [Thiết kế E2 Source-Grounded Temporal Resolver](docs/E2_DESIGN.md)
- Kết quả ABC-Semantic hiện hành: `results/development/sgstr_comparison/comparison/SGSTR_ABC_VS_SEMANTIC_FULL_REPORT.md`

Các báo cáo thiết kế theo giai đoạn và audit trung gian đã được loại bỏ sau khi nội dung còn giá trị được tổng hợp vào hai tài liệu trên.

## Chạy SG-STR ABC và Semantic

```powershell
python chunk/benchmark/scripts/sgstr_relative/run_relative_sgstr.py `
  --output-dir chunk/benchmark/results/development/sgstr_comparison/abc/inference `
  --e2-change-level ABC

python chunk/benchmark/scripts/sgstr_relative/run_relative_sgstr.py `
  --output-dir chunk/benchmark/results/development/sgstr_comparison/semantic/inference `
  --e2-change-level SEMANTIC_V3
```

Chấm Gold và tạo báo cáo so sánh:

```powershell
python chunk/benchmark/scripts/sgstr_exact/evaluate_exact_sgstr.py `
  --inference-dir chunk/benchmark/results/development/sgstr_comparison/abc/inference `
  --output-dir chunk/benchmark/results/development/sgstr_comparison/abc/evaluation

python chunk/benchmark/scripts/sgstr_exact/evaluate_exact_sgstr.py `
  --inference-dir chunk/benchmark/results/development/sgstr_comparison/semantic/inference `
  --output-dir chunk/benchmark/results/development/sgstr_comparison/semantic/evaluation

python chunk/benchmark/scripts/sgstr_relative/compare_abc_semantic.py
```

## Nguyên tắc

- Không dùng Gold, query hoặc output phương pháp khác trong inference.
- Không chạy lại chunking khi chỉ đánh giá SG-STR.
- Không mô tả `dev/test` hiện hành là held-out độc lập.
- Mọi period được phát hành phải có source trace và vượt qua các kiểm tra safety.
