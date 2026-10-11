# B1 — Query semantic audit

B1 AUDIT COMPLETE

Nguồn phân loại duy nhất: `data/queries/queries.jsonl` (87 query). Canonical input giữ nguyên bằng SHA-256.

Các ước lượng là cấu trúc information requirement, chưa là annotation unit chính thức. NEEDS_REVIEW là đầu ra hợp lệ của B1 và chưa được resolve.

Quy ước taxonomy: câu hỏi hai giá trị ‘lần lượt’ thuộc COMPARISON/COMPARE; không hàm ý phép trừ. Các nhóm số liệu ghép được review khi wording không xác định tổng hợp hay riêng. Operation chính không tạo thêm unit cho phép tính hoặc nhận định suy ra.

Không đọc evidence, relevance labels, nội dung truy hồi, ranking hay kết quả thí nghiệm để tạo classification.

| Query type | Total | SINGLE | MULTI | UNKNOWN | NEEDS_REVIEW |
|---|---:|---:|---:|---:|---:|
| SINGLE_FACT | 33 | 33 | 0 | 0 | 1 |
| COMPARISON | 18 | 0 | 18 | 0 | 3 |
| DERIVED | 28 | 0 | 28 | 0 | 6 |
| ENUMERATION | 2 | 0 | 2 | 0 | 2 |
| NARRATIVE | 3 | 0 | 0 | 3 | 3 |
| SYNTHESIS | 3 | 0 | 3 | 0 | 3 |
| TOTAL | 87 | 33 | 51 | 3 | 18 |

```text
Total queries: 87
READY: 69
NEEDS_REVIEW: 18

SINGLE: 33
MULTI: 51
UNKNOWN: 3

estimated one-unit queries: 33
estimated multi-unit queries: 42
estimated unit count unknown: 12
```

MULTI có count=null là query chắc chắn có nhiều requirement nhưng chưa biết số lượng; không tính vào estimated multi-unit có số cụ thể.

## NEEDS_REVIEW — quyết định cần ở Bước 2

### Q004

Theo thuyết minh BCTC hợp nhất Q1/2026 của FPT, doanh thu bán hàng được ghi nhận khi đáp ứng những điều kiện nào?

Lý do review: Query yêu cầu toàn bộ điều kiện ghi nhận doanh thu bán hàng nhưng không nêu số điều kiện hoặc ranh giới từng điều kiện.

Quyết định cần ở Bước 2: Xác định phạm vi danh sách đầy đủ và cách tách từng điều kiện thành requirement độc lập.

### Q007

Theo thuyết minh BCTC hợp nhất Q2/2025 của FPT, tài sản bộ phận tại ngày 30/06/2025 được trình bày như thế nào?

Lý do review: ‘Tài sản bộ phận ... được trình bày như thế nào’ chưa chỉ rõ cần cách trình bày, danh sách bộ phận, số liệu theo bộ phận hay kết hợp các nội dung này.

Quyết định cần ở Bước 2: Xác định ranh giới câu trả lời và số requirement; chưa quyết định SINGLE hay MULTI.

### Q008

Theo thuyết minh BCTC hợp nhất Q2/2025 của FPT, doanh thu từ cung cấp dịch vụ được ghi nhận theo những điều kiện nào?

Lý do review: Query yêu cầu toàn bộ điều kiện ghi nhận doanh thu dịch vụ nhưng không nêu số điều kiện hoặc phạm vi các điều kiện.

Quyết định cần ở Bước 2: Xác định danh sách điều kiện cần thiết và granularity của requirement; chưa gán số unit chính xác.

### Q020

Theo mục 12(a) 'Tài sản thuế thu nhập hoãn lại - thuần' trong thuyết minh BCTC hợp nhất Q2/2025 của VNM, tổng tài sản thuế thu nhập hoãn lại tại ngày 30/06/2025 là bao nhiêu?

Lý do review: Tên mục được dẫn có ‘- thuần’, trong khi đối tượng hỏi là ‘tổng tài sản thuế thu nhập hoãn lại’; chưa rõ hỏi tổng trước bù trừ hay giá trị thuần.

Quyết định cần ở Bước 2: Xác nhận đại lượng cần trả lời là gross total hay net amount; giữ nguyên query canonical.

### Q033

