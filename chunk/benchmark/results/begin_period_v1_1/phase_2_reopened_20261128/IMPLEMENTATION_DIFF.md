# Đối chiếu mã nguồn SG-STR v1.0 và ứng viên v1.1

Snapshot ứng viên đóng gói lại 168 tệp của bản v1.0, thay đúng một tệp trong số đó và thêm một tệp mã nguồn. Bản vá đầy đủ nằm trong `implementation_locked.patch`.

| Tệp | Thay đổi |
|---|---|
| `chunk/benchmark/src/sgstr/temporal_pipeline.py` | Thu thập mệnh đề nguồn và các cặp số dư để kiểm chứng phạm vi. Gọi bộ phân giải mới tại nhánh `BEGIN_PERIOD` và gắn trace vào từng giả thuyết. |
| `chunk/benchmark/src/sgstr/begin_period.py` | Tách mệnh đề, xác minh vai trò của ngày và kiểm tra phạm vi bảng, cột. Chỉ phân giải khi còn đúng một ngày áp dụng và mọi ứng viên có thể làm đổi ngày đã được giải quyết. |
| `candidate_tests_final/test_begin_period.py` | Kiểm tra bằng chứng đủ hoặc thiếu, các ngày cạnh tranh, phạm vi bảng và cột, mệnh đề nguồn thực và atomic `ABSTAIN`. |
| `candidate_configs/*.json` | Định danh resolver ứng viên và ghi lại cấu hình SG-STR, Pre-HSV, Semantic V3. |

167 tệp còn lại trong snapshot khớp SHA-256 của v1.0. Các trường context mới chỉ được đọc ở nhánh `BEGIN_PERIOD`. Regression so sánh toàn bộ đầu ra của các dòng ngoài nhánh này, SRL trên cả ba tập và các giả thuyết thời gian cùng được thực thi ở hai phiên bản. `CHANGED_RECORDS.jsonl` lưu các giả thuyết được thực thi tiếp hoặc dừng sớm do thay đổi tại `BEGIN_PERIOD`.
