# So sánh RQ1c và SG-STR v1.1 trên RQ1/RQ2

**Kết luận.** Khi giữ BM25 Top 100, bật SG-STR v1.1 giúp Hard và Soft tìm đủ bằng chứng thêm 6/81 câu ở Top 5. Khi giữ BM25 Top 30 để so hai phiên bản, RQ1c tìm đủ thêm một câu so với v1.1 ở cả Hard và Soft. Trên dữ liệu hiện có, chưa có cơ sở để kết luận v1.1 vượt RQ1c về RQ2.

## Nguồn kết quả và thiết kế đối chứng

- [RQ1c](../../data/output/rq1/rq1c/RQ1C_FINAL_REPORT.md) đã dùng phiên bản SG-STR cũ (`SG_STR_C1_C8_FINAL_V1`). [Báo cáo RQ2 cũ](../../data/output/rq2/raw_metrics/RQ2_RAW_METRICS_REPORT.md) đọc Hard/Soft Extracted từ RQ1b và Hard/Soft SG-STR từ RQ1c Milestone 5. [Mã chấm cũ](../../data/output/rq2/raw_metrics/run_raw_metrics.py) chỉ xét `human_support_sets`.
- [Pipeline hiện tại](../../experiments/rq1_rq2/run.py) tạo bốn thứ hạng Top 30 từ BM25 Top 100. [Bộ chấm RQ2](../../experiments/rq2/run.py) đọc trực tiếp thứ hạng và các đoạn đã hiệu chỉnh của lượt được chỉ định. RQ2 dùng lại nhãn cũ, nhưng không lấy thứ hạng từ RQ1c khi chạy trên kết quả mới.
- Phép đối chiếu dùng 8 PDF, 2.383 đoạn, 87 câu hỏi RQ1, 81 câu RQ2 và 155 đơn vị bằng chứng. Cả 87 danh sách Top 30 cũ khớp chính xác 30 vị trí đầu của Top 100. Các phiên bản dùng chung truy vấn, điểm BM25 ở cùng độ sâu và cấu hình xếp hạng. Hard không bù thêm ứng viên. Soft dùng hệ số 0,5.
- RQ1c có dự đoán cho 345 dòng bảng trong 841 đoạn duy nhất của Top 30. Từ quyết định và dấu vết căn chỉnh đã lưu, bộ đối chiếu khôi phục đủ 37 dòng `RECONCILE` theo chỉ số ô, giá trị gốc và tập kỳ. Bản v1.1 có 90 dòng hiệu chỉnh trong 1.114 dòng bảng toàn corpus. Số dòng hiệu chỉnh của hai tập khác mẫu số. Không giả định RQ1c đã suy luận cho các đoạn chỉ xuất hiện trong Top 100.
- Đã chạy lại BM25, Hard và Soft từ dữ liệu lưu sẵn, kiểm tra từng danh sách ID với thứ hạng gốc của RQ1c và v1.1 Top 100. Bản v1.1 Top 30 là đối chứng mới để tách ảnh hưởng của độ sâu. Không chạy lại OCR hay suy luận PDF.

## RQ1 trên cùng bộ nhãn

Bảng dùng nhãn Top 100 hiện tại, giữ mẫu số Recall trên cùng 87 câu, kể cả khi chỉ xếp hạng 30 ứng viên. Còn 4/8.700 cặp chưa gán nhãn. MRR trong báo cáo RQ1c trước đây dùng 65 câu có đáp án trong tập ứng viên cũ. Không đối chiếu trực tiếp điểm đó với MRR của 87 câu.

| BM25 đầu vào | Phương pháp | Recall@5 | nDCG@5 | MRR@5 |
| --- | --- | ---: | ---: | ---: |
| 30 hoặc 100 | BM25 | 42,28% | 35,87% | 41,07% |
| 30 | Hard OFF | 34,75% | 35,38% | 45,34% |
| 30 | Hard RQ1c | 42,55% | 42,68% | 52,82% |
| 30 | Hard v1.1 | 40,82% | 40,83% | 50,52% |
| 100 | Hard OFF | 38,01% | 37,09% | 45,96% |
| 100 | Hard v1.1 | 45,23% | 43,69% | 52,28% |
| 30 | Soft OFF | 58,70% | 49,10% | 52,70% |
| 30 | Soft RQ1c | 59,08% | 49,59% | 53,05% |
| 30 | Soft v1.1 | 59,08% | 49,31% | 52,70% |
| 100 | Soft OFF | 61,90% | 53,63% | 57,32% |
| 100 | Soft v1.1 | 63,43% | 54,36% | 57,61% |

