# Vietnamese Financial Report Candidate Retrieval

Pipeline tối giản chuẩn bị fixed candidate pool cho RQ1/RQ2:

```text
PDF/chunk corpus → query provenance → BM25 retrieval → Top-N candidate chunks
```

Pipeline không dùng `gold_provenance` hoặc Gold Evidence để retrieval/ranking.

## Chạy chương trình

Từ thư mục gốc project:

```powershell
pip install -r requirements.txt
python main.py
```

Chương trình không nhận command-line argument. Mọi cấu hình nằm trong `config.py`.

## Input và output

- PDF: `data/pdf/`
- Metadata tài liệu: `data/metadata/documents.json`
- Chunk corpus: `data/chunks/chunks.jsonl`
- Query: `data/queries/queries.jsonl`
- Gold lưu trữ, không dùng khi retrieval: `data/gold/`
- Kết quả: `data/output/query_candidates.jsonl`
- Khóa candidate pool: `data/output/query_candidates.lock.json`

Mỗi dòng query tối thiểu:

```json
{"query_id":"Q001","query":"Trong BCTC riêng Q4/2025 của VNM, chi phí vận chuyển tại ngày 31/12/2025 là bao nhiêu?"}
```

Mỗi record output gồm query gốc, provenance được trích trực tiếp từ query và Top-N candidate. Candidate giữ nguyên `chunk_id`, `context`, `document_metadata`, vị trí nguồn và điểm BM25.

## Cấu hình chính

Trong `config.py`:

- `TOP_N`: số candidate cho mỗi query.
- `REBUILD_CHUNKS=False`: dùng corpus hiện có để chạy nhanh.
- `REBUILD_CHUNKS=True`: chạy lại OCR/table/chunking từ `data/pdf/`.
- `CANDIDATE_POOL_BUILD_ONCE=True`: lần đầu tạo và khóa pool; các lần sau chỉ đọc.
- Các cấu hình OCR/Tesseract được khai báo tập trung cùng file.

## Logic được bảo toàn

Pipeline build corpus tiếp tục tái sử dụng:

- `src/parsing/`: PDF, OCR, layout, table và multi-row header parsing.
- `src/chunking/`: text chunk, table-row chunk và quality filtering.
- `src/parsing/period_parser.py`: phát hiện parent/child multi-row headers.
- `src/parsing/evidence_period_parser.py`: chuẩn hóa Q1–Q4, H1/H2, YEAR và point-in-time.

Retrieval hiện là baseline BM25 deterministic tại `src/retrieval/`. Hard filtering, Soft reranking, confidence-aware reranking và Gold Evidence evaluation chưa được triển khai trong bước này.

## Khóa candidate pool

Chạy `python main.py` lần đầu để tạo `query_candidates.jsonl` và fingerprint trong
`query_candidates.lock.json`. Từ lần chạy thứ hai, chương trình kiểm tra fingerprint
của corpus, `query_id`/`query`, Top-N, retrieval version và output rồi chỉ đọc pool đã
khóa. Thay đổi các field annotation như `gold_evidence` không làm thay đổi fingerprint.
Nếu dữ liệu retrieval thay đổi, chương trình dừng và không tự tìm candidate lại.
