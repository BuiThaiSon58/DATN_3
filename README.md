# Vietnamese Financial Report Candidate Retrieval

Pipeline truy hồi sử dụng một pool BM25 Top-100 đã khóa cho RQ1 và RQ2.

```text
PDF → Chunking → SG-STR OFF/ON → BM25 Top-100 chung
                                      ├── Hard Filtering → tối đa Top-30 → RQ2
                                      └── Soft Reranking → Top-30 → RQ2
```

BM25 chỉ đọc văn bản của chunk và câu hỏi. Hai nhánh Hard/Soft của phép đối chiếu
sử dụng cùng câu hỏi, ID ứng viên và điểm BM25. Pipeline đọc nhãn relevance sau khi ghi ranking.

## Chạy chương trình

Từ thư mục gốc project:

```powershell
pip install -r requirements.txt
python main.py
```

Lệnh trên dùng pool Top-100 đã khóa và provenance trích xuất. Thêm
`--sgstr-ablation` để chạy hai nhánh bật/tắt SG-STR.

## Input và output

- PDF: `data/pdf/`
- Metadata tài liệu: `data/metadata/documents.json`
- Chunk corpus: `data/chunks/chunks.jsonl`
- Query: `data/queries/queries.jsonl`
- Gold lưu trữ, không dùng khi retrieval: `data/gold/`
- Frozen pool: `data/gold/rq1/query_candidates_top100.jsonl`
- Khóa candidate pool: `data/gold/rq1/query_candidates_top100.lock.json`
- Gold-provenance outputs: `data/output/rq1/rq1a/top100/{hard_filtering,soft_reranking}_gold.jsonl`
- Extracted outputs: `data/output/rq1/rq1b/top100/{hard_filtering,soft_reranking}_extracted.jsonl`
- Cấu trúc output và ánh xạ đường dẫn lịch sử: [data/output/README.md](data/output/README.md).

Mỗi dòng query tối thiểu:

```json
{"query_id":"Q001","query":"Trong BCTC riêng Q4/2025 của VNM, chi phí vận chuyển tại ngày 31/12/2025 là bao nhiêu?"}
```

Mỗi record output gồm query gốc, provenance được trích trực tiếp từ query và Top-N candidate. Candidate giữ nguyên `chunk_id`, `context`, `document_metadata`, vị trí nguồn và điểm BM25.

## Cấu hình chính

Trong `config.py`:

- `TOP_N`: số ứng viên trong pool BM25, hiện là 100.
- `REBUILD_CHUNKS=False`: dùng corpus hiện có để chạy nhanh.
- `REBUILD_CHUNKS=True`: chạy lại OCR/table/chunking từ `data/pdf/`.
- `CANDIDATE_POOL_BUILD_ONCE=True`: lần đầu tạo và khóa pool; các lần sau chỉ đọc.
- `RUN_FROZEN_PROVENANCE_STAGES_ONLY=True`: chỉ đọc pool/lock đã pin bằng SHA-256 rồi chạy
  các stage provenance; không load chunk corpus và không chạy retrieval.
- `RUN_HARD_FILTERING`, `RUN_SOFT_RERANKING`: bật/tắt độc lập hai stage provenance.
- `RERANK_PROVENANCE_MODES`: chọn `gold`, `extracted`, hoặc cả hai.
- `RUN_EVALUATION=True`: chấm chính thức khi toàn bộ pool có nhãn relevance. Pipeline
  đọc nhãn sau khi hoàn tất ranking.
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
chung `src/utils/provenance_matching.py`.

## Khóa candidate pool

Candidate pool `query_candidates_top100.jsonl` và lock nằm trong `data/gold/rq1/`.
Lock ràng buộc corpus, câu hỏi, cấu hình BM25 và thứ tự ứng viên. Việc cập nhật
nhãn relevance chỉ tác động đến các tệp gán nhãn. Các tệp Top-30 dưới
`data/output/rq1/shared/v2/` là dữ liệu đối chiếu của thực nghiệm lịch sử.

