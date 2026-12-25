# Tổng kết cải tiến chatbot và nghiệm thu hồi quy

## 1. Kết quả chính

Demo ON đạt 68/68 ca chấm tự động trên bộ câu hỏi đã dùng để sửa lỗi. Truy hồi thích ứng tìm đủ nhóm cho 40/81 câu, thấp hơn mục tiêu 53/81. Ba tài liệu đã dùng để điều chỉnh OCR đều cho đúng số và trang. Bộ đọc bổ sung chưa thu được dữ kiện ở 50 trang của mười PDF khác. Kết quả chưa chứng minh khả năng tổng quát hóa.

| Phép kiểm | Trước | Sau | Mục tiêu |
|---|---:|---:|---:|
| Đúng toàn lượt Demo ON | 56/68 | 68/68 | ≥62 |
| Đúng trên câu cần trả lời ON | 38/50 | 50/50 | ≥44 |
| Từ chối ON | 18/18 | 18/18 | 18 |
| Quý và lũy kế ON | 10/10 | 10/10 | 10 |
| Đúng toàn lượt Demo OFF | 31/68 | 36/68 | — |
| Đủ nhóm khi ép Top 5 ON | 38/81 | 38/81 | 53 |
| Đúng giá trị và trang trên ba PDF hồi quy | 0/3 | 3/3 | 3 |
| Chrome | 2/3 | 3/3 | 3 |

Bộ 82 ca gồm 68 lượt chấm tự động, 9 ca lịch sử có số liệu và 5 câu chính sách ngoài mẫu số. Bộ chấm yêu cầu đúng trường cấu trúc, ngày, phạm vi, đơn vị, trích dẫn và phép tính áp dụng. Hai ca từng hiển thị đúng trích đoạn đã được biểu diễn thành dữ kiện. Năm ca phân tích từng dùng sửa lỗi định tuyến. Không suy ra mọi câu trả lời đều chính xác hoặc tỷ lệ bịa số bằng không.

## 2. Thay đổi và phép kiểm

- Đồng bộ lần khởi tạo cookie giữa thư viện tài liệu và hội thoại. Chrome kiểm tra hai kích thước màn hình cùng một ca FPT bổ sung số, tải lại, sửa nợ và tính lại tỷ lệ. Kiểm thử đạt sau sửa, chưa tách riêng tác động của từng yêu cầu đồng thời.
- Bổ sung tài sản ngắn hạn, chi phí tài chính, chi phí bán hàng và tra cứu tiền theo ngữ cảnh. Tận dụng kế hoạch chỉ tiêu × kỳ, Decimal, kiểm tra xung đột, nguồn và chế độ tải PDF nền hiện có. Mỗi lượt lọc dữ kiện theo tài liệu và ánh xạ kỳ đang bật, kể cả dòng phù hợp nằm ngoài cửa sổ ban đầu. Không sao chép Gold sang ứng dụng.
- Đọc bổ sung trang bảng có dấu hiệu thiếu dòng bằng Tesseract 300 DPI sau khi bỏ đường kẻ. Lưu tạm kết quả đọc trang trong tiến trình theo đường dẫn tài liệu, thời điểm sửa, trang, chương trình OCR và phiên bản xử lý. OFF và ON chỉ chia sẻ văn bản thô, không chia sẻ câu trả lời. Dữ kiện được tạo theo lượt, chưa có kho SQLite riêng.
- DBC thiếu số ở dòng tổng. LBM bị tách cột. VTD sai tên dòng. Kiểm tra tiêu đề, thứ tự ngày, dấu phân cách và dấu hiệu nhận dạng chỉ tiêu. DBC trang 2 trả 394.003.156.136 VND, LBM trang 2 trả 993.421.896.758 VND, VTD trang 5 trả 11.463.932.152 VND. LBM dùng thêm khai báo tiền tệ kế toán trang 6, căn cứ này yếu hơn đơn vị ghi tại bảng. Đây là chạy lại từ PDF và chỉ mục đã nhập, chưa đo lại tải lạnh. Tên tệp có thể là nguồn mã công ty. Cần đối chiếu khi tên tệp thiếu tin cậy.
- [Sàng lọc bổ sung](screen.json) xét năm trang đầu của mười PDF hợp nhất tiếp theo theo tên tệp, loại ba mã đã dùng. Không tìm thấy dòng qua bộ lọc hẹp. Chưa xác nhận từng trang có chỉ tiêu phù hợp, nên đây là phép thử trích xuất, chưa phải điểm hỏi đáp. Các PDF thuộc benchmark Final, chưa xác lập tập độc lập hoàn toàn.
- Với Ollama, giới hạn bốn trích đoạn, mỗi đoạn tối đa 800 ký tự, giữ trường giá trị và kỳ, 220 token đầu ra, ngữ cảnh 4.096 token và giữ mô hình 15 phút. Trả từng đoạn đã kiểm tra, chuyển sang trích nguồn khi quá 15 giây. Lỗi kết nối vẫn báo lỗi và không ghi lượt dở dang. Kiểm thử giả lập timeout tách riêng với lượt chạy thật.

