# Kết quả benchmark

| Vị trí | Vai trò |
| --- | --- |
| `final_test/` | Vị trí dành cho lượt Final. Tại thời điểm tổ chức lại, chưa chạy inference. |
| `method_freeze/` | Snapshot được chọn, giao thức và các cấu hình thực nghiệm đã khóa. |
| `begin_period_v1_1/` | Hồ sơ nghiên cứu Phase 1–3, snapshot v1.1 gốc, Gold Adaptation và hậu kiểm. |
| `development/`, `adaptation/`, `sgstr_v1_0_analysis_20261128/` | Kết quả và phân tích lịch sử. |
| `pre_freeze_verification/`, `final_method_selection_audit/` | Hồ sơ xác minh và phân xử phục vụ chọn phương pháp. |

Gold và manifest dữ liệu nằm trong [Final v1](../data/final_test/freeze/FINAL_GOLD_V1_FREEZE_MANIFEST.json) và [Final v2](../data/final_test_v2/freeze/FINAL_V2_FREEZE_MANIFEST.json). [Bảng đường dẫn tương thích](artifact_paths.json) là hồ sơ của các lượt trước. [Quy tắc dọn audit](../docs/BENCHMARK_ARTIFACT_RETENTION.md) ghi các phụ thuộc cần giữ.
