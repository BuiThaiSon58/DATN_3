# Báo cáo triển khai hội thoại nhiều lượt của chatbot SG-STR

Ngày 23/12/2026 · [Kế hoạch](CHATBOT_TASK_CONTINUATION_PLAN.md) · [Báo cáo testcase và số đo](CHATBOT_TASK_CONTINUATION_TESTS.md)

## Kết quả đối với tình huống FPT

Giao diện đã dùng API phiên. Sau khi trả lời câu hỏi tổng quan, chatbot có thể nhận bảng bổ sung, giữ các số đã xác minh và tiếp tục tính toán trong cùng phiên. Đã chạy kiểm tra bằng chỉ mục FPT hợp nhất quý III/2026 trên máy và kiểm tra thao tác mở lại phiên bằng Chrome.

| Lượt | Hành vi đã quan sát |
|---|---|
| Đánh giá FPT hợp nhất quý III/2026 | Bốn trong tám yêu cầu có số từ PDF. Ba chỉ tiêu kết quả kinh doanh và tiền cuối kỳ đã có nguồn. Biên lợi nhuận sau thuế tính được là 19,84% |
| Dán bốn dòng và hai ngày chốt như ảnh | Tiếp nhận sáu số dư của ba chỉ tiêu, ghi nguồn người dùng và nêu giả định VND nếu thiếu đơn vị. Tỷ trọng nợ theo các số này là 50,37% cuối 2025 và 41,54% cuối tháng 9/2026. Chỉ dòng tiền cần làm rõ kỳ |
| Xác nhận hai cột dòng tiền là lũy kế 9 tháng năm 2026 và 2025 | So với cùng kỳ, dòng tiền lũy kế giảm 84,21% theo dữ liệu người dùng. Yêu cầu số riêng quý III vẫn mở |
| Yêu cầu trình bày lại | Dựng lại bảng cùng các trích dẫn. Không phát sinh lượt BM25 ở ba lượt tiếp nối |
| Sửa nợ thành 30.000.000.000.000 VND trong bài thử Chrome | Tỷ trọng nợ tính lại thành 39,83%. Đây là số giả định dùng để kiểm thử thao tác sửa |

**Cách đọc độ phủ.** Bốn mục có nguồn PDF, ba mục có số từ người dùng và một mục thiếu số riêng quý. Dùng dữ liệu người dùng để phân tích có điều kiện không làm tăng số mục đã xác minh PDF. Ca trên vẫn cần kiểm tra lại OCR gốc nếu mục tiêu là xác nhận toàn bộ từ tài liệu.

## Nguyên nhân và kiến trúc

Trước đây trình duyệt gửi đoạn lịch sử gồm vai trò và nội dung qua `/api/chat/stream`. Dữ liệu trích xuất của lượt trước không có trong yêu cầu. Khi cùng một tin nhắn có số dư và dòng tiền, trình lập yêu cầu đã chặn cả bảng do không xác định được khoảng thời gian của dòng tiền. Ở lần chạy trước sửa, câu làm rõ tiếp theo lấy nhầm chỉ tiêu tiền đầu kỳ.

Hiện tại UI tạo phiên qua `/api/v1/chats/new`, dùng cookie trình duyệt, lấy lịch sử từ server rồi gửi từng tin qua `/api/v1/chats/{id}/message/stream`. Endpoint JSON cùng phiên dùng chung bộ xử lý. Endpoint cũ phục vụ client gửi lịch sử dạng văn bản. Chức năng tiếp tục nhiệm vụ có lưu trạng thái yêu cầu API phiên.

1. Đọc phiên theo chủ sở hữu và kiểm tra phiên bản. Khôi phục các tin nhắn liên quan tới cùng tập tài liệu. Các lượt bổ sung có cấu trúc được xử lý theo nhiệm vụ.
2. Thử nhận diện thao tác tiếp tục, sửa, xác minh, cung cấp dữ liệu, làm rõ, hỏi tiếp hoặc đổi cách trình bày. Câu mới và kiến thức chung đi vào luồng tìm kiếm hoặc Web hiện có. Với tham chiếu ngắn khó phân loại, model đang chọn có thể đề xuất tiếp tục hoặc trình bày lại. Bộ xử lý chỉ chấp nhận đúng cấu trúc hành động đọc. Model không được ghi dữ kiện.
3. Chuẩn hóa dữ liệu theo từng dòng và loại kỳ. Kiểm tra mã dòng trong phạm vi bảng, số âm, đơn vị, thứ tự cột và khớp kỳ. Trang do người dùng nêu là vị trí cần kiểm tra. Bằng chứng mới chỉ được ghi nhận khi tìm được dòng cấu trúc phù hợp duy nhất trên trang của tài liệu đích và giá trị khớp.
4. Hợp nhất theo chỉ tiêu và kỳ trong phạm vi nhiệm vụ. Giữ phiên bản trước khi sửa. Khi có hai giá trị khác nhau, giữ xung đột và loại các toán hạng liên quan. Tính bằng Decimal, ghi nguồn của các toán hạng. Phản hồi tiếp nối được dựng bằng quy tắc.
5. Ghi cặp tin nhắn và nhiệm vụ vào một bản ghi có kiểm tra revision. SSE gửi meta, trace, retrieval, citations, chunk và done tùy luồng. Khi ghi thất bại, trả lỗi thay cho done. Client gửi lại cùng request_id có thể nhận lại lượt đã lưu. Xung đột phiên trả 409 để tải lại. Hủy nhiệm vụ qua câu lệnh và dừng một lượt phát nội dung là hai thao tác riêng.

## Dữ liệu lưu trong phiên

