# Thực nghiệm RQ1/RQ2

- `rq1/` chứa pipeline, cấu trúc pool, chuẩn bị nhãn, metric xếp hạng và phân tích.
- `rq2/` chứa công cụ gán nhãn, metric Coverage/Sufficiency và bộ chấm ranking đã lưu.
- `rq1_rq2/` chạy so sánh SG-STR OFF/ON trên cùng BM25 Top 100, với bốn ranking Hard/Soft.

```powershell
python main.py check --target research
python main.py rq1
python main.py rq1-rq2 --help
python main.py rq2 --run-dir <thu_muc_ket_qua>
```

Các lượt RQ mới ghi vào [results](../results/README.md). Phép chấm lại mặc định xác minh các checksum trong manifest. Cờ `--current-gold` phục vụ chấm lại bằng revision nhãn nghiên cứu hiện tại và ghi các hash đã đổi vào manifest mới. Gold RQ2 hiện hỗ trợ đánh giá chẩn đoán theo [manifest](../data/gold/rq2/manifest.json).
