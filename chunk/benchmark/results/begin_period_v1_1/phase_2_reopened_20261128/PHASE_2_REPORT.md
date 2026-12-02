# SG-STR v1.1 Candidate — PHASE_2_READY

Ngày 28/11/2026, giờ Việt Nam. Amendment Phase 1 đã được phê duyệt trong hội thoại và gắn với SHA-256 trong `AMENDMENT_APPROVAL.json`. Phase 2 dùng hồ sơ Phase 1 cuối cùng và các điều chỉnh test plan, tiêu chí chấp nhận đã phê duyệt. Toàn bộ hash được đối chiếu lại trước khi đóng phase.

## Phân giải BEGIN_PERIOD

Ứng viên liên kết ngày với đúng mệnh đề và đối tượng báo cáo, sau đó xác minh bằng chứng áp dụng cho bảng và cột đầu kỳ. Mỗi giả thuyết lưu trạng thái `APPLICABLE`, `NOT_APPLICABLE` hoặc `UNVERIFIED` của từng ứng viên cùng dấu vết nguồn. Resolver chỉ phát hành khi còn đúng một ngày áp dụng và không có bằng chứng chưa xác minh có thể đổi ngày. Trường hợp chưa phân giải kích hoạt atomic `ABSTAIN`.

Phạm vi thuyết minh được xác minh bằng tiêu đề hoặc liên kết với cặp số dư trong báo cáo tình hình tài chính. Hiệu quả của liên kết này với cách trình bày khác cần được đánh giá bằng dữ liệu và tiêu chí của phase chấm điểm. Chi tiết phạm vi chỉnh sửa và bản vá nằm trong `IMPLEMENTATION_DIFF.md` và `implementation_locked.patch`.

## Kiểm thử và hồi quy

| Bộ dữ liệu | Record đối chiếu | Dòng có BEGIN_PERIOD thay đổi trace hoặc đầu ra | Đổi quyết định | ABSTAIN → phát hành | Phát hành → ABSTAIN |
|---|---:|---:|---:|---:|---:|
| Development | 812 | 27 | 6 | 0 | 6 |
| Adaptation dev | 1,936 | 0 | 0 | 0 | 0 |
| Adaptation test | 1,003 | 175 | 143 | 127 | 16 |

- 3,549 dòng ngoài BEGIN_PERIOD khớp toàn bộ decisions và source evidence với v1.0. SRL khớp trên cả ba tập. Với các dòng trong phạm vi, đã đối chiếu kỳ đề xuất, kỳ phát hành, thứ tự value-period và các giả thuyết ngoài BEGIN_PERIOD cùng được thực thi ở hai phiên bản.
- 210 trace BEGIN_PERIOD được kiểm tra. 60 trường hợp chưa phân giải giữ `ABSTAIN` toàn dòng và không phát hành ánh xạ một phần. `UNEXPECTED_CHANGES.jsonl` trống.
- 29/29 giả thuyết bắt buộc đạt. Sáu giả thuyết ADP Q2/2025 thuộc nhóm đã khóa trả `UNRESOLVED` và `ABSTAIN` vì thiếu bằng chứng nguồn đã xác minh. 23 giả thuyết ADP Q2/2026 giữ nguyên ngày, quyết định và ánh xạ kỳ. Danh sách nhóm ngoại lệ chỉ có trong môi trường đối chiếu sau inference.
- Suite v1.0 đạt 110/110. Suite chuyên biệt v1.1 đạt 22/22. Không bỏ qua test trong hai suite chính thức. Lượt thử ghép suite lịch sử với môi trường ứng viên từng thiếu prompt fixture và có một test đặt kỳ vọng theo fallback v1.0. Hai suite chính thức xác nhận hành vi theo đúng phiên bản.

Các cột đổi quyết định mô tả hành vi của inference. Độ đúng, false correction và unsafe publication chỉ được xác định trong Phase 3 bằng evaluator và cùng Gold revision.

## Baseline và khóa predictions

Semantic V3 v1.0 Adaptation dev đã tái tạo 1.936 records từ snapshot v1.0, với `SEMANTIC_V3`, publication gate tắt và `pre_verified_membership`. Trên cả hai split Adaptation, SG-STR v1.1 và Pre-HSV v1.1 cùng bật publication gate và dùng cùng resolver. Semantic V3 v1.1 được lưu riêng với publication gate tắt. Predictions, source evidence và page-processing của tám lượt chạy có SHA-256 trong `PREDICTION_FREEZE_MANIFEST.json`. Đã kiểm tra đủ `chunk_id` theo đầu vào và theo tham chiếu, không trùng trong mỗi lượt chạy.

Hash của release v1.0, Gold gốc, Gold revision và evaluator khớp hồ sơ Phase 1. Runners chạy trong thư mục riêng chứa mã nguồn, PDF, OCR cache, chunks và registry tối thiểu. Không có Gold labels, annotation worklists hoặc kết quả chấm điểm trong môi trường chạy. Final không được truy cập. Phase 2 không chấm Gold.

**PHASE_2_READY**. Dừng tại Gate 2 để chờ duyệt comparative evaluation. Trạng thái này xác nhận sẵn sàng chấm ứng viên đã khóa.
