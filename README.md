# SG-STR cho báo cáo tài chính PDF tiếng Việt

**SG-STR (Source-Grounded Selective Temporal Reconciliation)** xác minh kỳ của từng số liệu bằng cách tìm lại dòng và tiêu đề cột trên PDF gốc. Đồ án nghiên cứu ảnh hưởng của việc hiệu chỉnh kỳ đến truy hồi tài liệu và khả năng tìm đủ bằng chứng để trả lời câu hỏi tài chính.

[Chạy nhanh](#chay-nhanh) · [Kiến trúc](docs/ARCHITECTURE.md) · [Tái lập thực nghiệm](docs/EXPERIMENTS.md) · [Demo chatbot](docs/DEMO.md)

## Vì sao cần đối chiếu kỳ?

Một báo cáo quý có thể đặt doanh thu riêng quý và doanh thu lũy kế trên **cùng một dòng**. Nếu cả hai số đều được gắn nhãn “Năm 2026”, làm sao chọn đúng doanh thu bán hàng và cung cấp dịch vụ của riêng quý II/2026?

Ví dụ dưới đây lấy từ trang 6 báo cáo tài chính công ty mẹ FPT quý II/2026.

| Giá trị gốc (VND) | Kỳ trích xuất | Kỳ sau SG-STR |
| ---: | --- | --- |
| **186.666.164.738** | Năm 2026 | **Quý II/2026** |
| 354.589.335.568 | Năm 2026 | 6 tháng đầu năm 2026 |

![Tab SG-STR đối chiếu bốn ô doanh thu FPT với kỳ quý và kỳ lũy kế trên trang 6](docs/assets/sgstr-fpt.png)

## Phương pháp và kiến trúc

1. **Định vị dòng nguồn.** Từ nhãn chỉ tiêu, dãy số và tọa độ, SG-STR tìm dòng tương ứng trong bảng trên PDF.
2. **Dựng lại kỳ của từng ô.** Hệ thống nối giá trị với tiêu đề cột và nhóm cột, phân biệt số dư tại một ngày với số phát sinh trong một khoảng thời gian.
3. **Hiệu chỉnh có chọn lọc.** Hệ thống kiểm tra phạm vi tiêu đề và xung đột thời gian. Chỉ quyết định `RECONCILE` có ánh xạ đầy đủ mới thay đổi kỳ. Giá trị, thứ tự ô và định danh đoạn được giữ nguyên.

```mermaid
flowchart TD
    A["PDF và văn bản OCR"] --> B["Đoạn văn và dòng bảng"]
    B --> C["SG-STR đối chiếu kỳ với PDF"]
    B --> D["BM25 Top 100 trên văn bản gốc"]
    Q["Câu hỏi"] --> D
    C --> E["Kỳ gốc OFF và kỳ hiệu chỉnh ON"]
    E --> F["Lọc Hard hoặc xếp hạng lại Soft"]
    D --> F
    F --> G["RQ1 · Chất lượng thứ hạng"]
    F --> H["RQ2 · Độ đầy đủ bằng chứng"]
    F --> I["Chatbot · Câu trả lời và trang nguồn"]
    C --> J["Benchmark · Độ chính xác của kỳ"]
```

[Chatbot](apps/chatbot/README.md) xử lý PDF người dùng chọn. [Thực nghiệm](docs/EXPERIMENTS.md) dùng bộ câu hỏi và nhãn đã khóa để so sánh OFF/ON trên cùng tập ứng viên.

## Kết quả nghiên cứu

### SG-STR có gắn đúng kỳ cho từng giá trị?

Trên **3.621 dòng đủ điều kiện của Final v1**, PS-EM đo tỷ lệ dòng có đúng tập kỳ. VPM-EM yêu cầu từng giá trị khớp đúng kỳ theo thứ tự cột. Khi đủ căn cứ, SG-STR công bố quyết định xác minh hoặc hiệu chỉnh. **Đúng khi công bố** tính trên các dòng có quyết định này. **Độ phủ** cho biết chúng chiếm bao nhiêu phần trăm tổng số dòng.

| Phương pháp | PS-EM | VPM-EM | Đúng khi công bố (PS-EM) | Độ phủ |
| --- | ---: | ---: | ---: | ---: |
| Kỳ trích xuất gốc | 28,86% | 28,86% | — | 0,00% |
| Rule-Based | 42,72% | 42,67% | 89,08% | 32,37% |
| Semantic V3 | 42,72% | 42,67% | 88,98% | 35,60% |
| Pre-HSV | 42,72% | 42,67% | 88,25% | 33,36% |
| SG-STR v1.0 | 44,46% | 44,41% | 93,54% | 33,33% |
| **SG-STR v1.1** | **42,28%** | **42,23%** | **93,09%** | **31,15%** |

**v1.1** được chọn trên tập Adaptation trước khi đánh giá Final. Trên Final v1, phiên bản này sửa đúng 486 dòng theo PS-EM. **v1.0 đạt PS-EM cao hơn** với chênh lệch 79 dòng, tập trung ở cột số đầu kỳ trong hai báo cáo NLG và CII. [Kết quả và giới hạn](docs/CURRENT_STATE.md) · [Phân tích từng thành phần](docs/EXPERIMENTS.md#benchmark)

### Hiệu chỉnh kỳ ảnh hưởng thế nào đến truy hồi và bằng chứng?

**RQ1** đo khả năng tìm và xếp hạng đoạn liên quan trên 87 câu hỏi. **RQ2** đo tỷ lệ yêu cầu bằng chứng được đáp ứng (Coverage) và tỷ lệ câu hỏi có đủ mọi bằng chứng bắt buộc (Sufficiency) trên 81 câu đủ điều kiện.

| Xếp hạng | RQ1 Recall@5 | RQ1 nDCG@5 | RQ2 Coverage@5 | RQ2 Sufficiency@5 |
| --- | ---: | ---: | ---: | ---: |
| BM25 | 42,28% | 35,87% | 30,64% | 28,40% |
| Hard OFF | 37,91% | 37,05% | 28,42% | 25,93% |
| Hard ON | 45,13% | 43,65% | 38,29% | 34,57% |
| Soft OFF | 61,80% | 53,59% | 41,50% | 39,51% |
| Soft ON | 63,33% | 54,32% | 51,38% | 48,15% |

[Lượt chấm chính thức ngày 24/12/2026](results/rq1_rq2/final-official-20261224/ACCEPTANCE.md) dùng 8.700 nhãn RQ1 đã phân xử. Với RQ2 ở chế độ `usable_confirmed`, Soft tăng từ **32 lên 39 trên 81 câu**. Cả bảy câu tăng đều thuộc FPT. [Kiểm thử ứng dụng](results/chatbot/revision/TONG_KET.md) có giao thức và mẫu số riêng.

Chấm lại từ thứ hạng đã lưu trong một thư mục đầu ra mới bằng lệnh sau.

```powershell
python main.py evaluate --run-dir results/rq2/frozen-gold-20261224 --official --output-dir review_replay
```

<a id="chay-nhanh"></a>
## Chạy nhanh chatbot

Dùng PowerShell tại thư mục chứa `main.py` với Python 3.11+, Node.js và Tesseract OCR. Xem [cài đặt và chuẩn bị dữ liệu](docs/INSTALLATION.md) khi thiết lập máy mới. Bạn có thể tải báo cáo riêng lên hoặc dùng [mẫu FPT có sẵn](docs/DEMO.md#fpt) trong `data/pdf/`.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r apps/chatbot/backend/requirements.txt
npm.cmd ci --prefix apps/chatbot/frontend
npm.cmd run build --prefix apps/chatbot/frontend
python main.py check --target chatbot
python main.py chatbot
```

Mở [127.0.0.1:8000](http://127.0.0.1:8000), chọn **Demo** để chạy cục bộ không cần API key. Tại tab **SG-STR**, bấm **Dùng mẫu FPT quý II/2026**, chọn dòng doanh thu rồi bấm **Hỏi trong Chat**. Tắt SG-STR, gửi câu hỏi và chọn **Hỏi lại với SG-STR bật** để so sánh hai lượt trên cùng PDF.

![Chatbot hiển thị bốn giá trị khi tắt SG-STR và chọn đúng doanh thu quý II khi bật SG-STR](docs/assets/chat-fpt.png)

## Đối chiếu lịch sử với `--current-gold`

Lệnh sau dùng thứ hạng cũ với nhãn hiện có. Để kiểm chứng bảng chính thức ngày 24/12/2026, dùng `--official` ở trên.

Trong terminal đã kích hoạt môi trường Python, chạy lệnh dưới đây để chấm thứ hạng có sẵn bằng nhãn hiện tại. Lệnh ghi kết quả mới vào `results/rq2/`. Xem [cách đọc số liệu](docs/EXPERIMENTS.md#doi-chieu) để đối chiếu.

```powershell
python main.py evaluate --run-dir chunk/benchmark/results/rq1_rq2_sgstr_ablation_20261216/evaluation --current-gold
```

## Mã nguồn và tài liệu

| Vị trí | Nội dung |
| --- | --- |
| [src/](src/) | Xử lý PDF, [SG-STR](src/sgstr/README.md), trích xuất thông tin câu hỏi và truy hồi |
| [apps/chatbot/](apps/chatbot/README.md) | React, FastAPI, lưu trữ tài liệu và API |
| [data/](data/) và [configs/](configs/) | Dữ liệu nghiên cứu, nhãn và cấu hình |
| [chunk/benchmark/](chunk/benchmark/src/README.md) | Đánh giá SG-STR trên từng dòng bảng |
| [experiments/](experiments/README.md) và [results/](results/README.md) | Chạy, chấm và phân tích RQ1/RQ2 |
| [tests/](tests/) | Kiểm thử mã nguồn và tích hợp |

### Nghiên cứu và tái lập

- [Đầu vào và kết quả chính thức](docs/CURRENT_STATE.md)
- [Chấm lại SG-STR, RQ1 và RQ2](docs/EXPERIMENTS.md)
- [Hồ sơ chatbot thực nghiệm](results/chatbot/experimental-release/ARTIFACT_INDEX.md) và [cách kiểm tra](results/chatbot/experimental-release/REPRODUCIBILITY.md). Demo ON đạt 68/68 ca tự động trên hai PDF FPT, không gọi mô hình. Các lượt Ollama và bản phát triển được đánh giá riêng.

### Sử dụng và phát triển ứng dụng

- [Cài đặt, kiểm thử và bàn giao](docs/INSTALLATION.md)
- [Kiến trúc hệ thống và luồng dữ liệu](docs/ARCHITECTURE.md)
- [Demo trên PDF mẫu và tài liệu riêng](docs/DEMO.md)
