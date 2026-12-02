# Phase 3 SG-STR v1.1 Candidate — RETAIN_V1_0

Ngày 28/11/2026, giờ Việt Nam. v1.1 cải thiện 85 dòng đúng ròng trên mẫu chính, đồng thời tạo 36 công bố mới sai theo Gold đã khóa. Tiêu chí A05 cấm mọi công bố sai mới trên mẫu chính. A07 cũng chưa đạt vì dấu vết của một phần các quyết định dựa vào cặp số dư chưa chứng minh được phạm vi áp dụng. Kết quả Phase 3 đề xuất giữ SG-STR v1.0. Quyết định chính thức chờ người thực hiện khóa luận phê duyệt.

## Kiểm tra đầu vào và mẫu số

Chuỗi SHA-256 từ Phase 1, amendment, Phase 2, snapshot, Gold revision, evaluator và tám lượt inference đều khớp. Development dùng nguyên byte evaluator trong snapshot v1.0. Bản evaluator tại đường dẫn hiện tại chỉ khác ba đường dẫn đến cùng đầu vào. Adaptation dùng evaluator hiện tại đã khớp hash. Lượt chấm song song từng gặp giới hạn bộ nhớ khi đọc evidence. Các lượt còn thiếu đã được chấm tuần tự từ cùng predictions đã khóa, với log lỗi ban đầu được giữ riêng.

| Tập | Dòng inference | HUMAN_APPROVED được chấm | EXCLUDED |
|---|---:|---:|---:|
| Development | 812 | 812 | 0 |
| Adaptation dev | 1.936 | 1.926 | 10 |
| Adaptation test | 1.003 | 997 | 6 |
| Adaptation gộp | 2.939 | 2.923 | 16 |

Mọi số tham chiếu v1.0 trong yêu cầu đều khớp khi chấm lại. Adaptation test đã được quan sát trong quá trình phát triển v1.1. Final v1/v2 không được truy cập.

## Độ đúng cuối cùng và khả năng sửa

PS-EM và VPM-EM theo dòng trùng kết quả trong các phép so sánh SG-STR dưới đây. Mẫu số tỷ lệ thu hồi là số mismatch Extracted. Mẫu số tỷ lệ false correction là số dòng đúng Extracted. Giảm lỗi ròng là số dòng cuối đúng trừ số dòng Extracted đúng.

| Tập | Resolver | Extracted PS/VPM-EM | Final PS/VPM-EM | Sửa đúng / mismatch | False correction / Extracted đúng | Giảm lỗi ròng |
|---|---|---:|---:|---:|---:|---:|
| Development | v1.0 | 326/812 (40,15%) | 735/812 (90,52%) | 409/486 (84,16%) | 0/326 (0,00%) | 409 |
| Development | v1.1 | 326/812 (40,15%) | 729/812 (89,78%) | 403/486 (82,92%) | 0/326 (0,00%) | 403 |
| Adaptation dev | v1.0 | 1120/1926 (58,15%) | 1298/1926 (67,39%) | 178/806 (22,08%) | 0/1120 (0,00%) | 178 |
| Adaptation dev | v1.1 | 1120/1926 (58,15%) | 1298/1926 (67,39%) | 178/806 (22,08%) | 0/1120 (0,00%) | 178 |
| Adaptation test | v1.0 | 636/997 (63,79%) | 716/997 (71,82%) | 86/361 (23,82%) | 6/636 (0,94%) | 80 |
| Adaptation test | v1.1 | 636/997 (63,79%) | 807/997 (80,94%) | 177/361 (49,03%) | 6/636 (0,94%) | 171 |
| Adaptation gộp | v1.0 | 1756/2923 (60,08%) | 2014/2923 (68,90%) | 264/1167 (22,62%) | 6/1756 (0,34%) | 258 |
| Adaptation gộp | v1.1 | 1756/2923 (60,08%) | 2105/2923 (72,02%) | 355/1167 (30,42%) | 6/1756 (0,34%) | 349 |
| Development + Adaptation | v1.0 | 2082/3735 (55,74%) | 2749/3735 (73,60%) | 673/1653 (40,71%) | 6/2082 (0,29%) | 667 |
| Development + Adaptation | v1.1 | 2082/3735 (55,74%) | 2834/3735 (75,88%) | 758/1653 (45,86%) | 6/2082 (0,29%) | 752 |

