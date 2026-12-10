# Master Context — SG-STR

Cập nhật ngày 2026-12-10. [Current State](CURRENT_STATE.md) ghi kết quả và việc còn mở. [Decision Log](DECISION_LOG.md) ghi căn cứ của các lựa chọn. SG-STR là phạm vi nghiên cứu hiện hành. RQ1/RQ2 được lưu trong lịch sử Git. Tên thư mục legacy còn được dùng để nạp mã và truy vết.

## 1. Bài toán, đơn vị xử lý và schema

**SG-STR — Source-Grounded Selective Temporal Reconciliation** xác minh và hiệu chỉnh có chọn lọc kỳ gắn với các giá trị trên một dòng bảng PDF. Đầu vào là `table_row` với định danh tài liệu và trang vật lý, nhãn dòng, dãy giá trị theo thứ tự, tọa độ khi có, ngữ cảnh bảng và kỳ trích xuất. PDF và OCR là bằng chứng nguồn. Giá trị gốc được bảo toàn. Gold dùng ở bước chấm sau khi khóa dự đoán.

Một kỳ có thể là `POINT_IN_TIME(date)` cho số dư tại một ngày hoặc `RANGE(start,end)` cho số phát sinh trong khoảng. Ngày báo cáo ở metadata, ánh xạ kỳ theo thứ tự giá trị và tập kỳ của cả dòng phục vụ các mục đích riêng. Tập kỳ bỏ qua thứ tự và số lần lặp.

## 2. Từ PDF mới đến dữ liệu có thể suy luận

[Chunking](chunk/pipeline_v2/src/chunking/pipeline.py) đọc PDF bằng PyMuPDF nếu lớp chữ dùng được. Trang cần OCR được render và nhận dạng bằng Tesseract ở bước trích xuất. [Hàm OCR của dự án](chunk/pipeline_v2/src/parsing/ocr.py) ghi JSON theo trang dưới `ocr_cache/<document_id>/`, gồm văn bản, tọa độ từ, kích thước và độ tin cậy. Chunker phát hiện vùng bảng, ghép dòng và ghi `chunks_clean.jsonl`. Một dòng bị bỏ sót ở khâu trích xuất sẽ thiếu đầu vào để SG-STR xử lý.

[Runner SG-STR](chunk/benchmark/src/sgstr/pipeline.py) nhóm các dòng theo tài liệu và trang. Nó ưu tiên OCR cache đã có. Khi thiếu cache, nó lấy chữ và tọa độ trực tiếp từ PDF. Runner dựng lại bố cục từ hình học và thu thập ngữ cảnh thời gian của tài liệu, kể cả điều khoản so sánh trên trang khác.

## 3. Chuỗi quyết định

**SRL → TPR → cổng công bố → HSV → TCC → SD**

| Bước | Tên đầy đủ và mã kỹ thuật | Xử lý và đầu ra |
|---|---|---|
| SRL | Source Row Localization (E1) | Chọn dòng nguồn và vùng bảng từ nhãn, dãy ô số có thứ tự, bbox và tên bảng. Lưu ứng viên, điểm, tọa độ và lý do dừng. |
| TPR | Temporal Provenance Reconstruction (E2) | Nối từng giá trị với cột và đường dẫn tiêu đề con–cha. Xác định vai trò và phạm vi của ngày hoặc thời lượng rồi đề xuất kỳ. Xuất ánh xạ theo thứ tự, tập kỳ và dấu vết. |
| Cổng công bố | Publication gate | Kiểm tra kỳ chuẩn hóa, vai trò thời gian và dấu vết áp dụng. Giữ đề xuất ở trạng thái chờ cho đến quyết định toàn dòng. |
| HSV | Header Scope Validation (C8) | Với kỳ phụ thuộc tiêu đề cha, kiểm tra nhóm cột dự kiến từ nguồn, nhóm bao phủ theo hình học và nhóm thực sự được TPR gán. Các nhóm cần trùng nhau. Ghi đạt, bị chặn, chưa xác minh hoặc không áp dụng. |
| TCC | Temporal Conflict Checking (C7) | Kiểm tra kỳ đề xuất có ghi đè khoảng kỳ tường minh của tiêu đề con hay không. Xung đột cần căn cứ hình học mạnh về phạm vi tiêu đề cha. Ghi các cột xung đột và kết quả. |
| SD | Selective Decision | Trả quyết định và kỳ cuối ở cấp dòng. |

