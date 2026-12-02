# Phase 1 — Báo cáo đóng cổng

**PHASE_1_READY.** Thiết kế và mốc so sánh sẵn sàng để người thực hiện khóa luận phê duyệt. Chưa bắt đầu Phase 2.

## Gold và mốc so sánh

Đã đối chiếu SHA-256 của Gold gốc, Gold hiệu chỉnh, nhật ký và hồ sơ kiểm toán. Bản hiệu chỉnh có 2.939 record, gồm 2.923 dòng được chấm và 16 dòng bị loại theo lịch sử. Đúng 91 trường ngày thay đổi tại 65 dòng BID và 26 dòng GAS. Mọi thay đổi khớp nhật ký theo chunk_id và value_index. Kiểm tra đủ chỉ số, giá trị và ordinal theo thứ tự cho cả 2.923 dòng. Tập kỳ trong các output chấm lại khớp tập suy từ dãy ánh xạ Gold.

| Cấu hình | Adaptation dev, PS-EM / VPM-EM | Adaptation test, PS-EM / VPM-EM |
|---|---:|---:|
| Extracted | 58,15% / 58,15% | 63,79% / 63,79% |
| RB | 62,20% / 62,20% | 60,98% / 60,98% |
| Semantic V3 | Chưa xác nhận được predictions đúng cấu hình | 71,82% / 71,82% |
| Pre-HSV | 68,17% / 68,17% | 71,82% / 71,82% |
| SG-STR v1.0 | 67,39% / 67,39% | 71,82% / 71,82% |

Bảng dùng predictions đã lưu. Hiện thiếu Semantic V3 dev với đủ bằng chứng cấu hình. Manifest lịch sử thiếu cờ công bố và hợp đồng C8. Kế hoạch bổ sung được xác định trong BASELINE_VERSION_POLICY_FINAL.md. Kết quả từng dòng và báo cáo chấm lại của các đối chứng nằm trong reference_rescore. Không thực hiện inference mới tại Phase 1.

## Phạm vi nhãn chưa xác minh

Giữ đầy đủ mẫu số chính. Các nhóm chưa xác minh có danh sách riêng trong UNVERIFIED_OPENING_DATE_COHORT.json và được báo cáo độ nhạy riêng. Có 84 dòng Adaptation test cần xác minh thêm. Có 29 ánh xạ thuyết minh Development cần xác nhận phạm vi, kể cả khi có căn cứ ở cấp báo cáo. Không chọn nhãn theo predictions. Chấp nhận v1.1 chỉ khi các cải thiện được xác minh bằng nguồn và tất cả điều kiện an toàn trên mẫu chính đều đạt.

## Hợp đồng và cổng

BEGIN_PERIOD_CONTRACT_FINAL.md chốt hai bước xác minh vai trò trong mệnh đề và tính áp dụng cho bảng/cột. Các ngày ngoài phạm vi và các ngày chưa xác minh được phân loại riêng. Nhánh fallback chỉ được dùng với bằng chứng về quan hệ so sánh của cột đích. Test plan bảo vệ 29 giả thuyết đúng đã biết, cùng ngữ nghĩa ngoài BEGIN_PERIOD và chính sách ABSTAIN cả dòng.

ACCEPTANCE_CRITERIA_FINAL.json tham chiếu kết quả SG-STR v1.0 trên cùng Gold hiệu chỉnh. Không có mục tiêu bắt buộc sửa 91 hoặc 149 dòng. Vòng phát triển chỉ tiếp tục sau khi người thực hiện khóa luận duyệt manifest, hợp đồng, chính sách Gold, test plan và acceptance criteria. Sau phê duyệt, nếu bộ fixture không tái lập được bằng chứng nguồn cho các ca đúng hoặc regression xảy ra, Phase 2 phải dừng.

Phiên bản khóa v1.0 và 168 file trong snapshot đã được xác minh lại. Artifacts Phase 1 cũ giữ nguyên. Chưa sửa implementation hoặc truy cập Final.
