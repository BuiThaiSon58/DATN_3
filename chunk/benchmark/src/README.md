# Mã nguồn benchmark

- `sgstr/` chứa mã phương pháp trong workspace.
- `baselines/` và `ablations/` chứa mã cho cấu hình đối chứng và ablation.
- `evaluation/` chứa evaluator đã khóa checksum trong Method Freeze.

**SG-STR v1.1 là bản Final.** Dùng snapshot có SHA-256 trong [release v1.1](../releases/v1.1/RELEASE_INDEX.json) và cấu hình trong [Method Freeze](../results/method_freeze/FINAL_EVALUATION_CONFIG_MANIFEST.json) khi thực hiện Final. Các đường dẫn import và evaluator ở đây được giữ để duy trì tương thích với cấu hình đã khóa.

## Chạy thủ công từng cấu hình

Ví dụ PowerShell từ thư mục gốc repository. Lệnh mặc định chỉ in cấu hình và đường dẫn sẽ dùng.

```powershell
$runner = 'chunk/benchmark/src/run_manual.py'
python -B $runner list
python -B $runner infer --dataset final_v1 --method sgstr_v1_1
```

Để chạy tất cả cấu hình trên cùng một dataset, dùng `infer --dataset final_v1 --method all` hoặc đổi dataset thành `final_v2`. Thêm `--execute` để chạy thật. Runner in `Batch directory` và lưu mỗi cấu hình vào một thư mục con trong đó. Nếu một cấu hình lỗi, batch dừng và giữ các đầu ra đã ghi. Khi chấm, truyền thư mục con của cấu hình tương ứng cho `evaluate --run-dir`. Extracted xuất hiện trong kết quả chấm kỳ gốc.

Sau khi được phép chạy, thêm `--execute` vào lệnh inference. Runner tự tạo thư mục mới trong `benchmark/results/` và in đường dẫn ở dòng `Run directory`. Lượt xem trước chỉ in đường dẫn dự kiến. Nếu muốn tự đặt tên, truyền `--run-dir` dưới `benchmark/results/` và chọn tên thư mục chưa tồn tại. Runner kiểm tra đầu vào đã khóa và giải nén đúng snapshot vào thư mục tạm. Inference nhận đường dẫn PDF và chunks. Gold chỉ được mở khi thực thi chấm.

```powershell
$run = 'đường dẫn Run directory của lượt inference đã hoàn thành'
python -B $runner evaluate --dataset final_v1 --method sgstr_v1_1 --run-dir $run
```

Lệnh evaluate trên là bản xem trước. Chỉ thêm `--execute` sau khi đã hoàn thành và khóa kết quả inference. Bước chấm kiểm tra provenance và checksum của đầu ra trước khi gọi evaluator đã khóa.

Các phương pháp chạy riêng gồm `rule_based`, `semantic_v3`, `pre_hsv`, `sgstr_v1_0` và `sgstr_v1_1`. `extracted` lấy từ các metric gốc trong kết quả chấm. Dùng `--dataset final_v2` để chọn tập phân tích độ nhạy OCR. Lệnh evaluate chấm toàn bộ cohort của phiên bản đã chọn. Phân tích ghép cặp dùng manifest riêng của Final v2.
