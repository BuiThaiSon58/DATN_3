# SG-STR — Method Freeze chính thức

**METHOD_FREEZE_VERIFIED.** Theo phê duyệt của người thực hiện khóa luận, SG-STR v1.1 là phương pháp đề xuất cuối cùng. SG-STR v1.0 là phương pháp ban đầu và đối chứng đánh giá tác động tổng của cải tiến BEGIN_PERIOD. Đây là quyết định nghiên cứu hậu kiểm cân nhắc đồng thời độ đúng, precision và coverage công bố, tổng công bố sai và hạn chế bằng chứng trên Adaptation.

Hồ sơ Phase 1–3, `RETAIN_V1_0`, A01–A11, A05/A07, Gold gốc/revision 91/revision 124, comparative evaluation, hậu kiểm và predictions lịch sử được bảo toàn. Tiêu chí cũ tiếp tục mô tả kết quả lịch sử. A01–A11 không còn là cổng lựa chọn bắt buộc cho quyết định hậu kiểm đã được phê duyệt.

Đã xác minh lại 294 đường dẫn hash của pre-freeze và sáu đầu ra của bộ pre-freeze. Chuỗi Phase 2 nối archive v1.1, config theo lượt và prediction freeze, sau đó nối với Phase 3 và hậu kiểm Gold 124. Snapshot v1.0 khớp release và làm đối chứng. Bộ khóa chỉ định chính xác ma trận pre-freeze cho cả sáu phương pháp, ngưỡng, evaluator, định nghĩa metric, annotation/exclusion policy, giao thức Final, cách diễn giải đối chứng/ablation và các hạn chế đã biết.

## Rule-Based

Archive v1.0 có entry point `chunk/benchmark/src/sgstr/pipeline.py`, resolver legacy, C8 pre-HSV và runner legacy, đều khớp hash release. Cấu hình trong archive khớp ma trận và manifest lịch sử Adaptation test: ABC, publication gate tắt, `pre_verified_membership`. Đối chiếu thành công các phiên bản dependency của release và candidate với inventory ghi lại. Khóa Python 3.12.6, các phiên bản package đã đối chiếu và inventory tham chiếu; trong đó OpenCV thực chạy là 5.0.0.93. Việc xác nhận môi trường thực thi thuộc các kiểm tra trước lượt Final.

Thư mục RB Adaptation test còn manifest và báo cáo điểm. `decisions.jsonl`, `source_evidence.jsonl` và `page_processing.jsonl` thiếu ở đường dẫn tham chiếu. Giới hạn này ảnh hưởng khả năng đối chiếu byte của hồ sơ lịch sử; cấu hình và source khóa vẫn định nghĩa đầy đủ lượt Rule-Based mới trên Final.

Final v1 là đánh giá chính. Final v2, nếu dùng, là độ nhạy OCR trên đầu vào thay đổi. Các lựa chọn đã khóa giữ nguyên sau khi xem kết quả Final. Bước kế tiếp là Final Dataset Verification, chờ phê duyệt riêng.

Nguồn: [pre-freeze manifest](../pre_freeze_verification/PRE_FREEZE_MANIFEST.json), [Method Freeze](METHOD_FREEZE_MANIFEST.json), [cấu hình Final](FINAL_EVALUATION_CONFIG_MANIFEST.json), [giao thức](FINAL_EVALUATION_PROTOCOL.md).
