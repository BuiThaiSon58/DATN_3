# Kiến trúc hệ thống SG-STR

[Trang chính](../README.md) · [Cài đặt](INSTALLATION.md) · [Thực nghiệm](EXPERIMENTS.md) · [Demo](DEMO.md)

Hệ thống có ba cách sử dụng chung phương pháp SG-STR. **Benchmark Final** kiểm tra ánh xạ kỳ trên từng dòng. **RQ1/RQ2** đo tác động của ánh xạ đó lên truy hồi và bằng chứng. **Chatbot** cho phép người dùng hỏi và kiểm tra một báo cáo cụ thể.

## Từ PDF đến kỳ của từng ô

```mermaid
flowchart TD
    PDF["Trang PDF"] --> Text{"Lớp chữ dùng được?"}
    Text -->|Có| Native["Đọc chữ và tọa độ"]
    Text -->|Không| OCR["Tesseract và cache theo trang"]
    Native --> Chunks["Đoạn văn và dòng bảng"]
    OCR --> Chunks
    Chunks -->|Dòng bảng| Locate["SRL · Định vị dòng trên PDF"]
    PDF --> Locate
    Locate --> Rebuild["TPR · Nối giá trị với tiêu đề cột"]
    Rebuild --> Check["Kiểm tra điều kiện công bố, HSV và TCC"]
    Check --> Decision{"Quyết định cả dòng"}
    Decision -->|RECONCILE| Update["Áp dụng ánh xạ đầy đủ"]
    Decision -->|KEEP_VERIFIED| Original["Giữ kỳ gốc"]
    Decision -->|ABSTAIN| Original
    Original --> Index["Dữ liệu truy hồi"]
    Update --> Index
    Chunks -->|Đoạn văn| Index
```

### Ba loại thông tin thời gian

| Thông tin | Ví dụ trên báo cáo FPT | Nơi sử dụng |
| --- | --- | --- |
| Kỳ báo cáo | Báo cáo quý II/2026 của công ty mẹ | Metadata tài liệu |
| Tập kỳ của dòng | Quý II và sáu tháng đầu năm của 2025, 2026 | Đối chiếu yêu cầu về kỳ khi xếp hạng |
| Kỳ của từng giá trị | 186.666.164.738 VND ứng với 01/04–30/06/2026 | Kiểm tra bằng chứng theo ô và hiển thị trong Chat |

Hệ thống biểu diễn số dư tại một ngày bằng `POINT_IN_TIME` và số phát sinh trong một khoảng bằng `RANGE`. Hai dòng có cùng tập kỳ vẫn có thể khác cách gán từng ô. Đây là lý do benchmark đo cả PS-EM và VPM-EM.

### Chuỗi quyết định SG-STR

| Bước | Trách nhiệm |
| --- | --- |
| [Đọc nguồn](../src/sgstr/source_access.py) | Tìm văn bản và tọa độ từ dữ liệu có sẵn, lớp chữ PDF hoặc OCR khi cấu hình cho phép. |
| [SRL](../src/sgstr/source_row.py) | Định vị dòng bằng nhãn chỉ tiêu, dãy số theo thứ tự và hình học bảng. |
| [TPR](../src/sgstr/temporal_pipeline.py) | Dựng đường dẫn từ ô đến tiêu đề con và tiêu đề cha. Xử lý ngày, khoảng thời gian và [số đầu kỳ](../src/sgstr/begin_period.py). |
| [Kiểm tra](../src/sgstr/checks/) | Kiểm tra điều kiện công bố. HSV xác minh phạm vi của tiêu đề cha. TCC phát hiện xung đột với kỳ ghi rõ ở tiêu đề con. |
| [Quyết định và tích hợp](../src/sgstr/integration.py) | Áp dụng kết quả theo cả dòng, kiểm tra định danh, thứ tự và giá trị gốc. |