SRL dùng điểm `0,25B + 0,30L + 0,40V + 0,05T` với vị trí, nhãn, số và tên bảng. Điều kiện gồm điểm tổng ≥ 0,80, dãy số ≥ 0,75, nhãn ≥ 0,70 hoặc bbox ≥ 0,60, và khoảng cách hạng hai ≥ 0,10 nếu có. Dòng phải gắn được với vùng bảng. [Triển khai legacy dùng bởi runner](data/gold/rq1/rq1c_audit/experiment/run_rq1c.py)

TPR chạy Semantic V2 trước và giữ các ca V2 đạt. V3 chỉ thử khi V2 gặp `RELATIVE_PERIOD_RELATION_UNDEFINED`, `TEMPORAL_SEMANTICS_UNRESOLVED` hoặc `HEADER_CONTEXT_INCOMPLETE`. Ví dụ, năm 2026 thuộc nhóm **Quý II** dựng khoảng 01/04–30/06, còn cùng năm trong nhóm **Lũy kế 6 tháng** dựng 01/01–30/06 nếu có đủ căn cứ. [Thiết kế TPR](chunk/benchmark/docs/E2_DESIGN.md)

### Suy ngày từ tiêu đề tương đối

- **Số cuối kỳ** (`END_PERIOD`): tìm ngày chốt áp dụng cho bảng. Ngày kỳ báo cáo trong metadata có thể dùng khi nguồn xác nhận đúng phần báo cáo tình hình tài chính. Mâu thuẫn ngày hoặc phạm vi chưa xác lập làm nhánh dừng.
- **Số đầu kỳ** (`BEGIN_PERIOD`): v1.1 thu ngày ứng viên từ tiêu đề cột hoặc mệnh đề so sánh. Xác minh vai trò, loại báo cáo, phạm vi hợp nhất và liên kết với cột đích. `resolve_begin_period()` chọn ngày đủ căn cứ duy nhất khi không còn ứng viên chưa xác minh có thể đổi ngày. Với bảng thuyết minh, cặp số dư giúp tìm liên kết và cần được củng cố bằng căn cứ phạm vi.
- **Ví dụ BID**: báo cáo chính tại 30/06/2026 và điều khoản so sánh áp dụng cho báo cáo đó tại 31/12/2025 tạo hai ngày điểm tương ứng. Chính sách Gold dùng cùng nguyên tắc dựa trên PDF, tránh tự quy đổi 01/01 ↔ 31/12. [Nhánh BEGIN_PERIOD v1.1](chunk/benchmark/results/begin_period_v1_1/phase_2_reopened_20261128/candidate_source_final/begin_period.py)

HSV chạy trước TCC. Khi HSV thất bại, TCC được ghi chưa đánh giá. `SKIP` dành cho đầu vào ngoài dòng bảng. `ABSTAIN` giữ kỳ gốc khi thiếu căn cứ hoặc kiểm tra thất bại. `KEEP_VERIFIED` giữ ánh xạ gốc khi các kiểm tra đạt và hai tập kỳ bằng nhau. `RECONCILE` cập nhật ánh xạ cả dòng khi các kiểm tra đạt và hai tập kỳ khác nhau. Cơ chế so tập có thể giữ một ánh xạ đảo vị trí khi tập kỳ vẫn bằng nhau. [Thiết kế SG-STR](chunk/benchmark/docs/SGSTR_DESIGN.md)

## 4. Giao thức đánh giá

| Cấu hình | Bộ phân giải | Cổng công bố | Phạm vi tiêu đề |
|---|---|---|---|
| Extracted | Kỳ trích xuất | — | — |
| Rule-Based | ABC trên snapshot v1.0 | Tắt | Quy tắc trước HSV |
| Semantic V3 | V2 + V3 có điều kiện trên snapshot v1.1 | Tắt | Quy tắc trước HSV |
| Pre-HSV | V2 + V3 có điều kiện trên snapshot v1.1 | Bật | Quy tắc trước HSV |
| SG-STR v1.0 | V2 + V3 có điều kiện, nhánh đầu kỳ v1.0 | Bật | HSV |
| SG-STR v1.1 | V2 + V3 có điều kiện, nhánh đầu kỳ v1.1 | Bật | HSV |