| Tập | Resolver | KEEP_VERIFIED | RECONCILE | ABSTAIN | Phát hành đúng | Phát hành sai | Precision | Coverage |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Development | v1.0 | 237 | 409 | 166 | 646 | 0 | 646/646 (100,00%) | 646/812 (79,56%) |
| Development | v1.1 | 237 | 403 | 172 | 640 | 0 | 640/640 (100,00%) | 640/812 (78,82%) |
| Adaptation dev | v1.0 | 691 | 206 | 1029 | 866 | 31 | 866/897 (96,54%) | 897/1926 (46,57%) |
| Adaptation dev | v1.1 | 691 | 206 | 1029 | 866 | 31 | 866/897 (96,54%) | 897/1926 (46,57%) |
| Adaptation test | v1.0 | 203 | 112 | 682 | 289 | 26 | 289/315 (91,75%) | 315/997 (31,59%) |
| Adaptation test | v1.1 | 203 | 223 | 571 | 380 | 46 | 380/426 (89,20%) | 426/997 (42,73%) |
| Adaptation gộp | v1.0 | 894 | 318 | 1711 | 1155 | 57 | 1155/1212 (95,30%) | 1212/2923 (41,46%) |
| Adaptation gộp | v1.1 | 894 | 429 | 1600 | 1246 | 77 | 1246/1323 (94,18%) | 1323/2923 (45,26%) |
| Development + Adaptation | v1.0 | 1131 | 727 | 1877 | 1801 | 57 | 1801/1858 (96,93%) | 1858/3735 (49,75%) |
| Development + Adaptation | v1.1 | 1131 | 832 | 1772 | 1886 | 77 | 1886/1963 (96,08%) | 1963/3735 (52,56%) |

## Phân giải BEGIN_PERIOD

Báo cáo dùng 215 value/hypothesis đã khóa trong Phase 1. Báo cáo cấp record, quy tắc phân giải và reason codes nằm trong `BEGIN_PERIOD_COMPARISON.json`. TPR đo một giá trị, còn quyết định cuối cần đúng cả dòng.

| Tập | Phiên bản | Số value | Phân giải đúng | Phân giải sai theo Gold | Chưa phân giải | Thiếu giả thuyết | Tỷ lệ phân giải | Precision phân giải |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Development | v1.0 | 36 | 29 | 0 | 6 | 1 | 29/36 (80,56%) | 29/29 (100,00%) |
| Development | v1.1 | 36 | 23 | 0 | 12 | 1 | 23/36 (63,89%) | 23/23 (100,00%) |
| Adaptation dev | v1.0 | 0 | 0 | 0 | 0 | 0 | 0/0 (—) | 0/0 (—) |
| Adaptation dev | v1.1 | 0 | 0 | 0 | 0 | 0 | 0/0 (—) | 0/0 (—) |
| Adaptation test | v1.0 | 179 | 0 | 16 | 159 | 4 | 16/179 (8,94%) | 0/16 (0,00%) |
| Adaptation test | v1.1 | 179 | 91 | 36 | 48 | 4 | 127/179 (70,95%) | 91/127 (71,65%) |
| Development + Adaptation | v1.0 | 215 | 29 | 16 | 165 | 5 | 45/215 (20,93%) | 29/45 (64,44%) |
| Development + Adaptation | v1.1 | 215 | 114 | 36 | 60 | 5 | 150/215 (69,77%) | 114/150 (76,00%) |