- `KEEP_VERIFIED` giữ kỳ gốc khi vượt qua kiểm tra và tập kỳ khớp.
- `RECONCILE` cho phép cập nhật khi tập kỳ thay đổi và đủ bằng chứng. Nếu ánh xạ chưa đủ, bước tích hợp giữ nguyên cả dòng.
- `ABSTAIN` giữ kỳ gốc khi thiếu căn cứ hoặc kiểm tra thất bại. Đoạn văn ngoài phạm vi dòng bảng đi thẳng đến bước truy hồi.

SG-STR không khôi phục được dòng đã bị bỏ sót khi trích xuất. Khi hai cột bị đảo kỳ nhưng tập kỳ vẫn giống nhau, so sánh tập kỳ cũng có thể bỏ qua lỗi đó. [Mô tả thuật toán và giới hạn](MASTER_CONTEXT.md)

## Truy hồi và đánh giá

[CLI](../src/cli.py) nhận lệnh từ [main.py](../main.py). [Runner ghép cặp](../experiments/rq1_rq2/run.py) dùng cùng các đoạn, văn bản, điểm BM25 và thông tin câu hỏi đã gán nhãn cho hai nhánh. OFF dùng kỳ gốc. ON dùng kỳ sau khi áp dụng SG-STR. Việc thay kỳ có thể thay đổi mức khớp với câu hỏi dù thứ hạng BM25 ban đầu không đổi.

| Bước | Đầu vào và đầu ra |
| --- | --- |
| [BM25](../src/retrieval/indexer.py) | Văn bản và câu hỏi → tối đa 100 ứng viên mỗi câu. |
| [Hard](../src/retrieval/hard_filter.py) | Chỉ giữ ứng viên khớp mọi trường bắt buộc. Nếu thiếu 30 kết quả, danh sách giữ nguyên độ dài thực tế. |
| [Soft](../src/retrieval/soft_reranker.py) | Kết hợp điểm BM25 chuẩn hóa và điểm khớp thông tin nguồn với [hệ số 0,5](../configs/retrieval.yaml), lấy tối đa 30 kết quả. |
| [RQ1](../experiments/rq1_rq2/metrics.py) | So thứ hạng với nhãn liên quan của cặp câu hỏi–đoạn. |
| [RQ2](../experiments/rq2/metrics/) | So các đoạn ở từng mốc Top k với yêu cầu bằng chứng, nhãn hỗ trợ và điều kiện sử dụng nguồn. |

Các trường đối chiếu gồm công ty, kỳ báo cáo, kỳ số liệu, phạm vi và loại báo cáo. RQ1 và RQ2 cùng đọc kết quả truy hồi. RQ2 có thể được chấm lại trực tiếp từ thứ hạng đã lưu. Nhãn liên quan và hỗ trợ dùng để chấm sau khi xếp hạng.

