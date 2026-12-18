# Cấu trúc workspace SG-STR sau refactor

Cập nhật ngày 17/12/2026. [Bản đồ JSON](WORKSPACE_FILE_MAP.json) ghi đường dẫn hiện tại và đường dẫn trước refactor theo từng tệp. [Biên bản chuyển đổi](migration/WORKSPACE_REFACTOR.md) ghi các kết quả kiểm tra và tài nguyên lịch sử cần giữ.

## Cây thư mục

```text
Gold provenance/
├── main.py
├── config.py
├── requirements.txt
├── pyproject.toml
├── .env.example
├── configs/
│   ├── paths.yaml
│   ├── parsing.yaml
│   ├── retrieval.yaml
│   ├── sgstr.yaml
│   ├── chatbot.yaml
│   └── experiments/{rq1,rq2,rq1_rq2}.yaml
├── src/
│   ├── cli.py
│   ├── settings.py
│   ├── benchmark_paths.py
│   ├── parsing/
│   ├── chunking/
│   ├── geometry/{parsing,chunking,schemas}/
│   ├── schemas/
│   ├── provenance/
│   ├── retrieval/
│   ├── sgstr/
│   └── utils/
├── apps/chatbot/
│   ├── backend/{run.py,requirements.txt,app/}
│   └── frontend/{package.json,src/,public/}
├── experiments/
│   ├── rq1/{candidate_pool,annotation,metrics,analysis}/
│   ├── rq2/{annotation,metrics,analysis,pilots}/
│   ├── rq1_rq2/
│   └── maintenance/
├── tests/
│   ├── integration/
│   ├── rq1/
│   └── rq2/
├── data/
│   ├── pdf/
│   ├── chunks/
│   ├── queries/
│   ├── metadata/
│   ├── tessdata/
│   ├── gold/{rq1,rq2}/
│   └── output/                        # Lượt RQ trước khi tổ chức lại
├── results/
│   └── README.md
├── storage/                            # Đầu ra chạy thủ công và dữ liệu webapp cục bộ
├── chunk/
│   ├── benchmark/                      # Tài nguyên benchmark tại đường dẫn đã khóa
│   ├── pipeline_v2/                    # Điểm vào và test của phiên bản có hình học
│   └── archive/
├── output/sgstr_thesis/
└── docs/
    ├── CURRENT_STATE.md
    ├── MASTER_CONTEXT.md
    ├── DECISION_LOG.md
    ├── WORKSPACE_TARGET_STRUCTURE.md
    ├── WORKSPACE_FILE_MAP.json
    └── migration/WORKSPACE_REFACTOR.md
```

Các thư mục lịch sử, bộ dữ liệu và manifest vẫn dùng đường dẫn hiện hữu. Runner benchmark gọi snapshot đã khóa. Workspace có các tệp chuyển tiếp nhỏ tại các đường dẫn chạy benchmark cũ.

## Mã SG-STR

```text
src/sgstr/
├── integration.py
├── pipeline.py
├── temporal_pipeline.py
├── source_access.py
├── source_row.py
├── header_alignment.py
├── begin_period.py
├── failure_taxonomy.py
├── checks/{hsv,tcc,decision,period_keys,pre_hsv}.py
└── resolver_profiles/{config,baseline,a,ab,abc,semantic_v1,semantic_v2,semantic_v3}.py
```

Mã dùng chung định vị dòng, nối số với cột, xác minh kỳ và áp dụng quyết định. Trình đọc tài liệu thường và trình đọc có hình học chia sẻ OCR, metadata và các parser giống nhau. Các module có hành vi riêng thuộc `src/geometry/`. Chunking của corpus RQ đã khóa vẫn gọi `src/chunking/`. [Hợp đồng SG-STR](../src/sgstr/README.md)

```mermaid
flowchart LR
    A[Chạy thủ công qua CLI] --> P[PDF, chunking và SG-STR]
    B[RQ1 và RQ2] --> P
    D[UI DATN] --> P
    P --> R[BM25 và lọc hoặc xếp hạng theo provenance]
    R --> C[Bằng chứng truy hồi]
    C --> F[Trả lời và trích dẫn trên UI DATN]
    R --> E[Đánh giá]
    G[Gold nghiên cứu] --> E
```

## Điểm vào RQ1, RQ2 và webapp

| Điểm vào | Tệp thực thi |
| --- | --- |
| `python main.py rq1` | `experiments/rq1/run.py` |
| `python main.py rq2 --run-dir <run>` | `experiments/rq2/run.py` và `experiments/rq2/metrics/rq2_sufficiency.py` |
| `python main.py rq1-rq2` | `experiments/rq1_rq2/run.py` và `experiments/rq1_rq2/metrics.py` |
| `python main.py chatbot` | `apps/chatbot/backend/run.py` khởi động FastAPI và phục vụ giao diện React đã build |
| `python main.py check` | `src/cli.py`, đọc `src/settings.py` và các profile trong `configs/` |

Công cụ RQ2 trong `annotation/` được nhóm theo `requirements/`, `support/`, `adjudication/`, `validation/` và `freeze/`. Hai nhánh nghiên cứu dùng chung Top 100 BM25, bốn ranking Hard/Soft ON/OFF và quy trình chấm sau khi ghi ranking. [Thực nghiệm](../experiments/README.md)

`UI_DATN/` đã chuyển vào [apps/chatbot](../apps/chatbot/README.md). Backend gọi trực tiếp chunker, SG-STR và truy hồi trong `src/`. PDF tải lên, OCR cache, chunks, trace và chỉ mục lưu dưới `storage/chatbot/documents/<document_id>/`.

Dùng [README ở thư mục gốc](../README.md) để xem các lệnh xử lý từng bước. [Kết quả](../results/README.md) phân biệt các lượt mới với artifact benchmark và số liệu khóa luận.
