# Độ chính xác kỳ số liệu của SG-STR trên corpus RQ1

Bật SG-STR v1.1 tăng độ chính xác khớp toàn bộ ánh xạ giá trị–kỳ từ **72,70% (783/1.077)** lên **76,32% (822/1.077)**. Mức tăng là **3,62 điểm phần trăm**, tương đương **4,98% so với độ chính xác gốc**.

## Phạm vi và phép đo

Corpus RQ1 gồm 2.383 chunks, trong đó có 1.114 dòng bảng. Gold kỳ số liệu được chú giải từ 122 trang vật lý của 8 PDF. Các nhãn dùng tiêu đề bảng, nhóm cột, vai trò của dòng và vị trí ô nguồn. Gold được khóa bằng SHA-256 trước khi mở đầu ra SG-STR. Toàn bộ 13 điều kiện kỳ theo ô đã được xác minh độc lập tại RQ2 khớp với Gold mới.

Cả hai nhánh được chấm trên cùng 1.077 dòng bảng đủ căn cứ, với 2.354 ánh xạ giá trị–kỳ. 37 dòng chờ phân xử gồm 22 dòng cần xác minh ngày tham chiếu của số dư đầu kỳ và 15 dòng có nhiều kỳ hoặc nhiều vai trò thời gian trên cùng ô. Trong số 37 dòng này có 13 quyết định `RECONCILE`. Các trường hợp OCR làm sai chữ số nhưng ô nguồn được xác minh vẫn đủ điều kiện chấm kỳ. Manifest và Gold ghi rõ 26 ô có chênh lệch chữ số quan sát được. Đây là phép đo kỳ tham chiếu trên corpus RQ1, tách biệt với đánh giá relevance, xếp hạng và Coverage/Sufficiency của RQ2.

| Phép đo | SG-STR OFF | SG-STR ON | ON − OFF |
|---|---:|---:|---:|
| PS-EM, tập kỳ đúng toàn dòng | 783/1.077 · 72,70% | 822/1.077 · 76,32% | +3,62 điểm % |
| VPM-EM, đúng kỳ ở đúng vị trí của mọi giá trị trong dòng | 783/1.077 · 72,70% | 822/1.077 · 76,32% | +3,62 điểm % |
| Accuracy theo từng ô | 1.634/2.354 · 69,41% | 1.787/2.354 · 75,91% | +6,50 điểm % |
| VPM-EM trên 631 dòng bảng có mặt trong pool BM25 Top-100 | 446/631 · 70,68% | 478/631 · 75,75% | +5,07 điểm % |

## Chuyển trạng thái theo dòng

| Trạng thái OFF → ON | Số dòng |
|---|---:|
| Đúng → Đúng | 764 |
| Sai → Đúng | 58 |
| Đúng → Sai | 19 |
| Sai → Sai | 236 |

Số dòng sai giảm từ 294 xuống 255. Trên 77 dòng có quyết định hiệu chỉnh và đủ Gold, 58 dòng đúng sau hiệu chỉnh. Khi chỉ tính một lần mỗi dòng vật lý trùng PDF, trang, hộp dòng và dãy giá trị, VPM-EM tăng từ 72,75% lên 76,40% trên 1.068 dòng. Khi lọc 25 dòng đã quan sát thấy sai chữ số OCR ở một hoặc nhiều ô, mức tăng VPM-EM là 3,61 điểm phần trăm trên 1.052 dòng.

## Khác biệt theo loại báo cáo

| Loại bảng | Số dòng | VPM-EM OFF | VPM-EM ON | Sai → Đúng | Đúng → Sai |
|---|---:|---:|---:|---:|---:|
| Bảng cân đối hoặc báo cáo tình hình tài chính | 270 | 270 | 270 | 0 | 0 |
| Kết quả hoạt động kinh doanh | 100 | 20 | 59 | 39 | 0 |
| Báo cáo lưu chuyển tiền tệ | 90 | 16 | 16 | 0 | 0 |
| Thuyết minh | 617 | 477 | 477 | 19 | 19 |

Ở báo cáo kết quả kinh doanh FPT hợp nhất Q1/2026 trang 7 và FPT công ty mẹ Q2/2026 trang 6, nhánh OFF dùng nhãn năm cho các cột. SG-STR khôi phục đúng các khoảng Quý và Lũy kế. Trong thuyết minh VNM, 16 dòng phát sinh sáu tháng bị đổi nhầm từ khoảng kỳ thành ngày cuối kỳ, trong khi một số dòng số dư cuối kỳ cùng bảng được hiệu chỉnh đúng theo vai trò ngày điểm. Ba dòng thuyết minh HPG hợp nhất Q2/2026 trang 33 bị đổi cột so sánh từ Quý II/2025 thành Quý I/2025. Ảnh tiêu đề xác nhận cột in Quý II/2025.

Số liệu được chấm từ đầu ra SG-STR đã có của thí nghiệm bật/tắt trên RQ1. Trạng thái của từng dòng và từng nhánh nằm trong bảng kết quả chi tiết.

[Gold kỳ số liệu](../../../../data/gold/rq1/sgstr_temporal/value_period_gold.jsonl) · [37 dòng cần phân xử](../../../../data/gold/rq1/sgstr_temporal/human_review_value_periods.jsonl) · [Manifest chú giải](../../../../data/gold/rq1/sgstr_temporal/ANNOTATION_MANIFEST.json) · [Chỉ số JSON](ACCURACY_SUMMARY.json) · [Kết quả theo dòng](ROW_RESULTS.jsonl)