Ma trận và giao thức khóa là nguồn thẩm quyền. Semantic V3 → Pre-HSV so cổng công bố. Pre-HSV → v1.1 so quy tắc phạm vi. V1.0 → v1.1 đo tác động tổng của thay đổi đầu kỳ. Rule-Based → Semantic V3 đổi cả bộ phân giải và snapshot. [Ma trận](chunk/benchmark/results/pre_freeze_verification/METHOD_CONFIGURATION_MATRIX.json) · [Giao thức](chunk/benchmark/results/method_freeze/FINAL_EVALUATION_PROTOCOL.md)

- **PS-EM** (Period Set Exact Match) chấm tập kỳ của dòng. **VPM-EM** (Value–Period Mapping Exact Match) chấm toàn bộ kỳ theo vị trí giá trị. Cả hai chia cho số dòng đủ điều kiện. Micro gộp dòng, macro theo PDF lấy trung bình tỷ lệ từng tài liệu.
- Công bố gồm `KEEP_VERIFIED` và `RECONCILE`. Tỷ lệ công bố đúng chia cho số dòng công bố, còn độ phủ chia cho toàn bộ dòng đủ điều kiện. Tỷ lệ sửa đúng chia cho số dòng sai ban đầu. Tỷ lệ sửa sai chia cho số dòng đúng ban đầu. `ABSTAIN` được chấm bằng kỳ trích xuất. `EXCLUDED` chỉ ngoài mẫu số chấm.
- Development và Adaptation phục vụ nghiên cứu và hồi quy. Final v1 là đánh giá độc lập chính. Final v2 là độ nhạy OCR, báo cáo riêng full v2 và phần ghép cặp theo manifest. Các dòng mất từ trích xuất nằm ngoài so sánh ghép cặp. Khóa Gold, nguồn, cấu hình và dự đoán theo giao thức trước chấm. [Evaluator](chunk/benchmark/src/evaluation/evaluator.py)

## 5. Hồ sơ và cách chạy

| Cần tra | Nguồn |
|---|---|
| Snapshot và cấu hình đã khóa | [Method Freeze](chunk/benchmark/results/method_freeze/METHOD_FREEZE_MANIFEST.json) |
| Chạy thủ công | [README của runner](chunk/benchmark/src/README.md). `run_manual.py` mặc định xem trước. `--execute` chạy thật vào thư mục kết quả riêng. |
| Đầu ra suy luận | `decisions.jsonl`, `source_evidence.jsonl`, `page_processing.jsonl` và manifest. Runner tạo lại các tệp ở lượt mới. Source evidence chứa dấu vết theo dòng. OCR cache chứa dữ liệu OCR theo trang. |
| Bảng kết quả Final v1 | Commit `546600b`, dưới `chunk/benchmark/results/final_v1_all_20261203_145243_6d75f203/`, gồm `metrics.json` và `PREDICTION_FREEZE_MANIFEST.json`. |
| Hậu kiểm và TTC/SPDI | Commit `546600b`, đường dẫn `chunk/benchmark/results/analysis/FINAL_V1_ERROR_ANALYSIS.md`. Hồ sơ chi tiết trong gói `FINAL_V1_RESEARCH_ARCHIVE.tar.gz` lưu cục bộ. |
| Tài liệu bảo vệ | `output/sgstr_thesis/`. Bản PPTX tổng kết có trên nhánh làm việc. Bản bảo vệ, Word, LaTeX và `SGSTR_REVIEWER_ARTIFACT.zip` có trong commit `546600b`. |

Gói kiểm chứng chạy `python -B reproduce.py --out replay` để chấm lại dự đoán đã khóa. `LOCAL_SCORING_REPLAY_MATCH` xác nhận khớp kết quả chấm. Gói dùng bản rút gọn của source evidence đủ trường cho evaluator. Tái lập suy luận cần snapshot, môi trường, PDF nguồn, chunks và OCR cache tương ứng.

## 6. Diễn giải kết quả và giới hạn

Kết quả Final v1 dùng để báo cáo hiệu năng đã khóa. Hậu kiểm trên trace và PDF giúp xác định nguyên nhân ca cụ thể. Can thiệp EX1–EX3 dùng quan sát từ PDF tại các ca đăng ký, với đối chứng DIAG-C0 và kiểm tra adapter rỗng DIAG-C0A. Hồi quy TTC/SPDI chạy tự động trên Development và Adaptation. Giữ BASE v1.1 theo tiêu chí đã khóa. Chỉ khái quát trong phạm vi bằng chứng của từng loại thực nghiệm. [Kết quả và giới hạn](CURRENT_STATE.md)
