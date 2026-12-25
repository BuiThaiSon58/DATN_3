# Cài đặt, kiểm thử và bàn giao

[Trang chính](../README.md) · [Demo chatbot](DEMO.md) · [Thực nghiệm](EXPERIMENTS.md) · [Kiến trúc](ARCHITECTURE.md)

Các ví dụ dùng PowerShell trên Windows. Mở terminal tại thư mục gốc của dự án, nơi có `main.py`. Để chạy chatbot, làm theo phần cài đặt rồi chuyển sang [khởi động ứng dụng](DEMO.md#demo). Để kiểm chứng số liệu mà không xử lý lại PDF, xem [chấm lại thứ hạng đã lưu](EXPERIMENTS.md#doi-chieu).

<a id="cai-dat"></a>
## 1. Chuẩn bị môi trường phát triển

[Thông số các đợt thực nghiệm](../results/chatbot/experimental-release/CONFIGURATION.md) được lưu riêng.

### Python và thư viện

Dùng Python 3.11 trở lên. Môi trường đã chạy thử dùng Python 3.12 và Node.js 22. Node.js và npm dùng để build hoặc phát triển giao diện React.

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r apps/chatbot/backend/requirements.txt
python -m pip install pytest
```

File requirements của backend đã bao gồm `requirements.txt` ở gốc. Nếu chỉ chạy nghiên cứu, có thể cài bằng `python -m pip install -r requirements.txt`. Để chạy cả kiểm thử tích hợp chatbot, dùng bộ thư viện đầy đủ ở trên.

Mỗi lần mở terminal mới, kích hoạt lại môi trường bằng `.\.venv\Scripts\Activate.ps1`. Nếu PowerShell chặn script, thay `python` trong các lệnh bằng `.\.venv\Scripts\python.exe`.

### OCR và dữ liệu

Cài Tesseract OCR để xử lý PDF scan. Cấu hình mặc định dùng `C:\Program Files\Tesseract-OCR\tesseract.exe`, độ phân giải 250 DPI và thư mục `data/tessdata/` chứa `vie.traineddata`, `eng.traineddata`, `osd.traineddata`. Tệp `osd` phục vụ nhận diện hướng trang. [Cấu hình OCR](../configs/parsing.yaml) · [Dữ liệu ngôn ngữ](../data/tessdata/README.md)

Nếu Tesseract hoặc dữ liệu ngôn ngữ ở vị trí khác, đặt các biến sau trong terminal đang chạy Python. Thay đường dẫn bằng vị trí thực tế trên máy.

```powershell
$env:SGSTR_TESSERACT_CMD = 'C:\Program Files\Tesseract-OCR\tesseract.exe'
$env:TESSERACT_CMD = $env:SGSTR_TESSERACT_CMD
$env:Path = "$(Split-Path -Parent $env:TESSERACT_CMD);$env:Path"
Get-Command tesseract
tesseract --version
$env:TESSDATA_PREFIX = (Resolve-Path 'data\tessdata').Path
& $env:SGSTR_TESSERACT_CMD --list-langs
python main.py check
```

Xác nhận danh sách có `vie`, `eng` và `osd`. Lệnh `check` kiểm tra thư viện và dữ liệu dự án. Dùng `--list-langs` để kiểm tra trực tiếp OCR. Nếu gặp “tesseract is not installed or it's not in your PATH”, kiểm tra `Test-Path $env:TESSERACT_CMD`, đặt lại đường dẫn và khởi động lại backend trong cùng terminal. Trình đọc thông thường dùng `SGSTR_TESSERACT_CMD`, bộ đọc bổ sung bảng dùng `TESSERACT_CMD` hoặc PATH.

### Dữ liệu theo tác vụ

| Tác vụ | Cần chuẩn bị |
| --- | --- |
| Hỏi đáp PDF | Báo cáo do người dùng tải lên hoặc [mẫu FPT](DEMO.md#fpt). Chế độ Demo chạy cục bộ. |
| Tái lập số liệu từ thứ hạng | [Thư mục lưu thứ hạng](../chunk/benchmark/results/rq1_rq2_sgstr_ablation_20261216/evaluation/), bộ câu hỏi, chunks và nhãn RQ hiện tại. |
| Chạy lại BM25 → Hard/Soft | 8 PDF trong `data/pdf/`, metadata, corpus, câu hỏi và Gold. Xem [đầu vào và ba cách chạy](EXPERIMENTS.md#thuc-nghiem). |
| Benchmark Final | Cần bộ PDF riêng, snapshot, OCR cache và các tệp theo manifest của [Final v1 hoặc v2](EXPERIMENTS.md#benchmark). Tám PDF của RQ phục vụ tập thực nghiệm khác. |

Kiểm tra môi trường tương ứng với tác vụ. Cờ `--rebuild-chunks` trong lệnh `check` bổ sung kiểm tra OCR. Lệnh chạy ghép cặp mặc định cần cả corpus chunk có sẵn.

```powershell
python main.py check --target chatbot
python main.py check --target research
python main.py check --target research --rebuild-chunks
Get-ChildItem data/pdf -Filter *.pdf
```

Kiểm tra từng dòng `[MISSING]` trước khi chạy tác vụ tương ứng. Dòng `RQ2: diagnostic evaluation` cho biết trạng thái bộ nhãn. Lệnh `check` chỉ kiểm tra một số tệp và thư mục đầu vào. Runner sẽ xác minh checksum khi thực thi.

### Giao diện chatbot

Chạy hai lệnh npm khi cài lần đầu hoặc sau khi cập nhật giao diện. Dùng `npm.cmd` để gọi npm từ PowerShell trên Windows.

```powershell
npm.cmd ci --prefix apps/chatbot/frontend
npm.cmd run build --prefix apps/chatbot/frontend
```

Khi build thành công, chạy `python main.py chatbot` và mở [ứng dụng](http://127.0.0.1:8000). Xem [chọn mô hình và cấu hình backend](DEMO.md#demo) để tùy chỉnh.

<a id="ban-giao"></a>
## 2. Kiểm thử, xử lý lỗi và bàn giao

### Kiểm thử

```powershell
python -m pytest -q tests/integration
python -m pytest -q -rs
```

Lệnh đầu chạy kiểm thử tích hợp. Lệnh sau chạy toàn bộ các bộ test trong [pyproject.toml](../pyproject.toml) và in lý do các bài bị bỏ qua. Số ca phụ thuộc phiên bản và phạm vi lựa chọn. Ghi lại lệnh và kết quả của lần chạy mới.

### Lỗi thường gặp

| Hiện tượng | Cách xử lý |
| --- | --- |
| `ModuleNotFoundError` | Kiểm tra `python -c "import sys; print(sys.executable)"` và cài requirements bằng chính Python đó. |
| Trang chủ chỉ hiện thông tin API | Build frontend theo mục 1, dừng và khởi động lại backend để nạp `frontend/dist/`. |
| Cổng 8000 đang được dùng | Mở ứng dụng đang chạy hoặc dùng `python main.py chatbot --port 8001` rồi vào `http://127.0.0.1:8001`. Vite mặc định vẫn trỏ tới 8000. |
| Thiếu Tesseract hoặc ngôn ngữ OCR | Kiểm tra các biến môi trường ở mục 1, đường dẫn file `.traineddata` và chạy lại lệnh `check`. |
| Thiếu `source_evidence.jsonl` khi tái dùng suy luận | Khôi phục thư mục suy luận đầy đủ hoặc chạy cách A ở mục 3. |
| `FileExistsError` khi chạy thí nghiệm | Chọn tên thư mục mới hoặc để runner tự đặt tên. Giữ kết quả cũ để đối chiếu. |
| Checksum không khớp | Kiểm tra đúng phiên bản PDF, corpus, nhãn, manifest, snapshot và cache. Phục hồi tệp gốc theo manifest của lượt chạy. |
| RQ2 báo thiếu `ranking_sha256` | Kiểm tra `$run` có trỏ tới kết quả `rq1-rq2` với đủ bốn tệp `*_top30.jsonl`. |

### Thành phần cần chuyển sang máy khác

1. **Mã nguồn và cấu hình** gồm `main.py`, `config.py`, `requirements.txt`, `pyproject.toml`, `src/`, `configs/`, `experiments/`, `apps/chatbot/`, `tests/` và các bộ kiểm thử trong `chunk/`. Giữ `package-lock.json` để chạy `npm ci`.
2. **Dữ liệu RQ và demo** gồm `data/pdf/`, `data/metadata/`, `data/chunks/`, `data/queries/`, `data/gold/` và `data/tessdata/`. Kiểm tra đủ PDF trên máy nhận. [Cấu hình đường dẫn](../configs/paths.yaml)
3. **Kết quả tái lập** gồm cả thư mục lượt chạy trong `results/rq1_rq2/` nếu cần chấm lại. Để dùng [cách B](EXPERIMENTS.md#thuc-nghiem), bàn giao thêm thư mục suy luận đủ trace. Để chạy benchmark độc lập, giữ cấu trúc `chunk/benchmark/` với bộ Final tương ứng, mã nguồn, bản phát hành, snapshot, cache và manifest đã khóa.
4. **Kiểm tra bản bàn giao** bằng các lệnh `check`, demo mẫu FPT và chấm lại một lượt đã lưu. Git đang theo dõi 8 PDF của bộ RQ. Theo [.gitignore](../.gitignore), PDF mới, `source_evidence.jsonl` và `storage/` bị bỏ qua mặc định. Đối chiếu các tệp này khi chuyển dữ liệu riêng. Chỉ chia sẻ `.env.example` cho phần cấu hình bí mật. Loại `.env`, khóa API, thông tin đăng nhập, lịch sử chat cá nhân và thư mục tham khảo `UI_fullstack/` khỏi gói nộp.
