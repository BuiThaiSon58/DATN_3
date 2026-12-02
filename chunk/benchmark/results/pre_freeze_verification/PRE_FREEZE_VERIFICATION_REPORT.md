# SG-STR pre-freeze verification

**PRE_FREEZE_READY.** Hồ sơ sẵn sàng trình phê duyệt Method Freeze. Phạm vi xác minh là snapshot, cấu hình, dữ liệu và kết quả lịch sử, và giao thức dự kiến.

## Phiên bản và chuỗi tái lập

- v1.0 archive SHA-256 `07e67021bc87db0a190e5393dba401d0ae6c820200185f00b01b080ac6da8e68`. 168/168 entry trong archive khớp manifest release. Đối chiếu thêm 167 bản trên cây snapshot làm việc trong phạm vi. Một entry cấu hình có tên Final chỉ được tính hash bên trong archive mã, không được mở từ cây làm việc.
- v1.1 archive SHA-256 `c4ce4195b54dd51a823c3c7eaa2839a5e3b5fb6634bd19ce90b8bfe078342fec`. Archive khớp Phase 2 và prediction freeze. 167 entry chung giữ nguyên, một entry `temporal_pipeline.py` đổi, thêm `begin_period.py` và sáu tệp config/test/runner/dependency. Đối chiếu 168 tệp trong thư mục staging thực chạy với archive, gồm hai tệp resolver. Cả 1.910 input paths đã khai báo đều khớp hash trong staging. Khớp 32 đầu ra đã khóa qua tám lượt. Phase 3 và Gold124 rescore trỏ lại cùng chuỗi hash, và các decisions/evidence dùng cho Gold124 khớp byte khóa.
- Dấu vết cấu hình Development SG-STR gồm manifest inference cấp đợt, runner thực thi và C8 trong manifest cấp lượt. Manifest cấp lượt Development thiếu trường publication gate tường minh. Cờ được ghi trong runner và manifest cấp đợt. Hai split Adaptation xác nhận ngay trong manifest từng lượt.
- Unit test báo 110/110 trên snapshot v1.0 và 22/22 trên v1.1, hash hai logs khớp. Báo cáo regression khóa ghi 202 dòng có thay đổi, 210 trace BEGIN_PERIOD, 60 atomic abstentions được kiểm tra, 29 fixture bắt buộc đạt và 0 thay đổi ngoài dự kiến. Các tệp kết quả được đối chiếu bằng SHA-256.

## Implementation thực tế

| Thành phần | Xác nhận từ code khóa và hồ sơ đã lưu |
|---|---|
| SRL | E1 chọn dòng PDF/OCR duy nhất qua giá trị, nhãn, bbox, điểm tổng và margin. E1 fail dẫn ABSTAIN. |
| TPR | E2 dựng căn chỉnh value–child/parent header–period theo ordinal. SEMANTIC_V3 giữ các ca V2 đã PASS và chỉ kích hoạt V3 ở ba nhóm lỗi được phép. |
| BEGIN_PERIOD v1.1 | Tách mệnh đề/ngữ nghĩa, kiểm tra applicability cho bảng/cột, giữ danh sách ứng viên. Chọn đúng một ngày và không có ứng viên chưa xác minh có thể đổi ngày, theo những kiểm tra code thực hiện. Nhánh cặp số có hạn chế A07. |
| HSV | C8 verified_membership đối chiếu membership kỳ vọng được xác minh và độ phủ nhóm parent. Contract Pre-HSV dùng tính liên tục/nhất quán của nhóm được gán. |
| TCC | C7 kiểm tra xung đột child–parent sau khi C8 đạt. C8 fail có dấu vết C7 chưa đánh giá. |
| Selective Decision | KEEP_VERIFIED khi kỳ nguồn trùng Extracted sau kiểm tra; RECONCILE khi khác và đủ điều kiện; ABSTAIN bảo toàn Extracted khi thiếu căn cứ. |
| Atomic ABSTAIN | Khi bật gate, áp applicability trước SD, commit sau C8/C7 theo dòng; trace giữ giả thuyết nhưng không công bố ánh xạ từng phần khi ABSTAIN. Gate tắt giữ vòng đời công bố legacy, vẫn có quyết định ABSTAIN ở cấp dòng. |
| Evidence tracing | E1/E2 và page processing lưu nguồn và quyết định. Trace BEGIN_PERIOD thêm target context, role/applicability, ứng viên nhận/loại/chưa xác minh, ngày chọn và reason code. Kiểm toán A07 phân biệt dấu vết với quy tắc xác minh thực chất. |
| Gold isolation | Runner dùng staging có PDF/OCR/chunks, registry tối thiểu và mã legacy; freeze script xác minh thư mục legacy chỉ có mã. Manifest ghi không đọc Gold/query. Các nhãn, cohort kỳ vọng và scoring nằm sau inference. |

## Gold, evaluator và trạng thái

Hash Gold gốc, revision 91, revision 124, log 33 thay đổi và artifacts rescore khớp. Kiểm toán trước đã đối chiếu từng mapping và thứ tự. Adaptation vẫn 2.939 tổng, 2.923 được chấm (1.926 dev, 997 test), 16 EXCLUDED lịch sử. Cohort chưa xác minh giữ trong mẫu theo chính sách. Evaluator SHA-256 `9338ce8a0de4b7a6ed727db95ade396bf7b0f8d98d0cb64e6d441a40237f3510`. Code chấm tập kỳ PS và dãy kỳ VPM, normalise khoảng về RANGE và lọc theo danh sách PDF/tình trạng annotation. Giao thức bổ sung cách tổng hợp micro/macro và các chỉ số issuance trên kết quả đã lưu.

Hạn chế truy vết tệp thô Rule-Based test lịch sử được ghi riêng. Config RB khóa đủ để quy định lượt chạy tương lai. Khác biệt môi trường OpenCV đã biết cần ghi rõ trong manifest thực chạy. Kiểm toán A05/A07 được tham chiếu nguyên kết luận. Bước này chỉ kiểm tra artifacts ngoài Final; tình trạng dữ liệu Final sẽ được xác nhận khi thực hiện protocol sau phê duyệt.

Nguồn: [Phase 2](../begin_period_v1_1/phase_2_reopened_20261128/PHASE_2_MANIFEST.json), [prediction freeze](../begin_period_v1_1/phase_2_reopened_20261128/PREDICTION_FREEZE_MANIFEST.json), [Gold audit](../final_method_selection_audit/GOLD_REVISION_124_AUDIT_REPORT.md), [hạn chế](KNOWN_LIMITATIONS.md), [giao thức](FINAL_EVALUATION_PROTOCOL.md).