Soft v1.1 Top 100 có Recall@5 cao hơn Soft RQ1c 4,35 điểm phần trăm. Khi giữ Top 30, hai phiên bản bằng nhau về Recall@5. Vì vậy mức tăng quan sát được gắn với việc mở rộng tập ứng viên. Trên Top 100, hiệu ứng riêng của bật SG-STR là +1,53 điểm Recall@5 cho Soft và +7,22 điểm cho Hard.

## RQ2 theo hai cách chấm

**Raw** kiểm tra các tập đoạn hỗ trợ đã gán nhãn. **Usable** còn công nhận bằng chứng khi ánh xạ giá trị–kỳ của hệ thống khớp xác minh nguồn và loại các nhóm hỗ trợ bị ảnh hưởng bởi hiệu chỉnh chưa được xác nhận. Hai phiên bản cùng loại nhóm Q009/U1. RQ1c còn tác động đến Q019/U1, nên so sánh chung loại cả hai nhóm ở mọi nhánh. Quy tắc chung làm thay đổi một số điểm tại k=1, giữ nguyên các điểm ở k=5, 10, 20, 30 so với chấm theo từng cặp.

| BM25 | Phương pháp | Raw Coverage@5 | Raw Sufficiency@5 | Usable Coverage@5 | Usable Sufficiency@5 | Đủ / 81 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 30 hoặc 100 | BM25 | 30,64% | 28,40% | 30,64% | 28,40% | 23 |
| 30 hoặc 100 | Hard OFF | 27,18% | 24,69% | 27,18% | 24,69% | 20 |
| 30 | Hard RQ1c | 29,65% | 27,16% | 37,06% | 33,33% | 27 |
| 30 hoặc 100 | Hard v1.1 | 28,42% | 25,93% | 35,82% | 32,10% | 26 |
| 30 hoặc 100 | Soft OFF | 42,74% | 40,74% | 41,50% | 39,51% | 32 |
| 30 | Soft RQ1c | 41,50% | 39,51% | 50,14% | 46,91% | 38 |
| 30 | Soft v1.1 | 41,50% | 39,51% | 48,91% | 45,68% | 37 |
| 100 | Soft v1.1 | 42,74% | 40,74% | 50,14% | 46,91% | 38 |

**Điểm dễ nhầm.** So sánh 39,51% trong báo cáo Raw của Soft RQ1c với 46,91% Usable của Soft v1.1 sẽ gộp thay đổi cách chấm với thay đổi hệ thống. Khi chấm lại cùng cách, cả hai đạt 46,91% Usable. Trên Top 100, Raw Sufficiency@5 của Soft đứng yên khi bật SG-STR. Sáu câu tăng thêm thể hiện giá trị của việc xác minh kỳ ở cấp ô.

### Số câu tìm đủ bằng chứng theo độ sâu đầu ra

| BM25 | Phương pháp | @1 | @5 | @10 | @20 | @30 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 30 hoặc 100 | Hard OFF | 20 | 20 | 21 | 21 | 21 |
| 30 | Hard RQ1c | 26 | 27 | 28 | 28 | 28 |
| 30 hoặc 100 | Hard v1.1 | 25 | 26 | 27 | 27 | 27 |
| 30 | Soft OFF | 17 | 32 | 36 | 39 | 40 |
| 30 | Soft RQ1c | 21 | 38 | 43 | 46 | 47 |
| 30 | Soft v1.1 | 21 | 37 | 42 | 45 | 46 |
| 100 | Soft OFF | 19 | 32 | 38 | 39 | 39 |
| 100 | Soft v1.1 | 23 | 38 | 44 | 45 | 45 |

### Những câu làm thay đổi kết luận

