# Hợp đồng BEGIN_PERIOD dùng để duyệt Phase 2

Áp dụng riêng cho BEGIN_PERIOD trong TPR. Các ngữ nghĩa khác, SRL, HSV, TCC, SD và quy tắc công bố cả dòng giữ nguyên. Dữ liệu Gold và dự đoán cũ chỉ phục vụ evaluation hoặc đối chiếu hồi quy sau inference.

## 1. Xác minh vai trò ngữ nghĩa

Mỗi ngày phải liên kết với đúng biểu thức hoặc mệnh đề và đối tượng báo cáo. Bằng chứng cần lưu đoạn nguyên văn, vị trí hoặc phạm vi ký tự nếu có và vai trò ngày. Chấp nhận ngày đầu kỳ ghi trong header path của cột, hoặc ngày so sánh được xác nhận trong mệnh đề chỉ đích danh báo cáo tình hình tài chính đúng kỳ và phạm vi hợp nhất hoặc riêng. Chữ «số liệu so sánh» ở đầu một đoạn dài chưa đủ để gán cùng vai trò cho mọi ngày. Ngày thuộc báo cáo kết quả kinh doanh, lưu chuyển tiền tệ, hiệu lực chế độ hoặc chữ ký là ngày có vai trò khác. Khi mệnh đề hoặc đối tượng báo cáo không rõ, ghi UNVERIFIED.

## 2. Xác minh tính áp dụng

- **Cột.** Kiểm chứng liên kết header path với đúng cột số. Một ngày ở cột liền kề cần bằng chứng cho thấy nó bao phủ cột mục tiêu.
- **Bảng.** Kiểm chứng tiêu đề, vùng bảng hoặc chú thích liên kết trực tiếp tới bảng và vai trò ngày của cột đầu kỳ.
- **Trang.** Cùng trang là điều kiện cần cho bằng chứng PAGE_SCOPED. Cần thêm liên kết đúng bảng hoặc phạm vi header. Khác trang chỉ có thể áp dụng nếu xác minh bảng tiếp nối hoặc có dẫn chiếu cụ thể. Cùng trang khác bảng và đã xác định chủ thể thì loại khỏi tập cạnh tranh.
- **Báo cáo.** Mệnh đề về số so sánh của báo cáo tình hình tài chính áp dụng khi xác minh bảng đích thuộc đúng báo cáo đó và cột đích là cột số so sánh. Bảng thuyết minh cần dẫn chiếu hoặc liên kết đã xác minh tới số so sánh tương ứng. Chủ thể không rõ hoặc phạm vi bảng chưa chứng minh được thì giữ UNVERIFIED.

Với mỗi bằng chứng, APPLICABLE đòi hỏi cả vai trò lẫn phạm vi đã xác minh. NOT_APPLICABLE cần bằng chứng xác định vai trò khác hoặc bảng đích khác. UNVERIFIED dùng khi thông tin còn thiếu hoặc không đọc được. Với ngày không đọc được nhưng nguồn có thể chi phối cột, giữ một ứng viên chưa xác minh có khả năng cạnh tranh.

Chỉ RESOLVED thành POINT_IN_TIME khi có đúng một ngày áp dụng và không còn bằng chứng chưa xác minh có khả năng đổi ngày. Nhiều bằng chứng áp dụng cùng ngày hỗ trợ cùng một kết quả. Nhiều ngày áp dụng thực sự thì TABLE_AS_OF_DATE_CONFLICT. Ngày cạnh tranh chưa xác minh thì trả BEGIN_PERIOD_APPLICABILITY_UNVERIFIED. Không có ngày áp dụng và không còn ứng viên cạnh tranh thì COMPARATIVE_AS_OF_DATE_MISSING. Một bằng chứng chưa xác minh trùng ngày đã chọn không làm tăng mức chứng minh. Không chọn theo số lần xuất hiện, độ gần ngày hoặc độ hẹp phạm vi. Khi BEGIN_PERIOD chưa phân giải thì giữ ABSTAIN toàn dòng.

## Fallback

Chỉ giữ R3_VERIFIED_FINANCIAL_POSITION_PRIOR_YEAR_END nếu nguồn xác nhận cột đích thực sự tham chiếu ngày cuối năm trước. Ngày phải qua cả hai bước xác minh ở trên. Được dùng ngày niên độ khác khi nguồn xác nhận đó là ngày tham chiếu của cột. Không suy diễn 31/12, 01/01 hoặc reporting_period.start từ nhãn tương đối. Không quy đổi giữa 31/12 và 01/01. Sáu giả thuyết ADP đúng của Development phải được bảo vệ bằng mệnh đề đối chiếu trang 32 và phạm vi bảng đã liên kết. Nếu không tái lập được, ghi regression và dừng tại Gate 2.

## Dấu vết

Mỗi giả thuyết BEGIN_PERIOD ghi target_context (PDF, trang, statement, table identity hoặc bbox, ordinal nguồn, value_index), header_evidence và candidate_evidence. Mỗi ứng viên giữ định danh bằng chứng, ngày hoặc null, nguyên văn, span, source_level, source_page, bbox và token_ids nếu có, chủ thể báo cáo, semantic_role, kết quả xác minh vai trò, applicability_status và applicability_reason. Ghi accepted_evidence, rejected_evidence, unverified_evidence, eligible_dates, conflict_dates, selected_date, resolution_rule, resolution_status và abstain_reason. Lưu cả ca thành công và thất bại, null khi chưa có dữ liệu. Toàn bộ trace được tạo lúc inference từ nguồn.

Không có yêu cầu phải khôi phục 91 hay 149 dòng. Dùng bộ kiểm thử đã khóa để bảo vệ quyết định đúng và kiểm tra abstention khi không đủ căn cứ.