## 3. Đối chứng thành phần

| Cấu hình | Câu đủ | Đơn vị đủ | Số nguồn trung bình |
|---|---:|---:|---:|
| [Top 5 OFF](off/summary.json) | 38/81 | 79/155 | 3,20 |
| [Top 5 ON](top5/summary.json) | 38/81 | 79/155 | 3,26 |
| [Thích ứng ON, tắt bổ sung dòng ngoài cửa sổ](no_facts/summary.json) | 40/81 | 84/155 | 3,93 |
| [Thích ứng ON đầy đủ](final/adaptive/summary.json) | 40/81 | 84/155 | 3,93 |

Chấm nhóm bằng bao hàm ID của các nguồn có thể sử dụng, loại gợi ý vị trí. So với 80/155 của phiên bản trước, Top 5 mới giảm một đơn vị. Cơ chế thích ứng xét thêm nguồn nên không so sánh trực tiếp với RQ2 cố định k. Chưa thấy lợi ích tăng thêm của bước quét dữ kiện trên mẫu này. Các thành phần đã gắn với nhau từ trước nên phép thử chỉ tách hai thay đổi, chưa xác lập sáu cấu hình độc lập.

## 4. Hiệu năng

| Nhóm | n | p50 ms | p95 ms |
|---|---:|---:|---:|
| Demo OFF | 82 | 72,07 | 118,56 |
| Demo ON | 82 | 65,27 | 84,01 |
| Tra cứu ON | 15 | 67,29 | 73,88 |
| So sánh ON | 10 | 72,58 | 95,74 |
| Tính toán ON | 10 | 78,50 | 88,71 |
| Ollama OFF gọi thật | 5 | 2880 | 3737 |
| Ollama ON gọi thật | 5 | 2752 | 3829 |

Mỗi nhánh Ollama có 4/9 lượt quy tắc và 5/9 lượt gọi Qwen3 4B Q4_K_M. Trước sửa, 5/5 lượt mỗi nhánh vượt 18 giây. Lần đo mới 0/5 mỗi nhánh quá hạn, 2/5 OFF và 3/5 ON báo chưa xác minh được. Thời gian hoàn tất bao gồm cả từ chối. Chưa có chấm ngữ nghĩa độc lập cho các câu mô hình sinh. Không tách riêng nạp lạnh và nạp nóng, không quy chênh lệch tốc độ hoàn toàn cho mã mới.

Trên 64 lượt ON có dấu thời gian đầy đủ, p50/p95 theo ms lần lượt là 1,37/1,92 cho lập kế hoạch, 15,03/21,62 cho xếp hạng, 20,93/29,06 cho xử lý bằng chứng và 0,053/0,087 cho tính toán. Thử nghiệm dùng chỉ mục dựng sẵn, không tính tải PDF, mạng hoặc trình duyệt. Máy có chạy tác vụ khác trong lúc đo.

## 5. Hồ sơ

[230 kiểm thử backend](final/tests.xml) · [3 ca Chrome](final/browser.xml) · [Demo OFF](final/demo-off.jsonl) · [Demo ON](final/demo-on.jsonl) · [Ollama OFF](final/ollama-off.jsonl) · [Ollama ON](final/ollama-on.jsonl) · [Ba PDF](external.json) · [Bản trước](../final_acceptance/CHATBOT_ACCEPTANCE.md).

Lệnh chấm chính thức ghi ở README đã được chạy vào thư mục replay. Cả hai đối tượng JSON chỉ số khớp toàn bộ với bản ngày 24/12. Gold, công thức xếp hạng nghiên cứu và SG-STR v1.1 được giữ nguyên.