- **Bật v1.1 trên Top 100** giúp Hard và Soft cùng thêm Q002, Q009, Q010, Q011, Q012 và Q027 tại k=5, không mất câu nào. Cả sáu trường hợp đều liên quan đến FPT. Đây là giới hạn khi khái quát sang các doanh nghiệp khác.
- **Q077, chi phí bán hàng VNM quý II/2025.** RQ1c gắn đúng ô đầu tiên với 01/04–30/06/2025. v1.1 chọn `ABSTAIN` với lý do `INCOMPLETE_PARENT_GROUP_COVERAGE` ở trang 10. Đây là khác biệt duy nhất về Sufficiency@5 khi giữ Top 30. Trên 13 đối chiếu thời gian đã xác nhận, RQ1c khôi phục 9, v1.1 khôi phục 8. Một đối chiếu đúng chưa đảm bảo đủ mọi bằng chứng cho cả câu hỏi.
- **Q017, tổng doanh thu HPG quý II/2026.** Với Soft ON, khi đổi Top 30 thành Top 100, đoạn thuyết minh trang 31 từ hạng 11 lên hạng 5. Q017 bù cho Q077 tại k=5.
- **Q047, tiền gửi có kỳ hạn của công ty mẹ FPT.** Đoạn trang 15 từ hạng 25 rời danh sách 30 kết quả của Soft ON khi mở rộng tập ứng viên. Đây là một trong hai câu mất ở k=30 so với RQ1c, cùng với Q077.

## Giới hạn và ưu tiên tiếp theo

[Phiếu đánh giá RQ2](../../data/gold/rq2/support_annotation/pair_support_review.jsonl) có 4.650 dòng, đúng 155 đơn vị × 30 ứng viên ban đầu. Tất cả tập hỗ trợ và đối chiếu nguồn đang được chấm đều nằm trong Top 30 cũ. Những ứng viên mới chưa được xác minh có thể bị bỏ sót khi tính điểm. Ba cờ `support_mapping_final`, `evaluation_ready` và `whole_RQ2_gold_final` đều chưa bật.

Ưu tiên rà soát **119 cặp đơn vị–đoạn** trong năm kết quả đầu của ít nhất một nhánh Top 100. Chúng tương ứng 68 cặp câu hỏi–đoạn thuộc 31 câu. Nếu báo cáo đến k=30, phạm vi tăng lên 1.832 cặp đơn vị–đoạn. Nên chấm ẩn tên phương pháp và thứ hạng, sau đó cố định nhãn và đánh giá lại tất cả nhánh. Kiểm tra riêng phạm vi tiêu đề ở Q077 trên dữ liệu phát triển trước khi thay đổi quy tắc.

## Nhãn bổ sung sau lượt so sánh

[Bản chú giải bổ sung](../../data/gold/rq2/extension_top100/README.md) đã có đề xuất cho toàn bộ 1.832 cặp đơn vị–đoạn trong danh sách trên. Các bảng trong báo cáo này vẫn dùng nhãn gốc. [Tra cứu từng cặp và trang PDF](../../data/gold/rq2/extension_top100/review.html)

## Tái lập

Từ thư mục gốc, sau khi [cài môi trường](../../docs/INSTALLATION.md), chạy trong PowerShell. Thư mục đầu ra cần chưa tồn tại.

```powershell
$dest = "results/comparison-$(Get-Date -Format yyyyMMdd_HHmmss)"
python -m experiments.rq1_rq2.compare_rq1c --output-dir $dest
```

[Script](../../experiments/rq1_rq2/compare_rq1c.py) · [Thông tin kiểm tra và checksum](audit.json) · [Bảng chỉ số](metrics.csv) · [Kết quả từng câu](common_by_query.csv) · [Đối chiếu thời gian](claims.csv) · [Danh sách cần gán nhãn](rq2_review.csv)

Trong `metrics.csv`, `raw_*` là chỉ số dựa trên tập hỗ trợ ban đầu, `pair_*` dùng điều kiện riêng của từng cặp OFF/ON, `common_*` dùng điều kiện chung cho tất cả phiên bản. Các tỷ lệ trong CSV nằm trong khoảng 0–1. Trong `rq2_review.csv`, lọc `best_rank <= 5` để xem nhóm ưu tiên. Cột `bm25_rank` là thứ hạng trong Top 100 đầu vào.
