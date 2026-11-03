# RQ2 — Ghi chú về biểu đồ metric

## Trạng thái dữ liệu

Bốn hình trong thư mục `charts/` hiện là **minh họa bằng dữ liệu tổng hợp**, không phải kết quả trên 81 truy vấn RQ2. Mỗi hình đều có cảnh báo màu đỏ để không bị trích dẫn nhầm như kết quả nghiên cứu.

Chưa thể vẽ kết quả chính thức vì `unit_support.jsonl` chưa được phát hành, support mapping chưa final và manifest vẫn đặt `evaluation_ready=false`. Việc tạo hình không đọc Gold/support draft, không tính metric trên benchmark và không thay đổi RQ1.

## Ý nghĩa các hình

1. `01_evidence_unit_coverage_at_k_illustrative.png`: tỷ lệ trung bình các required evidence units được Top-k bao phủ đầy đủ. Đường càng cao nghĩa là một phương pháp đưa được nhiều đơn vị bằng chứng hoàn chỉnh vào Top-k hơn.
2. `02_sufficiency_at_k_illustrative.png`: tỷ lệ truy vấn có toàn bộ required units được bao phủ. Một truy vấn thiếu chỉ một unit vẫn nhận `Sufficiency@k=0`.
3. `03_pool_sufficiency_rate_illustrative.png`: tỷ lệ truy vấn mà toàn bộ frozen Top-30 đã chứa ít nhất một complete support set cho mọi unit. Metric này không phụ thuộc thứ tự ranking.
4. `04_first_sufficient_rank_illustrative.png`: phân bố vị trí sớm nhất mà ranking trở nên sufficient. Cột `Không đạt` giữ lại các truy vấn không đủ bằng chứng ở mọi prefix hiện có.

Hai hình Coverage và Sufficiency tách riêng `ALL_ELIGIBLE` với `POOL_SUFFICIENT_ONLY`. Cách trình bày này giúp phân biệt giới hạn của candidate pool với giới hạn của ranking.

## Cách tái tạo hình minh họa

Từ thư mục gốc repository:

```powershell
python -B -X utf8 data/output/rq2/metrics_foundation/plot_rq2_metrics.py
```

Sau khi Gold support, K và protocol được phê duyệt, script có thể đọc một JSON object hoặc danh sách object theo đúng interface của `aggregate_rq2_metrics`:

```powershell
python -B -X utf8 data/output/rq2/metrics_foundation/plot_rq2_metrics.py `
  --input <approved_metric_results.json> `
  --output-dir <approved_chart_directory>
```

Không được dùng chế độ `--input` để bỏ qua official-evaluation gate. File đầu vào phải là kết quả đã được tạo bởi quy trình RQ2 chính thức sau khi toàn bộ điều kiện phát hành được đáp ứng.
