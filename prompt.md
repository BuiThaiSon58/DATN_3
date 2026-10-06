Bạn đang cập nhật bộ context của Project đồ án tốt nghiệp.

Hãy đọc và đối chiếu:

1. MASTER_CONTEXT.md
2. CURRENT_STATE.md
3. DECISION_LOG.md
4. Toàn bộ thông tin, file, kết quả và quyết định mới trong session hiện tại.

THỨ TỰ ƯU TIÊN CONTEXT:
1. Instruction/file mới nhất tôi cung cấp.
2. CURRENT_STATE.md.
3. Decision ACTIVE mới nhất trong DECISION_LOG.md.
4. MASTER_CONTEXT.md.
5. Các chat cũ trong Project.

Không sử dụng decision có STATUS = DEPRECATED.

==================================================
MỤC TIÊU
==================================================

Cập nhật 3 file context sao cho chúng phản ánh chính xác trạng thái
cuối cùng của đồ án sau session hiện tại.

Không được tự suy đoán thông tin không có bằng chứng.

Nếu thông tin mới mâu thuẫn với thông tin cũ:
- ưu tiên version mới hơn;
- nêu rõ xung đột;
- không trộn hai thiết kế khác version;
- nếu một decision cũ bị thay thế, đánh dấu nó DEPRECATED
  và chỉ rõ decision mới supersede nó.

==================================================
QUY TẮC CẬP NHẬT MASTER_CONTEXT.md
==================================================

Chỉ sửa MASTER_CONTEXT.md nếu session hiện tại có thay đổi mang tính
ổn định hoặc cấp thiết kế, ví dụ:

- đổi tên/hướng đề tài;
- đổi problem statement;
- đổi RQ;
- đổi pipeline tổng thể;
- đổi định nghĩa Gold/Extracted provenance;
- đổi nguyên tắc Hard/Soft;
- đổi evaluation philosophy;
- đổi annotation rule quan trọng;
- đổi contribution/research scope;
- đổi schema chuẩn có tính lâu dài.

KHÔNG cập nhật MASTER_CONTEXT chỉ vì:
- annotate thêm một batch;
- số record thay đổi;
- chạy thêm một experiment;
- đổi file dataset;
- có một lỗi tạm thời;
- thay đổi tiến độ.

Nếu không có thay đổi cấp thiết kế:
giữ nguyên MASTER_CONTEXT.md.

==================================================
QUY TẮC CẬP NHẬT CURRENT_STATE.md
==================================================

CURRENT_STATE phải phản ánh trạng thái thực tế HIỆN TẠI.

Cập nhật khi có thay đổi về:

- current research phase;
- dataset counts;
- số Annotated / UNANNOTATED / NEED_FIX / NEED_PDF;
- batch vừa hoàn thành;
- batch hiện tại;
- batch tiếp theo;
- query counts;
- latest filenames;
- schema hiện đang sử dụng;
- implementation status;
- experiment status;
- model/config đang dùng;
- unresolved problems;
- current TODO;
- deadline/progress nếu có thay đổi;
- Last Session Delta.

Nếu không biết giá trị chính xác:
ghi UNKNOWN / NOT YET DETERMINED.

Không tự suy ra số liệu.

Ví dụ:
nếu checkpoint trước là 588 UNANNOTATED và đã review 40 records,
KHÔNG tự ghi còn 548 nếu chưa xác minh trạng thái thực tế của 40 records.

==================================================
QUY TẮC CẬP NHẬT DECISION_LOG.md
==================================================

Chỉ thêm decision nếu session có một lựa chọn/thiết kế đã được CHỐT
hoặc một quyết định cần quản lý version.

Mỗi decision mới phải có:

### DXXX — Short decision name
Date: YYYY-MM-DD
Status: ACTIVE / TENTATIVE / OPTIONAL / DEPRECATED
Supersedes: [ID nếu có]

Decision:
...

Reason:
...

Impact:
- dataset:
- schema:
- experiment:
- report:

Phân biệt rõ:

FACT / STATE:
- số record;
- đã review batch;
- file mới;
- đã chạy experiment.

→ ghi CURRENT_STATE.

DECISION:
- chọn Top-N = 50;
- đổi schema;
- đổi RQ;
- giữ RQ2 khi thu hẹp scope;
- thay đổi scoring formula.

→ ghi DECISION_LOG.

Không biến state/fact thành decision.

==================================================
QUY TẮC DATASET
==================================================

Nếu session có dataset/file mới:

- đọc schema thực tế trước;
- không invent field;
- không tự rename field;
- không tự đổi label;
- không normalize về schema cũ nếu schema mới rõ ràng là version mới hơn;
- nếu phát hiện schema conflict, báo rõ trước khi cập nhật context.

==================================================
QUY TẮC ANNOTATION
==================================================

Nếu session liên quan annotation:

- chỉ yêu cầu PDF khi OCR/text hiện tại không đủ xác minh;
- correction phải ghi:
  record,
  field,
  current value,
  proposed value,
  reason,
  PDF needed YES/NO.

Chỉ cập nhật Current State dựa trên trạng thái thực tế của file sau xử lý,
không dựa trên phép tính suy đoán.

==================================================
QUY TẮC RESEARCH DESIGN
==================================================

Khi có thay đổi research design:

- phản biện như reviewer/GVHD;
- kiểm tra xem contribution có nguy cơ chỉ là comparison hay không;
- phân biệt engineering implementation với research contribution;
- không silently đưa một ý tưởng thử nghiệm vào MASTER_CONTEXT
  nếu nó vẫn chỉ là tentative.

==================================================
OUTPUT BẮT BUỘC
==================================================

Trước tiên xuất:

# CONTEXT UPDATE REPORT

## 1. Changes detected
Những gì thực sự thay đổi trong session.

## 2. Conflicts detected
Thông tin mới nào mâu thuẫn với context cũ.

## 3. MASTER_CONTEXT
- UPDATE / NO UPDATE
- lý do.

## 4. CURRENT_STATE
- các section cần cập nhật;
- giá trị mới.

## 5. DECISION_LOG
- decision mới;
- decision bị supersede;
- decision cần DEPRECATED;
- hoặc NO UPDATE.

## 6. Unknown / unresolved
Những thông tin chưa đủ bằng chứng, tuyệt đối không tự điền.

Sau report, tạo ra:

1. MASTER_CONTEXT.md hoàn chỉnh mới nhất
   - nếu không thay đổi thì giữ nguyên version/content.

2. CURRENT_STATE.md hoàn chỉnh mới nhất
   - tăng State version nếu có thay đổi.

3. DECISION_LOG.md hoàn chỉnh mới nhất
   - tăng Log version nếu có thay đổi.

==================================================
VERSIONING
==================================================

Ví dụ:

MASTER_CONTEXT:
v1.0 → v1.1 chỉ khi thiết kế ổn định thay đổi.

CURRENT_STATE:
v1.1 → v1.2 mỗi lần snapshot trạng thái được cập nhật đáng kể.

DECISION_LOG:
v1.1 → v1.2 khi thêm/sửa trạng thái decision.

Không tăng version của file nếu file không thay đổi.

==================================================
CUỐI CÙNG
==================================================

Không được bỏ nội dung cũ vẫn còn hiệu lực.

Không được rewrite toàn bộ theo cách làm mất chi tiết đã có.

Không được sử dụng decision DEPRECATED.

Nếu có xung đột mà không xác định được version nào mới hơn,
hãy đánh dấu NEED_CONFIRMATION thay vì tự chọn.

Hãy cập nhật thẳng vào các file hiện có