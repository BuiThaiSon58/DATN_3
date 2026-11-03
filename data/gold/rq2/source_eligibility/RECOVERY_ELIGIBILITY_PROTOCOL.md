# RQ2 recovery eligibility — protocol trung lập theo cơ chế V2.1

## 1. Mục tiêu

Protocol mô tả bằng chứng theo trạng thái quan sát được và các phép biến đổi có thể kiểm tra, không theo tên một phương pháp cụ thể. Gold chỉ xác định candidate hiện có gì, thiếu/sai/mơ hồ ở đâu, nguồn xác minh được gì, và điều kiện nào làm bằng chứng có thể đủ. BM25, Hard, Soft, SG-STR hoặc phương pháp tương lai chỉ được đọc ở evaluation sau khi annotation được khóa.

## 2. Bốn lớp khái niệm

### 2.1. Evidence observation

Mô tả candidate cố định, không bổ sung nội dung từ PDF. Các chiều tổng quát:

- `CLAIM_IDENTITY`: đối tượng, chỉ tiêu hoặc phát biểu cần chứng minh;
- `NUMERIC_VALUE`: chữ số, dấu và độ chính xác;
- `UNIT_SCALE`: tiền tệ, đơn vị và hệ số;
- `TEMPORAL_ALIGNMENT`: quan hệ giá trị–cột–kỳ;
- `CONTEXT_HIERARCHY`: section, heading cha/con và vai trò bảng;
- `SOURCE_SCOPE`: doanh nghiệp, báo cáo, phạm vi và loại tài liệu;
- `CONTENT_COMPLETENESS`: toán hạng hoặc nội dung narrative cần thiết;
- `SOURCE_TRACEABILITY`: khả năng nối candidate tới vùng nguồn.

Trạng thái của một chiều là `PRESENT`, `MISSING`, `INCORRECT`, `AMBIGUOUS`, `NOT_ASSESSED` hoặc `NOT_APPLICABLE`. Không được suy `MISSING` chỉ vì schema không có field; phải có căn cứ annotation hoặc kiểm tra nguồn. `NOT_APPLICABLE` chỉ dùng khi chiều đó nằm ngoài evidence contract của unit, ví dụ `NUMERIC_VALUE` và `UNIT_SCALE` đối với `NARRATIVE_ASSERTION`; nó không đồng nghĩa với chưa kiểm tra.

### 2.2. Recovery eligibility

Eligibility được ghi riêng cho từng họ phép biến đổi, không dùng một cờ tổng hợp:

- `SOURCE_ATTRIBUTE_RECOVERY`: khôi phục thuộc tính từ cấu trúc nguồn, ví dụ kỳ, đơn vị hoặc heading;
- `REPRESENTATION_NORMALIZATION`: chuẩn hóa biểu diễn mà không thay đổi nội dung;
- `EVIDENCE_COMPOSITION`: ghép nhiều candidate trong frozen pool;
- `RULE_BASED_DERIVATION`: suy ra theo quy tắc số học hoặc quy tắc miền đã đăng ký.

Mỗi giả thuyết ghi `target_dimensions`, `status`, điều kiện đầu vào và đầu ra kiểm tra được. `CONFIRMED` chỉ có nghĩa tồn tại đường khôi phục hợp lệ; không có nghĩa một phương pháp đã thực hiện thành công. `NOT_ASSESSED` không phải nhãn âm.

Nhóm nhiều candidate đã được người chú giải chọn trong `human_support_sets` là **representation support ở cấp unit**, không phải recovery thành công của từng pair. V2 chỉ ghi membership này trong `representation_support_context`; evaluator cơ sở xử lý AND/OR support set trực tiếp. `EVIDENCE_COMPOSITION` chỉ dùng như recovery hypothesis khi chính thao tác ghép còn cần một quan hệ bổ sung có điều kiện và chưa được biểu diễn bởi support set đã duyệt.

### 2.3. Potential evidence sufficiency

Một support plan là tập candidate và tập điều kiện tối thiểu:

- `REPRESENTATION_SUFFICIENT`;
- `RECOVERABLE_IF_ALL_CONDITIONS_MET`;
- `RECOVERY_PATH_NOT_YET_CONFIRMED`;
- `RECOVERY_PATH_NOT_ASSESSED`;
- `NOT_RECOVERABLE_UNDER_REGISTERED_OPERATIONS`.

Potential sufficiency là trần khả thi, không phải realized sufficiency.

Đối với plan có temporal hypothesis, `potential_sufficiency.temporal_only_assessment` trả lời câu hỏi riêng: nếu ánh xạ thời gian được khôi phục đúng thì candidate có đủ cho unit hay vẫn còn blocker bắt buộc. Ba trạng thái hợp lệ là:

- `SUFFICIENT_IF_TEMPORAL_CORRECT`: temporal recovery đúng là đủ; `remaining_blocking_dimensions` phải rỗng;
- `INSUFFICIENT_AFTER_TEMPORAL`: vẫn còn ít nhất một blocker phi thời gian;
- `NOT_ASSESSED`: chưa duyệt và không được ghi công.

`CONFIRMED` ở hypothesis chỉ xác nhận operation và condition hợp lệ, không tự động đặt `temporal_only_assessment` thành đủ. Người chú giải điền quyết định trong `temporal_only_adjudication.jsonl`; `recovery_eligibility_annotation.jsonl` là artifact do builder hợp nhất và không phải file nhập thủ công.

### 2.4. Realized method evaluation