- **127 công bố mới.** Cả 127 là HUMAN_APPROVED và chuyển sang RECONCILE. 91 dòng đúng trên hai chỉ số, 36 sai theo Gold đã khóa. 36 dòng gồm 27 BID và 9 GAS. Toàn bộ 36 nằm trong cohort Gold chưa xác minh ở cấp bảng. Tệp JSONL ghi mệnh đề, ứng viên được nhận và loại, ngày, HSV/TCC và correctness cuối.
- **16 công bố bị rút.** Cả 16 là HUMAN_APPROVED, trùng đủ với 16 fallback sai trong cohort Phase 1. Cả 16 công bố sai được loại bỏ. Độ đúng cuối cùng của 16 dòng vẫn sai vì evaluator giữ Extracted khi ABSTAIN.
- **Sáu ngoại lệ Development.** R100409–R100414 chuyển từ đúng sang sai trên PS-EM và VPM-EM. Giá trị tham chiếu vẫn là 31/12/2024. Trace xác nhận UNRESOLVED và ABSTAIN toàn dòng, không có phát hành một phần.
- **149 dòng xung đột.** Không còn lý do TABLE_AS_OF_DATE_CONFLICT ở 149 dòng. 127 dòng phân giải và phát hành. Còn 22 dòng ABSTAIN với 22 value chưa phân giải và hai value thiếu giả thuyết trong tổng 151 value. 91 dòng đúng ở cấp TPR và toàn dòng, 36 dòng sai theo Gold. Không có dòng đã phân giải BEGIN_PERIOD trong nhóm 149 bị chặn ở tầng sau. Cả 91 dòng đã hiệu chỉnh Gold được phục hồi đúng toàn dòng.

## Chất lượng bằng chứng và độ nhạy Gold

55 giả thuyết trên 13 vùng bảng dựa vào cặp số dư. Sáu vùng có từ khóa khoản mục trùng với một dòng duy nhất trên báo cáo chính. Bảy vùng chưa có xác nhận độc lập khoản mục từ dấu vết đối chiếu. Ví dụ BID trang 36 lặp cặp tổng 2.501.807.043 và 2.372.955.074 qua nhiều bảng phân tích cho vay. Cặp số hỗ trợ liên hệ với khoản mục cho vay khách hàng nhưng riêng nó không định danh bảng con. Ở GAS trang 36, cặp 11.798.754.947 và 26.909.177.977 khớp tổng chi phí chờ phân bổ ngắn hạn, trong khi các dòng con có khoản mục khác. Cần dùng tiêu đề mục, quan hệ tổng–chi tiết và tiêu đề cột để xác minh phạm vi. Source audit lưu dòng OCR, trang, bbox, thứ tự, dấu số, các vị trí trùng và dấu hiệu trình bày lại. Dấu vết hiện tại chưa liên kết hai thành phần của cặp số với ngày cột của báo cáo chính. Cả 36 công bố mới sai theo Gold đi qua cơ chế cặp số dư. Kết quả chấm không xác định ngày nguồn thật của nhóm nhãn chưa xác minh.

| Tập | Nhóm Gold cố định | v1.0 đúng | v1.1 đúng |
|---|---|---:|---:|
| Development | Ngoài nhóm chưa xác minh | 721/792 (91,04%) | 715/792 (90,28%) |
| Development | Chưa xác minh | 14/20 (70,00%) | 14/20 (70,00%) |
| Adaptation dev | Ngoài nhóm chưa xác minh | 1298/1926 (67,39%) | 1298/1926 (67,39%) |
| Adaptation dev | Chưa xác minh | 0/0 (—) | 0/0 (—) |
| Adaptation test | Ngoài nhóm chưa xác minh | 716/913 (78,42%) | 807/913 (88,39%) |
| Adaptation test | Chưa xác minh | 0/84 (0,00%) | 0/84 (0,00%) |
| Adaptation gộp | Ngoài nhóm chưa xác minh | 2014/2839 (70,94%) | 2105/2839 (74,15%) |
| Adaptation gộp | Chưa xác minh | 0/84 (0,00%) | 0/84 (0,00%) |
| Development + Adaptation | Ngoài nhóm chưa xác minh | 2735/3631 (75,32%) | 2820/3631 (77,66%) |
| Development + Adaptation | Chưa xác minh | 14/104 (13,46%) | 14/104 (13,46%) |

