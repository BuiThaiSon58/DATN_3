# E1 Weight Optimization — Preparation Package

Thư mục này chuẩn bị dữ liệu và thiết kế cho thực nghiệm tối ưu **E1 — Source Row Localization**. Đây chưa phải kết quả tối ưu và không thay đổi SG-STR hiện hành.

## Các file

- `PROTOCOL.md`: thiết kế thực nghiệm, tiêu chí hợp lệ và kế hoạch triển khai.
- `config.json`: cấu hình dự kiến cho baseline, không gian tìm kiếm và chính sách chọn mô hình.
- `gold_schema.json`: schema annotation dòng nguồn độc lập.
- `gold_worklist.jsonl`: 878 record đã có annotation `FIRST_PASS`; gồm 812 record ban đầu và 66 `table_row` hợp lệ từ `AAM_Baocaotaichinh_2025_Kiemtoan.pdf`. Đây chưa phải Gold đã second-review hoặc khóa.
- `candidates.jsonl`: fixed candidate pools cho đủ 878 record, gồm 66 pool AAM được sinh bổ sung bằng cùng bốn đặc trưng E1.
- `manifest.json`: nguồn, số lượng, SHA-256 và trạng thái của package.

## Kết quả chạy

- `optimize_e1.py`: sinh bổ sung candidate pool AAM và chạy coarse/fine grid search.
- `optimization_results.csv`: toàn bộ cấu hình trọng số, threshold và margin đã thử.
- `best_config.json`: baseline, cấu hình được chọn, metric và giới hạn diễn giải.
- `E1_OPTIMIZATION_REPORT.md`: báo cáo tổng hợp.
- `run_manifest.json`: hash đầu vào/đầu ra của lần chạy gần nhất.
- `plot_e1_results.py`: tái tạo ba biểu đồ thực nghiệm từ `optimization_results.csv`.
- `e1_optimization_history.png`, `e1_risk_coverage_curve.png`, `e1_threshold_margin_heatmap.png`: các hình dùng trong báo cáo.

Cấu hình được chọn chưa tự động ghi đè vào SG-STR/E1 chính. Việc áp dụng cần chờ review vì Gold hiện chỉ chứa `UNIQUE_MATCH` và candidate pools là fixed hypotheses do baseline sinh.

## Thứ tự sử dụng

1. Review `gold_worklist.jsonl` theo PDF; không xem `candidates.jsonl`, B/L/V/T hoặc output SG-STR.
2. Kiểm tra đặc biệt các record có `annotation_basis=PDF_DIRECT_SOURCE_GEOMETRY_VERIFICATION`.
3. Chuyển record đã xác minh sang `SECOND_REVIEW`/`RESOLVED`, rồi khóa Gold source-row alignment.
4. Đánh giá candidate-generation recall.
5. Sau đó mới dùng `candidates.jsonl` để chạy fixed-candidate scoring và tối ưu trên development/validation.
6. Chỉ đánh giá cuối cùng trên PDF mới chưa từng dùng để phát triển.

## Trạng thái quan trọng

- 20 PDF hiện tại đã được dùng hoặc quan sát trong benchmark SG-STR, nên toàn bộ được xem là **open development data**.
- Nhãn temporal hiện có không phải Gold định vị dòng nguồn và không được sao chép sang Gold E1.
- `candidates.jsonl` phụ thuộc E1 baseline Top-N, vì vậy không đủ để tuyên bố hiệu quả end-to-end.
- Cần bổ sung PDF/doanh nghiệp mới để tạo final blind test.
- First-pass hiện có 878 `UNIQUE_MATCH`, không có `NO_MATCH` hoặc `AMBIGUOUS`; cần bổ sung các ca khó/negative độc lập trước khi đánh giá đầy đủ quyền từ chối.

