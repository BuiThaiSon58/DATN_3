# Tái lập inference Phase 2

Giải nén `sgstr_v1_1_candidate_locked_source.tar.gz` vào môi trường riêng. Chuẩn bị đúng các đầu vào theo đường dẫn và SHA-256 trong `INFERENCE_MANIFEST.json`. Registry Development chỉ lấy `record_id`, `chunk_id`, `benchmark_stratum` và `page_geometry_path`. Môi trường chạy lần này dùng PDF, OCR cache và chunks đã có. Để tái tạo đúng cơ chế lấy tọa độ Development, giữ đường dẫn tra cứu cũ `chunk/benchmark/source/page_geometry` vắng mặt như trong lượt chạy tham chiếu.

Từ gốc snapshot, thêm gốc snapshot, `chunk/benchmark/src` và `chunk/benchmark/src/sgstr` vào `PYTHONPATH`. Các entry point và chính sách cấu hình được ghi trong `run_candidate_locked.py` và `candidate_configs`. Cả hai lệnh sau ghi vào thư mục mới.

```powershell
python chunk/benchmark/src/sgstr/temporal_pipeline.py --output-dir <output> --e2-change-level SEMANTIC_V3 --semantic-publication-gate --c8-contract verified_membership
python chunk/benchmark/src/sgstr/pipeline.py --output-dir <output> --e2-change-level SEMANTIC_V3 --semantic-publication-gate --c8-contract verified_membership --deferred-root chunk/benchmark/data/adaptation/pdf --chunking-root chunk/benchmark/data/adaptation/chunks --include-pdf-manifest chunk/benchmark/data/adaptation/splits/<dev-or-test>/pdf_manifest.jsonl
```

Pre-HSV chọn `pre_verified_membership` và giữ cờ `--semantic-publication-gate`. Semantic V3 chọn `pre_verified_membership` và bỏ cờ này. Baseline Semantic V3 v1.0 Adaptation dev dùng lệnh Adaptation và cấu hình Semantic V3 với snapshot v1.0.

So sánh SHA-256 của `decisions.jsonl`, `source_evidence.jsonl` và `page_processing.jsonl` với manifest khóa. Thời gian chạy và đường dẫn tuyệt đối trong manifest của lượt chạy mới có thể khác theo máy. Mã nguồn runner legacy đặt dưới thư mục có tên `data/gold/rq1/rq1c_audit/experiment` trong snapshot. Nội dung cần tại đường dẫn đó là tệp Python runner, không chứa dữ liệu nhãn Gold.

`environment_inventory.json` ghi các phiên bản cài đặt thực tế, bao gồm OpenCV 5.0.0.93. Tệp `requirements.txt` của snapshot vẫn giữ giới hạn OpenCV từ release v1.0. Khi cần tái lập đúng môi trường lượt chạy, đối chiếu phiên bản thực tế đã ghi trước khi so sánh predictions.
