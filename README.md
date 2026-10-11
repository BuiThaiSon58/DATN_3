# Vietnamese Financial Report Candidate Retrieval

Pipeline tối giản chuẩn bị fixed candidate pool cho RQ1/RQ2:

```text
PDF/chunk corpus → BM25 Top-N đã khóa
                         ├── Hard Provenance Filtering
                         └── Soft Provenance Reranking
```

BM25 không dùng Gold. Hai stage provenance chỉ chạy sau khi candidate pool và lock
được kiểm tra; chúng không chạy retrieval lại và không đọc relevance/Gold Evidence.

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
- Frozen pool: `data/output/rq1/shared/v2/query_candidates_v2.jsonl`
- Khóa candidate pool: `data/output/rq1/shared/v2/query_candidates_v2.lock.json`
- Gold outputs: `data/output/rq1/rq1a/v2/{hard_filtering,soft_reranking}_gold.jsonl`
- Extracted outputs: `data/output/rq1/rq1b/v2/{hard_filtering,soft_reranking}_extracted.jsonl`
- Cấu trúc output và ánh xạ đường dẫn lịch sử: [data/output/README.md](data/output/README.md).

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
- `RUN_FROZEN_PROVENANCE_STAGES_ONLY=True`: chỉ đọc pool/lock đã pin bằng SHA-256 rồi chạy
  các stage provenance; không load chunk corpus và không chạy retrieval.
- `RUN_HARD_FILTERING`, `RUN_SOFT_RERANKING`: bật/tắt độc lập hai stage provenance.
- `RERANK_PROVENANCE_MODES`: chọn `gold`, `extracted`, hoặc cả hai.
- `RUN_EVALUATION=True`: đánh giá các ranking đã hoàn tất bằng Gold Evidence; relevance
  chỉ được đọc sau ranking và không tham gia tính `final_rank`.
- `SOFT_LAMBDA`: trọng số provenance trong Soft reranking.
- `PROVENANCE_FIELD_WEIGHTS`: trọng số từng field, mặc định bằng nhau.
- Các cấu hình OCR/Tesseract được khai báo tập trung cùng file.

## Logic được bảo toàn

Pipeline build corpus tiếp tục tái sử dụng:

- `src/parsing/`: PDF, OCR, layout, table và multi-row header parsing.
- `src/chunking/`: text chunk, table-row chunk và quality filtering.
- `src/parsing/period_parser.py`: phát hiện parent/child multi-row headers.
- `src/parsing/evidence_period_parser.py`: chuẩn hóa Q1–Q4, H1/H2, YEAR và point-in-time.

Retrieval vẫn là baseline BM25 deterministic tại `src/retrieval/`. Hard filtering nằm
trong `src/hard_filtering/`, Soft reranking nằm trong `src/soft_reranking/`; cả hai dùng
chung `src/utils/provenance_matching.py`. Evaluation chưa thuộc pipeline này.

## Khóa candidate pool

Candidate pool hiện tại là `query_candidates_v2.jsonl`, fingerprint nằm trong
`query_candidates_v2.lock.json` dưới `data/output/rq1/shared/v2/`. Chương trình kiểm tra fingerprint
của corpus, `query_id`/`query`, Top-N, retrieval version và output rồi chỉ đọc pool đã
khóa. Thay đổi các field annotation như `gold_evidence` không làm thay đổi fingerprint.
Nếu dữ liệu retrieval thay đổi, chương trình dừng và không tự tìm candidate lại.

Gold mode chỉ chạy khi mọi frozen `chunk_id` đã có `annotation_status=ANNOTATED` trong
`data/gold/candidate_provenance.jsonl`. Nếu chưa đủ, stage Gold dừng với thông báo rõ;
extracted mode vẫn chạy độc lập từ provenance machine đã có trong frozen candidate.

## Taxonomy `statement_type`

Gold candidate provenance sử dụng tám giá trị `statement_type` chính thức:

- `BALANCE_SHEET`: báo cáo tình hình tài chính/bảng cân đối kế toán.
- `INCOME_STATEMENT`: báo cáo kết quả hoạt động kinh doanh.
- `CASH_FLOW`: báo cáo lưu chuyển tiền tệ.
- `NOTES`: thuyết minh báo cáo tài chính.
- `REVIEW_REPORT`: báo cáo soát xét độc lập, gồm phạm vi, cơ sở và kết luận soát xét.
- `MANAGEMENT_REPORT`: báo cáo của Ban Tổng Giám đốc/Ban Giám đốc/Ban Điều hành.
- `TABLE_OF_CONTENTS`: mục lục hoặc chỉ mục các phần của báo cáo.
- `CORPORATE_INFORMATION`: phần thông tin chung, pháp lý hoặc quản trị của doanh nghiệp.

Taxonomy tám nhãn này được đóng băng cho các thí nghiệm RQ1a/RQ1b. Việc đồng bộ taxonomy
không rebuild chunk, không chạy retrieval lại và không thay đổi frozen candidate pool.

Thiết lập hiện tại dùng `RERANK_PROVENANCE_MODES=("gold",)` để chỉ sinh output Gold. Khi
cần chạy thêm baseline provenance do máy trích xuất, đổi thành
`RERANK_PROVENANCE_MODES=("gold", "extracted")`; frozen pool và lock vẫn chỉ được đọc.

## Evaluation sau ranking

Khi `RUN_EVALUATION=True`, pipeline đánh giá BM25 và các output Hard/Soft vừa tạo rồi ghi:

- `data/output/rq1/rq1a/v2/evaluation/ranking_metrics.json`
- `data/output/rq1/rq1a/v2/evaluation/per_query_metrics.jsonl`
- `data/output/rq1/rq1a/v2/evaluation/hard_diagnostics.json`
- `data/output/rq1/rq1a/v2/evaluation/soft_diagnostics.json`

Evaluation dùng `data/gold/gold_evidence.jsonl` làm relevance binary và join bằng
`query_id + chunk_id`. Query không có Gold trong frozen Top-30 nhận metric bằng `0` trong
view `all_queries`; view `candidate_conditional` chỉ gồm query có Gold trong frozen pool.

## Canonical RQ1a dataset paths

- Final query set: `data/queries/queries.jsonl` (87 queries).
- Frozen BM25 Top-30 pool: `data/output/rq1/shared/v2/query_candidates_v2.jsonl`.
- Candidate lock and checksums: `data/output/rq1/shared/v2/query_candidates_v2.lock.json`.
- Relevance annotation: `data/gold/candidate_annotations.jsonl`, keyed by
  `query_id + chunk_id`.
- Candidate Gold provenance: `data/gold/candidate_provenance.jsonl`, keyed by
  `chunk_id`.
- Gold evidence: `data/gold/gold_evidence.jsonl`. File này chưa hoàn tất cho tới khi
  mọi candidate trong frozen pool đã được annotate relevance.

Các file generation/audit cũ được lưu tại
`data/migrations/promote_rq1a_top30_to_active/source_artifacts/`. Pipeline active chỉ đọc
các canonical path ở trên. Có thể sinh Gold evidence sau khi annotation hoàn tất bằng cách
đặt `BUILD_GOLD_EVIDENCE=True`; bước này sẽ fail mà không overwrite output nếu vẫn còn
candidate chưa annotate.
