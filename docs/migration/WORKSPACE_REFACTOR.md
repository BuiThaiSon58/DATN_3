# Biên bản tổ chức lại workspace SG-STR

Ngày 17/12/2026. [Bản đồ từng tệp](../WORKSPACE_FILE_MAP.json) ghi vị trí trước và sau refactor. [README](../../README.md) tập trung các lệnh bàn giao.

## Thay đổi

- Đưa runtime SG-STR, truy cập nguồn, SRL, căn chỉnh tiêu đề, các cấu hình resolver, HSV, TCC và quyết định về `src/sgstr/`. Mã benchmark ở đường dẫn cũ gọi module dùng chung qua tệp chuyển tiếp. Runner chuẩn của benchmark tiếp tục mở snapshot đã khóa.
- Hợp nhất 21 tệp Python trùng byte giữa parser gốc và `chunk/pipeline_v2`. Chuyển bảy tệp có hành vi hình học khác sang `src/geometry/`. Phần dựng lại corpus RQ giữ đường chunking theo schema đã khóa.
- Đưa runner, metric, script annotation và test của RQ1/RQ2 về `experiments/` và `tests/`. RQ2 có năm nhóm script theo nghiệp vụ thực tế. Bộ chấm Coverage/Sufficiency được chuyển khỏi thư mục kết quả và giữ nguyên logic.
- Đưa cấu hình workspace vào `configs/`. `main.py` cung cấp các lệnh xử lý PDF, so sánh RQ1/RQ2 và chấm ranking có sẵn. Kết quả RQ mới ghi vào `results/`.

## Đối chiếu

| Kiểm tra | Kết quả |
| --- | --- |
| Bộ test mặc định sau refactor | 346 đạt. Ba test từng yêu cầu cấu trúc master RQ2 lịch sử được bỏ qua theo điều kiện sẵn có. |
| Inference SG-STR sau chuyển mã | Trên 150 dòng của một PDF RQ1, SHA-256 của `decisions.jsonl`, `source_evidence.jsonl` và `page_processing.jsonl` khớp với lượt đã lưu. |
| Bật tắt SG-STR dùng dự đoán đã lưu | BM25 Top 100 và cả bốn ranking Hard/Soft ON/OFF khớp checksum. Có 438 `KEEP_VERIFIED`, 90 `RECONCILE` được áp dụng và 586 `ABSTAIN` theo lượt RQ1/RQ2 đối chiếu. |
| Chấm cùng dữ liệu | RQ2 khớp metric lịch sử. RQ1 khớp logic trước refactor khi sử dụng cùng Gold hiện hành. Lượt RQ1 cũ dùng checksum nhãn relevance khác. |
| CLI | Kiểm tra môi trường, trợ giúp CLI, liệt kê sáu cấu hình benchmark, parse rồi chunk lại từ artifact và BM25 lưu trên đĩa. |
| Benchmark | Các tệp mà Method Freeze khóa trực tiếp khớp SHA-256. Lượt này chỉ chạy lại một PDF RQ1 cho kiểm tra tương đương. |

Không còn cặp tệp Python trùng byte trong các thư mục mã và test đang chạy. Các bản trùng thuộc hồ sơ đã khóa vẫn có thể tồn tại ở hai vị trí, gồm snapshot v1.1 ở đường dẫn phát hành và đường dẫn Method Freeze. BM25 Top 100 và chunks của lượt RQ đã lưu cũng được bảo toàn tại vị trí lịch sử. Lượt ghép cặp mới dùng đường dẫn và checksum corpus thay cho sao chép chunks gốc.

Sau refactor, bản chatbot minh họa đã được gỡ theo yêu cầu. App hiện hành lấy từ `UI_DATN/`, chuyển vào [apps/chatbot](../../apps/chatbot/README.md) với giao diện React, backend FastAPI và luồng xử lý PDF dùng chung.