Với phương pháp `M`, một plan chỉ đạt khi toàn bộ chunk của plan nằm trong prefix đang đánh giá và output thực tế của `M` thỏa từng condition. Gold không được dùng để điền output còn thiếu. `ABSTAIN`, output thiếu hoặc mơ hồ không được nâng thành đủ.

Ranking và recovery là hai trục riêng. Phải đánh giá được BM25/Hard/Soft với hoặc không có từng cơ chế recovery. SG-STR chỉ là một provider của các output mà nó thực sự phát hành, không phải một loại Gold.

## 3. Nguồn được phép dùng khi annotation

- frozen candidate representation và metadata;
- required evidence unit;
- PDF/ảnh nguồn được candidate trỏ tới;
- quy tắc số học hoặc quy tắc miền đã đăng ký;
- candidate khác trong cùng frozen pool khi adjudicate `EVIDENCE_COMPOSITION`.

Không dùng ranking sau rerank, prediction/correction hoặc thành công/thất bại của phương pháp để chọn case hay xác nhận eligibility. Không lấy kỳ trong query để gán ngược cho cột nguồn; phải đọc cấu trúc nguồn trước.

PDF được phép xác minh nguồn và điều kiện recovery nhưng không thay đổi nhãn representation. PDF xác nhận VND không làm raw candidate thành `FULL`; nó chỉ có thể tạo condition `UNIT_SCALE` trong recovery plan.

## 4. Quy tắc annotation

1. Ghi observation trước, recovery sau.
2. Một pair có thể có nhiều thiếu sót và nhiều hypotheses độc lập.
3. Thiếu đơn vị không phủ định khả năng khôi phục kỳ; ghi hai chiều riêng.
4. OCR normalization chỉ hợp lệ khi nội dung không đổi và nguồn xác minh duy nhất.
5. Suy luận số học/miền cần rule ID, version và application; không suy từ kết quả trùng đáp án.
6. Ghép chunk phải liệt kê nhóm tối thiểu và chỉ dùng frozen pool.
7. `REJECTED` cần lý do theo operation đang xét; không dùng một nhãn âm chung.
8. Annotation cũ không đủ chi tiết phải thành `NOT_ASSESSED`, không tự chuyển thành âm tính.
9. `NOT_RECOVERABLE_UNDER_REGISTERED_OPERATIONS` chỉ dùng khi annotation hiện có chứng minh candidate thiếu target content/value hoặc sai claim mà các operation đã đăng ký không được phép bổ sung. Thiếu header, unit, parent context hoặc temporal mapping đơn thuần không đủ để gán trạng thái này.
10. Một record có observation có cấu trúc vẫn có thể là `NOT_ASSESSED`; hoàn thành cấu trúc không đồng nghĩa đã xác nhận hoặc bác bỏ recovery.

## 5. Schema logic tối thiểu

Mỗi record gồm định danh bất biến; `representation`; đủ tám chiều `observations`; `recovery_hypotheses`; `potential_sufficiency`; `representation_support_context`; `annotation_status`; `review_priority`; và `provenance`. `provenance.adjudication_review_status` phân biệt `MIGRATED_UNREVIEWED` với `HUMAN_ADJUDICATED`; record migration không được báo cáo như một quyết định đã self-review. Schema không chứa tên BM25, Hard, Soft, B1, B2 hoặc SG-STR. Tên phương pháp chỉ xuất hiện trong evaluation bundle.

## 6. Phạm vi migration hiện tại

Migration V2 bao phủ 146 pair có representation `PARTIAL` vì đó là phạm vi artifact V1, không phải quy tắc vĩnh viễn. `FULL` dùng trực tiếp ở representation support. `NONE` chỉ được mở recovery plan khi có annotation nguồn độc lập; không suy mặc định từ nhãn.

V2 không coi 133 quyết định âm temporal V1 là 133 trường hợp không thể recovery: các record đó chưa phân biệt operation và phần lớn chỉ sao chép free-text reason.

## 7. Freeze và đánh giá

Record chỉ được nhận realized-recovery credit khi mọi hypothesis bắt buộc là `CONFIRMED`, condition có schema kiểm tra được, method output thực tế thỏa tất cả condition và manifest khóa hash. Plan temporal còn bắt buộc có `temporal_only_assessment.status=SUFFICIENT_IF_TEMPORAL_CORRECT` và không còn blocking dimension. `NOT_RECOVERABLE`, `NOT_ASSESSED`, `INSUFFICIENT_AFTER_TEMPORAL` và `RECOVERY_PATH_NOT_YET_CONFIRMED` đều fail closed; riêng `NOT_ASSESSED` không được báo cáo như một nhãn âm.

Evaluator phải tách ba nhánh: (1) `FULL`/multi-chunk representation support từ unit support; (2) potential recovery plan trong V2.1; (3) method output thực tế. Không được dùng eligibility Gold làm output recovery. Với temporal mapping phải khớp value index, raw value và canonical period; với rule phải có đúng rule/application đã thực thi; với normalization phải có output normalization tương ứng.

Manifest có thể ghi `confirmed_plan_evaluation_ready=true` trong khi `evaluation_ready=false`: trạng thái đầu chỉ cho phép kiểm tra có điều kiện trên 16 plan đã xác nhận; trạng thái sau chỉ được mở khi phạm vi annotation chưa đánh giá không còn là nguồn sai lệch không kiểm soát trong evaluation chính thức.

Quy trình hiện dùng một annotator. Manifest ghi `annotator_count=1`; second review không phải điều kiện bắt buộc và không được tuyên bố là đã thực hiện.
