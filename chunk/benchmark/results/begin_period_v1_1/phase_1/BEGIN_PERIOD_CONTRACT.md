# Hợp đồng đề xuất cho BEGIN_PERIOD

Chỉ áp dụng cho nhánh BEGIN_PERIOD của TPR. Giữ nguyên cơ chế từ chối công bố cả dòng khi thiếu bất kỳ kỳ bắt buộc nào. Hợp đồng này chưa được phê duyệt để triển khai.

## Đầu vào và phạm vi

Mỗi giả thuyết phải giữ định danh PDF, trang, bảng, chỉ số giá trị, cột nguồn, ngữ nghĩa header và bằng chứng nguồn. Định danh bảng cần gắn với vùng hoặc tiêu đề đã định vị trên trang. Nếu chưa có định danh đáng tin, trạng thái thường là chưa xác minh. Văn bản nguồn lấy từ PDF và OCR hiện dùng, cùng các metadata ngày báo cáo có nguồn. Không dùng nhãn tham chiếu hoặc kỳ trích xuất ban đầu để chọn ngày.

- Cột. Chấp nhận ngày khi nằm trong header path của đúng cột và có ngữ nghĩa ngày đầu kỳ hoặc ngày đối chiếu của cột đó.
- Bảng. Chấp nhận biểu thức quy định ngày đầu kỳ khi có liên kết rõ với đúng bảng và cột đang xét. Một biểu thức ngày cho cả bảng chỉ bao phủ cột đầu kỳ khi diễn đạt rõ vai trò đó.
- Trang. Xác minh trang bằng nhau là điều kiện cần. Cần thêm quan hệ với vùng hoặc danh tính bảng. Bằng chứng khác trang chỉ có thể được dùng nếu có quan hệ tiếp nối đã xác minh và khi đó phải ghi nguồn phạm vi bảng thay cho phạm vi trang đơn thuần.
- Báo cáo. Tách mệnh đề theo câu, tiêu đề và chủ thể để gắn vai trò cho từng ngày. Mệnh đề phải quy chiếu báo cáo tình hình tài chính và đúng phạm vi riêng hoặc hợp nhất. Thuyết minh chỉ được bao phủ khi có liên kết đã xác minh đến bảng tương ứng. Ngày kết thúc báo cáo kinh doanh, lưu chuyển tiền tệ, hiệu lực chế độ và ngày ký thuộc vai trò riêng.

## Phân loại bằng chứng và quyết định

1. Kiểm tra ngày lịch hợp lệ và phạm vi nguồn. Giữ từng bằng chứng riêng, kể cả khi nhiều bằng chứng cho cùng ngày.
2. APPLICABLE cần đồng thời đúng vai trò và đúng phạm vi đích. NOT_APPLICABLE cần căn cứ loại trừ, ví dụ mệnh đề gán ngày cho báo cáo khác hoặc ngày hiệu lực chính sách. UNVERIFIED dùng khi chưa chứng minh được một trong hai điều kiện. Không xem thiếu thông tin là căn cứ loại trừ.
3. Tạo tập ngày áp dụng và tập ngày chưa xác minh có khả năng cạnh tranh. Nhiều chứng cứ cùng ngày tính là một ngày. Không ưu tiên ngày theo phạm vi hẹp, tần số hoặc độ gần ngày báo cáo.
4. RESOLVED với POINT_IN_TIME chỉ khi có đúng một ngày áp dụng và không còn ngày cạnh tranh chưa xác minh có thể đổi kết quả. UNVERIFIED cùng ngày không tạo xung đột nhưng không tăng mức chứng minh.
5. Nhiều ngày áp dụng thì báo xung đột. Ngày cạnh tranh chưa xác minh thì từ chối vì chưa đủ phạm vi. Tập ngày áp dụng rỗng thì từ chối vì thiếu bằng chứng. Khi ngữ nghĩa dòng chưa phân giải, chính sách công bố cả dòng giữ nguyên.
6. R3_VERIFIED_FINANCIAL_POSITION_PRIOR_YEAR_END chỉ được giữ khi nguồn xác nhận cột dùng số đối chiếu cuối năm trước và khớp phạm vi bảng. Tên cột tương đối hoặc metadata ngày cuối báo cáo riêng lẻ chưa đủ. Giữ nguyên mốc ngày in hoặc quy chiếu trên nguồn. Không tự chuyển 31/12 sang 01/01. Chỉ chọn 01/01 nếu nguồn xác nhận đúng ngày và vai trò của ô.

## Dấu vết bắt buộc

Dấu vết cho cả ca thành công và thất bại gồm target_context, value_index, source_column_ordinal, header_evidence, candidate_evidence, applicability_status, applicability_reason, accepted_evidence, rejected_evidence, unverified_evidence, eligible_dates, conflict_dates, selected_date, resolution_rule, resolution_status và abstain_reason. Mỗi bằng chứng giữ ngày, văn bản, trang, vai trò, phạm vi, quy tắc và tọa độ hoặc token ID nếu nguồn có cung cấp. Giá trị thiếu giữ null. Dấu vết do inference tạo. Chấm nhãn chỉ thực hiện sau khi khóa predictions.

## Điều kiện trước triển khai

Đối chiếu nguồn và quy tắc Gold cho 31/12/2025 so với 01/01/2026 tại BID và GAS. Bảo vệ sáu giả thuyết Development đúng hiện dùng fallback, cùng 23 giả thuyết đúng theo bằng chứng so sánh. Nếu nguồn chưa phân biệt được ngày chính xác theo giao thức hiện hành, giữ từ chối công bố cho ca đó.
