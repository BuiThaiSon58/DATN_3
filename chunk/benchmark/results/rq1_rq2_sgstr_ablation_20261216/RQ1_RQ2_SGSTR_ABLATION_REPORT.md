# Đối chiếu SG-STR bật/tắt trong RQ1 và RQ2

## Pipeline và audit schema

**Chunking → SG-STR → BM25 Top-100 → Hard/Soft tối đa Top-30 → RQ2.** Lượt này dùng chunks đã chốt. Cả hai nhánh dùng chung văn bản, tập câu hỏi, Top-100 và điểm BM25. Các trường công ty, kỳ báo cáo, phạm vi và loại báo cáo dùng cùng biểu diễn. Kỳ số liệu có đủ hai mốc được chuẩn hóa sang RANGE cho cả hai nhánh. Kỳ của tài liệu và kỳ của giá trị vẫn là hai trường riêng. Thông tin nguồn của câu hỏi đã chú giải được cấp giống nhau cho cả hai nhánh. Relevance và support Gold chỉ dùng sau khi đóng băng ranking.

- SG-STR suy luận trên **1.114 dòng bảng** trong **2.383 chunks**. Văn bản vẫn tham gia BM25 và các bước sau.
- Corpus có 8 PDF. Adapter ghi nhận 438 dòng `KEEP_VERIFIED`, 90 dòng `RECONCILE` và 586 dòng `ABSTAIN`. Cả 90 dòng `RECONCILE` đều qua kiểm tra khóa, thứ tự và giá trị gốc, với 258 ô thực sự đổi kỳ. Adapter cập nhật `context.values[*].period` và dựng lại `context.evidence_periods` từ các kỳ theo ô. RQ1 dùng tập kỳ cấp dòng, còn RQ2 đối chiếu kỳ của từng giá trị. Một ánh xạ không đầy đủ làm cả dòng giữ nguyên.
- Tất cả 87/87 câu hỏi giữ nguyên Top-30 cũ ở đầu Top-100.
- Pool mới có 6.090 cặp chưa chú giải. Trong đó 994 cặp xuất hiện ở ít nhất một danh sách Hard/Soft Top-30.

RQ1 Gold hiện có nhãn relevance cho 2.610 cặp Top-30 cũ và nhãn tập kỳ cho 345 dòng bảng gồm 776 giá trị. Tập kỳ đủ để đối chiếu metadata cấp dòng. Khi cần xác nhận từng giá trị gắn đúng kỳ, RQ2 dùng các đối chiếu PDF theo từng ô đã được xác minh.

## Điểm tại Top-30 trên phạm vi nhãn hiện có

Các cặp chưa chú giải giữ vị trí gốc và không được cấp điểm vì chưa có bằng chứng relevance đã xác minh. Tên chỉ số RQ1 ở bảng dưới chỉ tính relevance đã biết trên 87 câu hỏi. RQ2 giữ cùng 81 câu hỏi đủ điều kiện với 155 đơn vị. Hard giữ danh sách lọc thực tế khi số kết quả dưới 30.

| Cấu hình | RQ1 Recall biết trước | RQ1 nDCG biết trước | RQ1 MRR biết trước | Tỷ lệ ứng viên có nhãn | RQ2 Coverage support đã biết | RQ2 Sufficiency support đã biết | RQ2 Coverage có kiểm chứng từng ô | RQ2 Sufficiency có kiểm chứng từng ô |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| BM25 | 74,71% | 45,54% | 42,60% | 100,00% | 54,09% | 50,62% | 52,86% | 49,38% |
| Hard OFF | 37,93% | 37,51% | 45,34% | 52,11% | 28,42% | 25,93% | 28,42% | 25,93% |
| Hard ON | 44,83% | 43,50% | 50,52% | 49,84% | 29,65% | 27,16% | 37,06% | 33,33% |
| Soft OFF | 74,14% | 59,24% | 57,80% | 63,10% | 52,86% | 49,38% | 51,63% | 48,15% |
| Soft ON | 74,14% | 59,28% | 57,80% | 63,18% | 52,86% | 49,38% | 60,27% | 55,56% |

### Chênh lệch ON − OFF (điểm phần trăm)

| Cơ chế | RQ1 Recall | RQ1 nDCG | RQ2 Coverage raw | RQ2 Sufficiency raw | RQ2 Coverage có kiểm chứng ô | RQ2 Sufficiency có kiểm chứng ô |
|---|---:|---:|---:|---:|---:|---:|
| Hard | +6,90 | +5,99 | +1,23 | +1,23 | +8,64 | +7,41 |
| Soft | +0,00 | +0,04 | +0,00 | +0,00 | +8,64 | +7,41 |

## Cách đọc kết quả RQ2

- Có 13 điều kiện khôi phục kỳ theo từng ô đã được xác minh nguồn. Trước truy hồi, bật SG-STR khôi phục đúng 8 điều kiện và 5 điều kiện vẫn chưa khớp. Một ca được tính là usable tại Top-30 khi vừa xuất hiện trong ranking vừa khớp giá trị, chỉ số ô và kỳ đã xác minh. Số ca đáp ứng cả hai điều kiện tăng từ 0 lên 8 ở cả Hard và Soft.
- Có 1 nhóm hỗ trợ bị tác động bởi kỳ sửa. Phép chấm usable tạm không cấp tín dụng representation cho các nhóm này ở cả hai nhánh khi chưa xác minh lại. Phép chấm raw dùng các nhóm hỗ trợ hiện hành để đo thay đổi do xếp hạng. Trong Soft, số nhóm hỗ trợ tìm được theo cách chấm này giữ nguyên, còn phép chấm kỳ theo ô ghi nhận thêm bằng chứng dùng được.
- RQ2 toàn tập vẫn ở trạng thái chẩn đoán. RQ1 chính thức trên Top-100 cần nhãn mới, đặc biệt nếu đo Recall trên toàn pool. Hai nhánh chỉ khác kỳ số liệu ở dữ liệu bằng chứng.

[Manifest và checksum](evaluation/manifest.json) · [RQ1 từng cutoff và từng câu hỏi](evaluation/RQ1_METRICS.json) · [RQ2 và các ca khôi phục kỳ](evaluation/RQ2_METRICS.json) · [Worklist cặp chưa chú giải](evaluation/TOP100_UNJUDGED_WORKLIST.jsonl)