Gold mode chỉ chạy khi mọi frozen `chunk_id` đã có `annotation_status=ANNOTATED` trong
`data/gold/rq1/candidate_provenance.jsonl`. Nếu chưa đủ, stage Gold dừng với thông báo rõ.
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

Thiết lập `RERANK_PROVENANCE_MODES=("extracted",)` dùng provenance đã trích xuất.
Chế độ `gold` yêu cầu nhãn provenance theo chunk của toàn bộ pool.

## Evaluation sau ranking

Khi pool có đủ nhãn và `RUN_EVALUATION=True`, pipeline chấm các ranking dưới
`data/output/rq1/rq1a/top100/evaluation/`.

Evaluation ghép relevance bằng `query_id + chunk_id`. View `all_queries` tính trên
toàn bộ câu hỏi. View `candidate_conditional` tính trên các câu hỏi có ít nhất
một bằng chứng liên quan trong pool.

## Canonical RQ1a dataset paths

- Final query set: `data/queries/queries.jsonl` (87 queries).
- Frozen BM25 Top-100 pool: `data/gold/rq1/query_candidates_top100.jsonl`.
- Candidate lock: `data/gold/rq1/query_candidates_top100.lock.json`.
- Relevance annotation: `data/gold/rq1/candidate_annotations.jsonl`, keyed by
  `query_id + chunk_id`.
- Candidate Gold provenance: `data/gold/rq1/candidate_provenance.jsonl`, keyed by
  `chunk_id`.
- Gold evidence: `data/gold/rq1/gold_evidence.jsonl`, kèm trạng thái độ đầy đủ theo câu hỏi.
- Các cặp cần phân xử: `data/gold/rq1/human_review_top100.jsonl`.
- Kết quả rà soát PDF: [RQ1_TOP100_ANNOTATION_REPORT.md](data/gold/rq1/RQ1_TOP100_ANNOTATION_REPORT.md).

## Đối chiếu SG-STR bật/tắt trên RQ1 và RQ2

```powershell
python -B main.py --sgstr-ablation
```

Lệnh lấy chunks đã có, chạy SG-STR v1.1 với tầng OCR dự phòng, xây cùng một BM25
Top-100 cho hai nhánh và chạy Hard/Soft Top-30 trước khi chấm RQ1/RQ2. Chỉ kỳ
được công bố đầy đủ theo `chunk_id` và `value_index` trong quyết định `RECONCILE`
mới được áp dụng. BM25 vẫn dùng cùng nội dung text, ID và điểm từ khóa. Hard
trả tối đa 30 ứng viên và có thể trả ít hơn tùy kết quả lọc.

- `--rebuild-chunks` chạy chunking vào thư mục thực nghiệm trước khi suy luận.
- `--sgstr-predictions` nhận một thư mục inference toàn corpus đã hoàn tất để
  tái sử dụng dự đoán sau khi kiểm tra SHA-256 và độ phủ.
- Kết quả lưu trong thư mục mới thuộc `chunk/benchmark/results/`, hoặc đường
  dẫn tùy chọn `--output-dir`.

`RQ1_METRICS.json` đo Hit, Recall, nDCG và MRR dựa trên relevance đã có. RQ2 đo
Coverage và Sufficiency theo các support set đã ghi nhận, đồng thời chấm riêng
khả năng đáp ứng điều kiện khôi phục từng ô đã xác minh. Trong phép chấm theo
kỳ, các nhóm hỗ trợ bị tác động nhưng chưa xác minh lại được giữ ngoài phần
representation ổn định ở cả hai nhánh. `TOP100_UNJUDGED_WORKLIST.jsonl` liệt kê các
cặp còn thiếu nhãn relevance và các cấu hình đã chọn chúng. RQ1 giữ trạng thái
đối chiếu theo nhãn hiện có trong lúc chờ phân xử. RQ2 tiếp tục dùng nhãn hỗ trợ
và các đối chiếu nguồn đã có.