| Vị trí | Nội dung |
|---|---|
| `schema_version`, `active_task_id`, `tasks` | Schema phiên bản 1 và các nhiệm vụ theo ID. Các bản ghi trước đó vẫn có thể mở |
| `task_id`, `conversation_id`, `original_message_id`, `source_message_id` | Liên kết câu hỏi gốc, câu trả lời có nguồn và phiên sở hữu |
| `question`, `intent`, `company`, `scope`, `reporting_period`, `document_ids`, `documents`, `sgstr` | Phạm vi nhiệm vụ, PDF đã chọn, PDF đáp ứng và chế độ truy xuất |
| `units`, `facts`, `extra_sources` | Yêu cầu gốc, giá trị VND dạng chuỗi, kỳ, ID nguồn hoặc tin nhắn, nguồn PDF đã kiểm tra bổ sung |
| `revisions`, `conflicts`, `pending`, `missing` | Phiên bản trước, dữ liệu mâu thuẫn, dòng chờ làm rõ và các mục còn thiếu |
| `calculations`, `status`, `transitions` | Phép tính, đầu vào và trạng thái nhiệm vụ theo thời gian |

Các trạng thái gồm CREATED, IN_PROGRESS, WAITING_FOR_DATA, RESUMED, COMPLETED và CANCELLED. Dữ kiện có thể là PDF_VERIFIED, USER_PROVIDED, USER_PROVIDED_VERIFIED hoặc CONFLICTED. DERIVED được lưu trong phép tính. Mục còn thiếu thể hiện qua danh sách missing và MISSING trong kết quả cập nhật.

## Mã đã thay đổi

Đường dẫn tương đối từ [apps/chatbot](../apps/chatbot/).

| Tệp | Trách nhiệm |
|---|---|
| [backend/app/dialogue.py](../apps/chatbot/backend/app/dialogue.py) | Phân loại, lưu trạng thái, đối chiếu nguồn, sửa dữ liệu, tính toán và trả lời tiếp nối |
| [backend/app/supplied_data.py](../apps/chatbot/backend/app/supplied_data.py) | Tách văn bản, Markdown và TSV thành các dòng. Phân biệt thời điểm, quý, lũy kế, năm và khoảng tùy chỉnh |
| backend/app/chat_router.py, chat_service.py, schemas.py, repository.py | Gắn xử lý mới vào API phiên, kiểm soát gửi lại, đề xuất hành động qua LLM, giới hạn dữ liệu khi liệt kê phiên |
| frontend/src/App.jsx, lib/api.js, lib/storage.js | Gọi API phiên, đồng bộ danh sách, mở lại, đổi tên và xóa. Giữ ID phiên, phiên bản và phần lịch sử cũ cục bộ |
| frontend/src/components/Sidebar.jsx, Message.jsx | Cho phép mở phiên chỉ có trên server, hiển thị nguồn dữ liệu do người dùng gửi và kết quả tính |
| README.md | Cập nhật hướng dẫn phiên |
| tests/chatbot/test_continuation.py, tests/chatbot/bench_continuation.py, tests/integration/test_chatbot_browser.py ở gốc repo | Ca khó đa lượt, đối chứng FPT và thử nghiệm UI |

## Hướng dẫn chạy thử

Khởi động lại backend và mở giao diện mới. Chọn PDF FPT hợp nhất Q3/2026, bật SG-STR, dùng Demo để chạy toàn bộ kịch bản bằng quy tắc. Bắt đầu một lượt đánh giá mới để server tạo nhiệm vụ. Các hội thoại chỉ lưu trong trình duyệt ở phiên bản cũ vẫn đọc được nhưng chưa có trạng thái nhiệm vụ phía server.

Có thể sao chép nguyên các chuỗi QUERY, DATA và CLARIFY trong [kịch bản đối chứng](../tests/chatbot/bench_continuation.py). Sau đó thử “Tóm tắt lại”, “Sửa nợ phải trả tại 30/09/2026 thành 30.000.000.000.000 VND” hoặc “Còn thiếu gì?”.

## Giới hạn và quyết định triển khai

- Ưu tiên dòng có một chỉ tiêu và các giá trị theo thứ tự cột. Mỗi lần xử lý tối đa 100 dòng. Văn bản nhiều bảng lồng nhau, tiền tệ khác VND hoặc nhiều đơn vị trên một dòng cần làm rõ. Nếu thiếu đơn vị, hệ thống tạm dùng VND và công khai giả định.
- Đối chiếu trang sử dụng chỉ mục cấu trúc và dữ liệu OCR sẵn có khi xác định được một PDF đích. Chất lượng nhận diện bảng và phạm vi kế toán vẫn ảnh hưởng tới kết quả. Việc nhập tay không sửa file PDF hoặc dữ liệu OCR.
- Khi đổi doanh nghiệp, phạm vi hay PDF, hệ thống có thể yêu cầu chọn lại báo cáo. Trường hợp nhiều nhiệm vụ cùng khớp cần người dùng chỉ rõ. Bộ phân loại hỗ trợ một số kết hợp thao tác, chưa bao phủ mọi cách diễn đạt tự do. Nên ghi rõ kỳ khi sửa một trong nhiều cột của cùng chỉ tiêu.
- Dữ liệu nguồn người dùng và nhiệm vụ được lưu trong bản ghi phiên. Phiên rất dài cần theo dõi kích thước khi triển khai MongoDB. Nghiệm thu thực tế sử dụng SQLite.
- Tính năng này thuộc ứng dụng chatbot. Các số đo trong báo cáo testcase là phép đo hội thoại và sử dụng lại bằng chứng. Không đưa các kết quả này vào số liệu RQ1/RQ2.
