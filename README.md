# SG-STR cho báo cáo tài chính PDF tiếng Việt

SG-STR v1.1 xác minh và hiệu chỉnh kỳ tham chiếu của số liệu trên dòng bảng. RQ1/RQ2 sử dụng cùng một pool BM25 Top 100 để đối chiếu Hard/Soft khi bật và tắt SG-STR.

## Chạy từ VS Code hoặc terminal

```powershell
python -m pip install -r requirements.txt
python main.py --help
python main.py check --target research
```

| Mục đích | Lệnh |
| --- | --- |
| RQ1 trên pool đã khóa | `python main.py rq1` |
| RQ1/RQ2 bật và tắt SG-STR | `python main.py rq1-rq2` |
| Tùy chọn tái dùng inference hoặc tạo lại chunks | `python main.py rq1-rq2 --help` |
| Chấm RQ2 trên ranking đã lưu | `python main.py rq2 --run-dir <thu_muc_ket_qua>` |
| Chấm lại cả hai bộ metric | `python main.py evaluate --run-dir <thu_muc_ket_qua>` |
| Liệt kê cấu hình benchmark | `python chunk/benchmark/src/run_manual.py list` |
| Kiểm tra môi trường chatbot | `python main.py check --target chatbot` |
| Chạy webapp UI DATN | `python main.py chatbot` |

`python main.py` gọi RQ1. `--sgstr-ablation` giữ vai trò lối gọi tương thích cho `rq1-rq2`. RQ2 hiện đánh giá chẩn đoán theo [Gold manifest](data/gold/rq2/manifest.json). Các lệnh đọc ranking đã lưu xác minh manifest và hỗ trợ `--current-gold` để ghi một lượt chấm mới khi revision nhãn nghiên cứu đã đổi.

### Khởi động webapp UI DATN

```powershell
python -m pip install -r apps/chatbot/backend/requirements.txt
npm ci --prefix apps/chatbot/frontend
npm run build --prefix apps/chatbot/frontend
python main.py chatbot
```

Mở `http://127.0.0.1:8000`. Tải PDF lên, chọn tài liệu trong thanh bên và đặt câu hỏi. Chế độ Demo trả trích đoạn kèm trang nguồn. [Cách chạy và cấu hình mô hình](apps/chatbot/README.md)

### Chạy từng bước với dữ liệu riêng

```powershell
python main.py parse --input report.pdf --output-dir storage/manual/parsed
python main.py chunk --input storage/manual/parsed/parse_manifest.json --output-dir storage/manual/chunks
python main.py sgstr --chunks storage/manual/chunks/chunks_clean.jsonl --pdf-dir . --output-dir storage/manual/sgstr
python main.py index --chunks storage/manual/sgstr/chunks_sgstr_on.jsonl --output-dir storage/manual/index
python main.py retrieve --index storage/manual/index --query "Tiền và tương đương tiền cuối kỳ là bao nhiêu?" --method soft
```

Dùng thư mục đầu ra mới cho mỗi lượt. Tesseract và language data `vie`, `eng` phục vụ OCR. Có thể đặt `SGSTR_TESSERACT_CMD` và `TESSDATA_PREFIX` trong môi trường nếu cài ở vị trí khác.

## Bố cục

| Vị trí | Thành phần |
| --- | --- |
| [src/sgstr](src/sgstr/README.md) | Truy cập PDF nguồn, SRL, TPR, BEGIN_PERIOD, HSV, TCC và quyết định |
| `src/parsing/`, `src/chunking/`, `src/geometry/` | Hàm dùng chung, chunking corpus RQ đã khóa và xử lý hình học dùng cho PDF mới |
| `src/provenance/`, `src/retrieval/` | Yêu cầu provenance của câu hỏi, BM25, Hard Filtering và Soft Reranking |
| `configs/` | Đường dẫn và cấu hình thực nghiệm |
| [apps/chatbot](apps/chatbot/README.md) | UI DATN, FastAPI, tích hợp SG-STR và truy hồi PDF |
| [experiments](experiments/README.md) | Runner, metric, annotation và phân tích RQ1/RQ2 |
| `data/`, [results](results/README.md), `storage/` | Corpus/Gold, kết quả RQ và dữ liệu vận hành cục bộ |
| [chunk/benchmark](chunk/benchmark/src/README.md) | Benchmark SG-STR, cấu hình và snapshot đã khóa |
| `output/sgstr_thesis/` | Báo cáo, bài báo và slide |

Xem [trạng thái hiện tại](docs/CURRENT_STATE.md), [bản đồ từng tệp](docs/WORKSPACE_FILE_MAP.json) và [biên bản chuyển đổi](docs/migration/WORKSPACE_REFACTOR.md).
