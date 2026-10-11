# B2A — Resolve ambiguous query requirements

AI-assisted Gold draft — chưa phải final Gold. Đây là annotation methodology; không chạy experiment hoặc dùng ranking/method outcome.

Kết quả: 15 RESOLVED, 3 UNRESOLVED, 1 yêu cầu PDF, 50 units draft. Cả bốn input giữ nguyên SHA-256.

| Query | Units | Operation | Status | PDF needed |
|---|---:|---|---|---|
| Q004 | 5 | ENUMERATE | RESOLVED | No |
| Q007 | 0 | SYNTHESIZE | UNRESOLVED | Yes |
| Q008 | 4 | ENUMERATE | RESOLVED | No |
| Q020 | 1 | LOOKUP | RESOLVED | No |
| Q033 | 2 | PERCENT_CHANGE | RESOLVED | No |
| Q041 | 2 | DIFFERENCE | RESOLVED | No |
| Q046 | 2 | DIFFERENCE | RESOLVED | No |
| Q051 | 0 | DIFFERENCE | UNRESOLVED | No |
| Q058 | 0 | DIFFERENCE | UNRESOLVED | No |
| Q060 | 2 | COMPARE | RESOLVED | No |
| Q063 | 2 | COMPARE | RESOLVED | No |
| Q064 | 2 | DIFFERENCE | RESOLVED | No |
| Q070 | 6 | SYNTHESIZE | RESOLVED | No |
| Q071 | 2 | COMPARE | RESOLVED | No |
| Q074 | 5 | SYNTHESIZE | RESOLVED | No |
| Q082 | 5 | SYNTHESIZE | RESOLVED | No |
| Q084 | 5 | SYNTHESIZE | RESOLVED | No |
| Q089 | 5 | SYNTHESIZE | RESOLVED | No |

## UNRESOLVED queries

- Q007: Cần xác minh header nhiều tầng và ánh xạ các số liệu của dòng tài sản bộ phận với từng bộ phận, loại trừ, tổng hợp nhất; sau đó mới chốt answer boundary (cơ cấu bộ phận kèm giá trị hay tổng). Không thể suy chắc chắn từ text đã trải phẳng.
- Q051: Cần người ra query xác nhận 'các khoản cho vay' là ngắn hạn, dài hạn hay tổng hai loại. Text đã thể hiện hai dòng rõ ràng; PDF không giải quyết được lựa chọn scope mà query chưa nêu. Không tự chọn dòng Gold hoặc cộng hai dòng.
- Q058: Cần xác nhận query hỏi cổ phiếu phổ thông đã bán ra công chúng hay đang lưu hành. Không chọn role chỉ vì hai dòng có cùng số liệu hoặc vì Gold định vị một chunk. Text đủ nêu ambiguity; không yêu cầu PDF.

## PDF checks required

- Q007: FPT_Baocaotaichinh_Q2_2025_Hopnhat.pdf, trang vật lý 22 (source page=22). Cần ảnh toàn trang có bảng và header nhiều tầng. Xác minh các cột bộ phận, loại trừ, tổng hợp nhất và dòng tài sản 30/06/2025 trước khi chốt units.
- Q051/Q058 cần clarification của người ra query, không cần PDF chỉ để lựa chọn một nghĩa mà query chưa quy định.

## Narrative-boundary decisions

- Q004: đủ năm điều kiện bán hàng (a)-(e); dừng trước mục dịch vụ. Lời dẫn không là unit thứ sáu.
- Q008: đủ bốn điều kiện dịch vụ (a)-(d); không nhập lời dẫn thành unit lặp. Quy tắc giao dịch nhiều kỳ ngoài danh sách điều kiện là lựa chọn boundary draft cần human review.
- Q070: sáu khía cạnh substantive của mục hàng tồn kho, gồm kê khai thường xuyên thực sự có trong source; dừng trước tài sản cố định.
- Q084: năm khía cạnh substantive của mục hàng tồn kho; không nhập kê khai thường xuyên từ Q070. Câu giá gốc nối giữa hai chunks, dừng trước tài sản sinh học.
- Q070/Q084: thành phần giá gốc sản phẩm và sản phẩm dở dang được giữ thành một requirement về công thức đầy đủ; reviewer cần phê duyệt atomicity, không chia theo số câu.
- Q074/Q082/Q089: bốn thành phần báo cáo trong phạm vi + một kết luận soát xét, tổng năm units/query. Quý II và sáu tháng của cùng báo cáo kết quả kinh doanh được giữ đầy đủ như temporal qualifiers của một scope requirement. Không gọi kết luận soát xét là ý kiến kiểm toán.

## Aggregation decisions

- Q033: ba loại bảo hiểm là một dòng gộp ở mỗi ngày → hai operands, không sáu units.
- Q041: lãi dự thu tiền gửi, tiền cho vay là một dòng gộp ở mỗi ngày → hai operands.
- Q064: lương và thưởng là một dòng số dư phải trả ngắn hạn ở mỗi ngày → hai operands, không expense flow hay mức lương cá nhân.
- Q071: bảo trì hệ thống và triển khai phần mềm là một dòng trả trước ngắn hạn ở mỗi ngày → hai facts.
- Q051: không tự cộng khoản cho vay ngắn hạn và dài hạn, cũng không chọn một dòng bằng Gold locator.

## Other source-grounded decisions

- Q020: chọn gross theo đúng row 'Tổng tài sản thuế thu nhập hoãn lại' trong 12(a); phân biệt với dòng 'Tài sản thuế thu nhập hoãn lại thuần'. Không dựa riêng tên mục.
- Q060/Q063/Q064: mục chi phí phải trả và header ngày xác lập stock tại ngày, không flow trong kỳ.
- Q033: phần trăm dùng đầu kỳ làm baseline; Q041/Q064 dùng cuối kỳ trừ đầu kỳ.
- Q046: hai flow H1/2026; quy ước dấu A-B là convention draft, không claim source quy định phép trừ. Có thể trình bày độ lớn |A-B| kèm chiều, không thay đổi units.
- Q004/Q007/Q046 được kiểm tra corpus dù Gold locator rỗng.

## Validation

PASS: đủ 18 IDs, không trùng, query text nguyên văn, units và citations hợp lệ, trạng thái/remaining_issue/PDF nhất quán, bốn input bất biến. Kiểm tra semantic là AI-assisted source review và cần human approval; validator không chứng minh độc lập tính đúng của Gold.

Chi tiết từng unit, chunk_id và lý do ở b2_review_resolution.jsonl; hash input và phạm vi kiểm tra ở b2_review_manifest.json. RESOLVED chỉ là xử lý ambiguity trong draft, không phải Gold đã được phê duyệt. Các record UNRESOLVED giữ units rỗng.

B2A READY FOR HUMAN REVIEW
