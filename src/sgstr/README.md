# SG-STR trong workspace

SG-STR xác minh kỳ của giá trị trên dòng bảng tài chính dựa trên PDF nguồn. `source_access.py` dùng dữ liệu hình học đã có, đọc lớp chữ của PDF và có thể bật OCR fallback. `source_row.py` định vị dòng. `header_alignment.py`, `temporal_pipeline.py` và `begin_period.py` tạo ánh xạ giá trị–kỳ. `checks/` kiểm tra phạm vi tiêu đề, xung đột và quyết định cả dòng.

`integration.py` cung cấp các hàm `run_sgstr`, `load_inference` và `apply_sgstr`. Adapter chỉ áp dụng `RECONCILE` khi có ánh xạ đầy đủ. `KEEP_VERIFIED` và `ABSTAIN` giữ kỳ trích xuất. Đầu vào là chunks và PDF, còn đầu ra gồm quyết định, ánh xạ kỳ, trace nguồn và manifest. Ánh xạ giữ `chunk_id`, thứ tự giá trị và giá trị gốc.

Cấu hình tích hợp v1.1 trong [sgstr.yaml](../../configs/sgstr.yaml) bật Semantic V3, publication gate, HSV `verified_membership` và OCR fallback. [Method Freeze](../../chunk/benchmark/results/method_freeze/METHOD_FREEZE_MANIFEST.json) là nguồn của cấu hình đánh giá chính thức. Benchmark chạy snapshot theo giao thức riêng.