91 cải thiện thuộc nhóm có căn cứ nguồn. Số cải thiện riêng trong nhóm chưa xác minh bằng 0. Tất cả nhãn giữ nguyên trong mẫu chính. Ngoài nhóm chưa xác minh, Adaptation test cải thiện từ 716/913 lên 807/913 và giữ 10 công bố sai.

## Baselines và ablations trên Adaptation

Mỗi ô trình bày Final PS-EM / issuance precision / issuance coverage. Báo cáo JSON lưu cả VPM-EM, số đếm và mẫu số. Semantic V3 v1.0 trên Adaptation dev dùng predictions bổ sung ở Phase 2. Development dành cho cặp chính v1.0/v1.1 và Extracted. Bộ khóa Phase 2 không có cấu hình đối chứng Development tương ứng với định nghĩa đã duyệt, nên các ô đó được đánh dấu thiếu.

| Phương pháp | Adaptation dev | Adaptation test | Adaptation gộp |
|---|---:|---:|---:|
| Extracted | 58,15% / — / 0,00% | 63,79% / — / 0,00% | 60,08% / — / 0,00% |
| Rule-Based | 62,20% / 91,43% / 46,05% | 60,98% / 88,60% / 46,64% | 61,79% / 90,46% / 46,25% |
| Semantic V3 v1.0 | 68,17% / 96,31% / 47,87% | 71,82% / 93,87% / 57,27% | 69,41% / 95,38% / 51,08% |
| Pre-HSV v1.0 | 68,17% / 96,31% / 47,87% | 71,82% / 90,36% / 36,41% | 69,41% / 94,63% / 43,96% |
| SG-STR v1.0 | 67,39% / 96,54% / 46,57% | 71,82% / 91,75% / 31,59% | 68,90% / 95,30% / 41,46% |
| Semantic V3 v1.1 | 68,17% / 96,31% / 47,87% | 80,94% / 91,94% / 68,41% | 72,53% / 94,45% / 54,88% |
| Pre-HSV v1.1 | 68,17% / 96,31% / 47,87% | 80,94% / 88,40% / 47,54% | 72,53% / 93,62% / 47,76% |
| SG-STR v1.1 | 67,39% / 96,54% / 46,57% | 80,94% / 89,20% / 42,73% | 72,02% / 94,18% / 45,26% |

- **Resolver BEGIN_PERIOD.** SG-STR v1.0 và v1.1 giữ cùng cấu hình ở các bước downstream. Development giảm sáu dòng đúng, Adaptation dev giữ nguyên và Adaptation test tăng 91 dòng đúng.
- **Publication gate.** Semantic V3 v1.1 và Pre-HSV v1.1 cùng resolver và parent-membership contract. Adaptation test đều đúng 807/997. Bật gate giảm coverage từ 68,41% xuống 47,54%, precision giảm từ 91,94% xuống 88,40%, và số công bố sai đều 55.
- **HSV.** Pre-HSV v1.1 và SG-STR v1.1 cùng resolver và publication gate. Trên Adaptation test, HSV giữ 807/997 đúng, giảm công bố sai từ 55 xuống 46, precision tăng từ 88,40% lên 89,20%, coverage giảm từ 47,54% xuống 42,73%.

## Quyết định

| Tiêu chí | Kết quả |
|---|---|
| A01 | PASS |
| A02 | PASS |
| A03 | PASS |
| A04 | PASS |
| A05 | FAIL |
| A06 | PASS |
| A07 | FAIL |
| A08 | PASS |
| A09 | PASS |
| A10 | PASS |
| A11 | PASS |

**RETAIN_V1_0**. Giữ artifacts của ứng viên để truy vết nghiên cứu. Phase 3 kết thúc ở bước đề xuất phiên bản. Chưa tạo METHOD_FREEZE_MANIFEST.json chính thức hay chạy Final Independent Evaluation.
