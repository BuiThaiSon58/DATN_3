# E1 scoring and selective-decision audit

Thư mục này lưu audit kết luận rằng fixed Top-5 hiện tại không cung cấp căn cứ thay đổi trọng số E1.

## File chính

- `gold_worklist.jsonl`: 878 Gold source-row records.
- `candidates.jsonl`: fixed Top-5 candidate hypotheses.
- `run_e1_audit.py`: chạy lại baseline threshold–margin audit.
- `e1_selective_decision_audit.csv`: 25 điểm vận hành.
- `audit_summary.json`: kết quả chính có cấu trúc.
- `E1_SCORING_AUDIT_REPORT.md`: báo cáo tổng hợp.
- `e1_risk_coverage_curve.png`: quan hệ safety–coverage.
- `e1_threshold_margin_heatmap.png`: độ nhạy threshold–margin.
- `manifest.json`: SHA-256 đầu vào và đầu ra.

Không dùng thư mục này để tuyên bố bộ trọng số mới hoặc cải thiện localization accuracy.