Theo thuyết minh BCTC hợp nhất Q1/2026 của FPT, số dư bảo hiểm xã hội, y tế và thất nghiệp đã thay đổi bao nhiêu phần trăm từ ngày 31/12/2025 đến ngày 31/03/2026?

Lý do review: ‘Số dư bảo hiểm xã hội, y tế và thất nghiệp’ chưa xác định là một số tổng hợp hay các khoản riêng với phần trăm thay đổi riêng.

Quyết định cần ở Bước 2: Xác nhận aggregation: một đại lượng ở hai ngày hay từng loại bảo hiểm; sau đó xác định số operand và mẫu số tương ứng.

### Q041

Theo thuyết minh BCTC hợp nhất Q2/2025 của FPT, số dư lãi dự thu tiền gửi, tiền cho vay đã tăng hoặc giảm bao nhiêu đồng từ ngày 31/12/2024 đến ngày 30/06/2025?

Lý do review: ‘Số dư lãi dự thu tiền gửi, tiền cho vay’ có thể là một tổng chung hoặc hai khoản riêng; cách hiểu làm thay đổi số operand.

Quyết định cần ở Bước 2: Xác nhận yêu cầu tổng hợp hay riêng từng loại lãi dự thu và cách tính chênh lệch tương ứng.

### Q046

Trên báo cáo lưu chuyển tiền tệ riêng của công ty mẹ Q2/2026 của FPT, dòng tiền thuần từ hoạt động kinh doanh và dòng tiền thuần từ hoạt động đầu tư trong sáu tháng đầu năm 2026 chênh lệch bao nhiêu?

Lý do review: Query yêu cầu chênh lệch giữa hai dòng tiền nhưng không nêu lấy kinh doanh trừ đầu tư, chiều ngược lại hay độ lớn tuyệt đối.

Quyết định cần ở Bước 2: Chốt chiều phép trừ hoặc quy ước độ lớn chênh lệch; hai loại dòng tiền là hai operand.

### Q051

Theo thuyết minh BCTC riêng của công ty mẹ Q2/2026 của FPT, tại ngày 30/06/2026 tiền gửi có kỳ hạn chênh lệch bao nhiêu so với các khoản cho vay, và khoản nào lớn hơn?

Lý do review: ‘Chênh lệch bao nhiêu ... và khoản nào lớn hơn’ xác định hai đại lượng nhưng chưa chốt số chênh lệch có dấu hay độ lớn kèm kết luận lớn hơn.

Quyết định cần ở Bước 2: Chốt cách biểu diễn chênh lệch và chiều phép trừ; kết luận lớn hơn được suy ra từ hai operand, không tự thêm unit.

### Q058

Theo thuyết minh BCTC riêng Q2/2025 của HPG, tại ngày 30/06/2025 số cổ phiếu đăng ký phát hành có chênh lệch với số cổ phiếu phổ thông hay không; nếu có thì chênh lệch bao nhiêu?

Lý do review: Query hỏi có chênh lệch và nếu có chênh lệch bao nhiêu, nhưng chưa nêu số chênh lệch có dấu hay độ lớn tuyệt đối.

Quyết định cần ở Bước 2: Chốt chiều/độ lớn phép trừ và xử lý trường hợp bằng nhau; hai loại số cổ phiếu là hai operand.

### Q060

Theo thuyết minh BCTC hợp nhất Q2/2026 của HPG, chi phí lãi vay tại ngày 30/06/2026 và ngày 01/01/2026 lần lượt là bao nhiêu?

Lý do review: ‘Chi phí lãi vay tại ngày’ chưa rõ là số dư nghĩa vụ/chi phí phải trả tại ngày hay chi phí ghi nhận cho khoảng thời gian kết thúc tại ngày đó.

Quyết định cần ở Bước 2: Xác nhận stock hay flow và, nếu là flow, khoảng thời gian cho từng giá trị được hỏi.

### Q063

Theo thuyết minh BCTC hợp nhất Q2/2026 của HPG, chi phí khuyến mại tại ngày 30/06/2026 và ngày 01/01/2026 lần lượt là bao nhiêu?

Lý do review: ‘Chi phí khuyến mại tại ngày’ chưa rõ là số dư tại ngày hay chi phí của một kỳ kết thúc tại ngày đó.

Quyết định cần ở Bước 2: Xác nhận stock hay flow và ranh giới thời gian của hai giá trị.

