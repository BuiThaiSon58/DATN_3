# Thông tin kiểm chứng PDF

`pdf_verified` là thông tin kiểm chứng, không phải đầu vào tính điểm.

- `true`: có ghi nhận rõ ràng đã đối chiếu PDF; không có nghĩa lượt chuẩn hóa này đã mở lại PDF.
- `null`: chưa đủ ghi nhận để xác định đã đối chiếu hay chưa.
- `false`: chỉ dành cho trường hợp được xác nhận chưa đối chiếu; không suy ra từ việc thiếu ghi chú.

Các giá trị `false` cũ trong output được chuyển thành `null`. Hai Gold pairs
Q069 và Q080 có ghi chú xác minh rõ ràng nên giữ `true`. Thiếu ghi chú trong
Gold không chứng minh chưa từng kiểm tra PDF. Mã tạo phân tích vẫn nhận diện
ghi chú cũ `Verified against PDF`, nhưng trả về `null` nếu không có cụm này.
Các ghi nhận bằng cách diễn đạt khác cần được kiểm tra riêng, không tự gán nhãn.

Thông tin này nằm ở cấp chunk rồi được sao chép sang các pair và evidence;
nhiều lần xuất hiện không phải nhiều lượt kiểm chứng độc lập. Nó không chứng
nhận mọi khía cạnh của relevance, không xác lập nguyên nhân lịch sử và không
thay thế việc kiểm tra nội dung ghi chú.

Các bản trích xuất phụ 95 cặp đã được xóa theo yêu cầu dọn dẹp. Trong tệp gốc
`rq1b/v2/error_analysis/gold_pair_error_audit.jsonl`, 95 cặp này vẫn có
`pdf_verified: null`; không có bản ghi audit gốc nào bị xóa.

Không thay đổi Gold, truy vấn, nội dung chunk, candidate pool đã khóa, ranking,
điểm số, metrics, phép kiểm định, khoảng tin cậy hoặc hình. Không thay đổi
`verification_source`, `review_status` hay các nhãn cơ chế hiện có. Manifest
phân tích chỉ cập nhật mã băm của những output đã đổi field kiểm chứng; thông
tin của lần chạy experiment và mã băm đầu vào được giữ nguyên.

Lệnh chuẩn hóa riêng: `python scripts/normalize_rq1_pdf_verification.py`.
Lệnh này không chạy lại phân tích thống kê, retrieval, Hard/Soft hay evaluation.
