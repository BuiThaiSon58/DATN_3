# Tình trạng nghiên cứu và ứng dụng ngày 25/12/2026

- [Gold RQ1 sau phân xử](../data/gold/rq1/final_top100/manifest.json) có 8.700 nhãn trên 87 câu, 119 liên quan và 8.581 không liên quan. [Hồ sơ vòng đầu](../data/gold/rq1/RQ1_TOP100_ANNOTATION_REPORT.md) còn bốn cặp chờ.
- [Gold RQ2](../data/gold/rq2/manifest.json) có 81 câu, 155 đơn vị, 6.482 nhãn, 131 nhóm và 17 ánh xạ kỳ đủ điều kiện. [Thứ hạng đầu vào](../results/rq2/frozen-gold-20261224/) và [kết quả chính thức](../results/rq1_rq2/final-official-20261224/ACCEPTANCE.md) được lưu riêng. [Chấm bằng --official](EXPERIMENTS.md#doi-chieu).
- [Hồ sơ phiên bản chatbot](../results/chatbot/experimental-release/ARTIFACT_INDEX.md) phân biệt kết quả lưu trữ, kiểm tra hiện vật và [ứng dụng đang phát triển](DEMO.md).

## Ghi nhận lịch sử ngày 17/12/2026

SG-STR v1.1 là phương pháp chính thức của đồ án. v1.0 là phiên bản ban đầu và đối chứng cho cải tiến số dư đầu kỳ. Pipeline RQ1/RQ2 dùng SG-STR để đối chiếu truy hồi và độ đầy đủ bằng chứng. [Lệnh chạy](../README.md)

UI DATN nằm trong `apps/chatbot/`. Các PDF được chọn đi qua chunking, SG-STR cho dòng bảng và truy hồi BM25. Kết quả có liên kết tới trang nguồn. [Hướng dẫn webapp](../apps/chatbot/README.md)

## Phiên bản và dữ liệu

- [Method Freeze](../chunk/benchmark/results/method_freeze/METHOD_FREEZE_MANIFEST.json) khóa snapshot, evaluator, cấu hình và giao thức. Phase 3 bảo toàn kết luận lịch sử `RETAIN_V1_0` do A05/A07. Quyết định chính thức chọn v1.1 được đưa ra trên Adaptation trước Final.
- Adaptation test trên Gold revision 124 có 997 dòng. v1.0 đúng 716 (71,82%), v1.1 đúng 840 (84,25%) theo cả hai chỉ số. Công bố sai giảm từ 26 xuống 13.
- [Final v1](../chunk/benchmark/data/final_test/freeze/FINAL_GOLD_V1_FREEZE_MANIFEST.json) đã suy luận và chấm. Có 3.669 dòng, 3.621 dòng đủ điều kiện trên 41 PDF và 48 dòng EXCLUDED. Gold có 174 hiệu chỉnh kỳ tích lũy. Có 853 ánh xạ P3 ngoài mẫu chưa kiểm tra trực quan.
- [Final v2](../chunk/benchmark/data/final_test_v2/freeze/FINAL_V2_FREEZE_MANIFEST.json) đã khóa cho phân tích độ nhạy OCR. Có 3.686 dòng đủ điều kiện, 48 dòng EXCLUDED và tập ghép cặp 3.601 dòng đủ điều kiện. Hồ sơ hiện hành chưa ghi nhận kết quả suy luận hoặc chấm Final v2.

## Kết quả chính trên Final v1

| Cấu hình | PS-EM | VPM-EM | Tỷ lệ công bố đúng theo PS-EM | Độ phủ |
|---|---:|---:|---:|---:|
| Extracted | 28,86% | 28,86% | — | 0,00% |
| Rule-Based | 42,72% | 42,67% | 89,08% | 32,37% |
| Semantic V3 | 42,72% | 42,67% | 88,98% | 35,60% |
| Pre-HSV | 42,72% | 42,67% | 88,25% | 33,36% |
| SG-STR v1.0 | 44,46% | 44,41% | 93,54% | 33,33% |
| SG-STR v1.1 | 42,28% | 42,23% | 93,09% | 31,15% |

V1.1 sửa đúng 486/2.576 dòng sai ban đầu theo PS-EM. Có 1.050 công bố đúng và 78 công bố sai trên 1.128 dòng công bố. Quan sát 0 dòng đúng bị sửa sai theo PS-EM. Chênh lệch 79 dòng đúng giữa v1.0 và v1.1 tập trung ở cột đầu kỳ tại NLG Q3/2026 (67) và CII Q3/2026 (12).

## Hậu kiểm và bàn giao

- Hậu kiểm phân biệt thiếu bằng chứng nguồn, mất liên kết khi trích xuất hoặc biểu diễn, và giới hạn diễn giải ngữ nghĩa. EX1 ghi nhận ngày lịch bị hiểu thành thời lượng. EX2 có một ca cải thiện khi khôi phục nhóm cột. EX3 tại T22 vẫn trả 0 vùng sau khi thử sửa token OCR.
- Hồi quy TTC/SPDI đã kết thúc với quyết định giữ BASE v1.1. A hòa mốc. B/AB mất độ phủ quá ngưỡng ở Development test. Hồ sơ không ghi nhận bản v1.2 được chọn.
- Trên nhánh làm việc, [slide tổng kết](../output/sgstr_thesis/SGSTR_BAO_CAO_TONG_KET.pptx) có sẵn. Bản bảo vệ 31 slide chính và 13 phụ lục, bản Word, mã LaTeX, gói kiểm chứng và bảng kết quả Final v1 được lưu trong commit `546600b` của nhánh thực nghiệm. Xem bảng đường dẫn trong [Master Context](MASTER_CONTEXT.md).
- Gói chấm lại đã được kiểm tra cục bộ trên 18.105 bản ghi. Việc chạy kiểm chứng bởi người khác trên máy độc lập còn chờ xác nhận.
- Gói hậu kiểm nặng lưu cục bộ trong `chunk/benchmark/results/analysis/FINAL_V1_RESEARCH_ARCHIVE.tar.gz`. Quy tắc trong [.gitignore](../.gitignore) áp dụng cho tệp này và `source_evidence.jsonl` phát sinh. Bảo toàn bản đầy đủ của các lượt đã khóa để kiểm toán.