[Benchmark Final](EXPERIMENTS.md#benchmark) chạy độc lập bằng phiên bản mã và cấu hình đã khóa. Nó so dự đoán trên dòng bảng với Gold của Final. Bộ câu hỏi RQ và lịch sử Chat không tham gia phép đo này.

<a id="chatbot"></a>
## Chatbot, upload PDF và cache OCR

```mermaid
sequenceDiagram
    participant UI as React
    participant API as FastAPI
    participant Disk as Kho tài liệu
    participant R as Truy hồi
    UI->>API: Gửi từng PDF
    API->>Disk: Tra ID từ SHA-256
    alt Đã có chỉ mục
        Disk-->>API: Hồ sơ và chỉ mục
    else PDF mới
        API->>API: Trích xuất, OCR nếu cần, chia đoạn, chạy SG-STR
        API->>Disk: Lưu PDF, cache, quyết định và chỉ mục
    end
    API-->>UI: ID tài liệu và số đoạn
    UI->>API: Câu hỏi, ID tài liệu, trạng thái SG-STR
    API->>R: Trích xuất yêu cầu và xếp hạng trên tài liệu đã chọn
    R-->>API: Đoạn, trang PDF và ánh xạ từng giá trị
    API-->>UI: Trả dần câu trả lời và nguồn
```

**Nạp tài liệu.** [Frontend](../apps/chatbot/frontend/src/) gửi lần lượt các tệp. [Backend](../apps/chatbot/backend/app/documents/chunking.py) dùng khóa trong tiến trình để xử lý một lần lập chỉ mục tại một thời điểm. Yêu cầu upload chờ xử lý xong. Nếu kết nối bị gián đoạn, kiểm tra lại danh sách tài liệu trước khi tải lại. Ứng dụng chưa có hàng đợi nền bền vững.

**Lưu trữ.** Mặc định mỗi PDF có thư mục `storage/chatbot/documents/doc_<sha256>/`. Backend dùng lại chỉ mục của PDF trùng nội dung. Cache OCR ở cấp trang và chỉ mục ở cấp tài liệu phục vụ hai bước khác nhau.

| Tệp hoặc thư mục | Nội dung |
| --- | --- |
| `document.json` và `doc_<sha256>.pdf` | Hồ sơ và bản PDF dùng khi mở nguồn |
| `chunks/ocr_cache/` | Kết quả OCR theo trang nếu phải nhận dạng ảnh |
| `chunks/chunks_clean.jsonl` | Đoạn văn và dòng bảng trước hiệu chỉnh |
| `sgstr/` và `sgstr_overlay_audit.jsonl` | Dự đoán, dấu vết và quyết định khi có dòng bảng |
| `chunks/chunks_sgstr_on.jsonl` | Dữ liệu sau hiệu chỉnh khi có dòng được cập nhật |
| `index/index.json` | Chỉ mục truy hồi đã tạo |

**Hỏi đáp.** [Bộ truy hồi của chatbot](../apps/chatbot/backend/app/documents/search.py) trích xuất yêu cầu từ câu người dùng nhập và tìm trên các PDF đã chọn. Mặc định dùng Soft và trả 5 nguồn. Công tắc OFF/ON chọn ánh xạ gốc hoặc sau hiệu chỉnh mà không chạy lại OCR. Chế độ Demo dùng nguồn đứng đầu. Mô hình sinh văn bản nhận ngữ cảnh truy hồi theo cấu hình. Chatbot dùng lại phép tính độ phủ để kiểm tra kỳ, không đọc nhãn Gold của RQ2.

**Phạm vi triển khai.** Giao diện lưu lịch sử ở trình duyệt. Phía server có SQLite hoặc MongoDB cho thư viện và phiên. Các liên kết PDF theo ID cần bổ sung kiểm soát truy cập trước khi triển khai cho nhiều người. [Cấu hình và API](../apps/chatbot/README.md)

## Tra cứu mã nguồn

| Vị trí | Thành phần |
| --- | --- |
| [src/sgstr](../src/sgstr/README.md) | Định vị dòng, căn chỉnh tiêu đề, BEGIN_PERIOD, HSV, TCC và quyết định |
| `src/parsing/`, `src/chunking/`, `src/geometry/` | OCR, chunking corpus RQ và xử lý hình học cho PDF mới |
| `src/provenance/`, `src/retrieval/` | Trích xuất provenance câu hỏi, BM25, Hard Filtering và Soft Reranking |
| [apps/chatbot](../apps/chatbot/README.md) | Giao diện React, backend FastAPI, lưu trữ và API |
| [experiments](../experiments/README.md) và [results](../results/README.md) | Runner, metric, nhãn, kết quả và phân tích RQ |
| [chunk/benchmark](../chunk/benchmark/src/README.md) | Cấu hình đánh giá và snapshot SG-STR |
| `output/sgstr_thesis/` | Báo cáo, bài báo và slide |

Xem thêm [trạng thái nghiên cứu](CURRENT_STATE.md), [bản đồ tệp](WORKSPACE_FILE_MAP.json) và [biên bản chuyển đổi](migration/WORKSPACE_REFACTOR.md).