### Q064

Theo thuyết minh BCTC hợp nhất Q2/2026 của HPG, mức lương và thưởng đã tăng hoặc giảm bao nhiêu đồng từ ngày 01/01/2026 đến ngày 30/06/2026?

Lý do review: ‘Mức lương và thưởng’ chưa rõ là một số dư tổng hợp hay từng khoản riêng; ‘mức ... tại ngày’ cũng chưa phân biệt số dư với chi phí trong kỳ.

Quyết định cần ở Bước 2: Xác nhận đại lượng tổng hợp/riêng, stock/flow và các operand của phép tính thay đổi.

### Q070

Theo thuyết minh BCTC riêng giữa niên độ Q1/2025 của VNM, chính sách ghi nhận và đo lường hàng tồn kho được mô tả như thế nào?

Lý do review: Ranh giới narrative chưa rõ: ‘chính sách ghi nhận và đo lường hàng tồn kho’ không xác định các assertion bắt buộc để câu trả lời đầy đủ.

Quyết định cần ở Bước 2: Xác định answer rubric và granularity của assertion; chưa ấn định số unit hoặc SINGLE/MULTI.

### Q071

Theo thuyết minh BCTC riêng giữa niên độ Q1/2025 của VNM, chi phí bảo trì hệ thống và triển khai phần mềm trả trước tại ngày 31/03/2025 và ngày 01/01/2025 lần lượt là bao nhiêu?

Lý do review: ‘Chi phí bảo trì hệ thống và triển khai phần mềm trả trước’ chưa rõ chỉ một khoản tổng hợp hay hai khoản chi phí riêng tại mỗi ngày.

Quyết định cần ở Bước 2: Xác nhận aggregation và số requirement ở mỗi ngày; không suy số unit từ liên từ ‘và’.

### Q074

Theo báo cáo soát xét BCTC riêng giữa niên độ Q1/2025 của VNM, đối với báo cáo tài chính tại ngày 31/03/2025 và kỳ ba tháng kết thúc ngày 31/03/2025, báo cáo soát xét bao quát những báo cáo tài chính nào và kết luận chung của kiểm toán viên là gì?

Lý do review: Có hai nhóm yêu cầu rõ là phạm vi các báo cáo được soát xét và kết luận chung, nhưng query không nêu số thành phần trong danh sách phạm vi.

Quyết định cần ở Bước 2: Chốt granularity từng thành phần phạm vi và assertion kết luận; tổng số unit hiện chưa xác định.

### Q082

Theo báo cáo soát xét BCTC hợp nhất giữa niên độ Q2/2025 của VNM, đối với báo cáo tài chính tại ngày 30/06/2025 và kỳ sáu tháng kết thúc ngày 30/06/2025, báo cáo soát xét bao quát những báo cáo tài chính nào và kết luận chung của kiểm toán viên là gì?

Lý do review: Có hai nhóm yêu cầu là phạm vi các báo cáo được soát xét và kết luận chung; số thành phần phạm vi không được nêu trong query.

Quyết định cần ở Bước 2: Chốt granularity danh sách phạm vi và kết luận; không giả định số thành phần từ kiến thức ngoài query.

### Q084

Theo thuyết minh BCTC hợp nhất giữa niên độ Q2/2026 của VNM, chính sách ghi nhận và đo lường hàng tồn kho được mô tả như thế nào?

Lý do review: Ranh giới narrative chưa rõ: ‘chính sách ghi nhận và đo lường hàng tồn kho’ không xác định các assertion cần có trong câu trả lời đầy đủ.

Quyết định cần ở Bước 2: Xác định answer rubric, ranh giới và granularity trước khi ấn định số unit.

### Q089

Theo báo cáo soát xét BCTC hợp nhất giữa niên độ Q2/2026 của VNM, đối với báo cáo tài chính tại ngày 30/06/2026 và kỳ sáu tháng kết thúc ngày 30/06/2026, báo cáo soát xét bao quát những báo cáo tài chính nào và kết luận chung của kiểm toán viên là gì?

Lý do review: Query yêu cầu phạm vi các báo cáo được soát xét và kết luận chung; số thành phần trong phạm vi chưa được nêu.

Quyết định cần ở Bước 2: Chốt granularity danh sách phạm vi và assertion kết luận; chưa gán tổng số unit.

