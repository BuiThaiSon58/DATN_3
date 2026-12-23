# Kế hoạch tiếp tục nhiệm vụ qua nhiều lượt trong chatbot SG-STR

## 1. Kết luận về tính khả thi

Có thể triển khai trên backend FastAPI, kho phiên SQLite/MongoDB, bộ nhận diện chỉ tiêu và cơ chế trích dẫn hiện tại. Phần cần bổ sung là trạng thái nhiệm vụ phía server và đường xử lý dữ liệu người dùng. Giao diện hiện dùng API stream không gắn phiên, nên riêng việc thêm trạng thái vào API phiên sẽ chưa sửa được lỗi trên UI. Đây là điều kiện triển khai chính.

Kiểm tra kỳ, hợp nhất dữ kiện và tính toán theo quy tắc là khả thi với những chỉ tiêu hệ thống đã hỗ trợ. Đọc mọi kiểu bảng dán tự do và xác minh mọi số trên trang PDF phụ thuộc vào chất lượng OCR và mức độ rõ ràng của đầu vào. Nên hỗ trợ định dạng phổ biến trước, giữ phần rõ nghĩa và hỏi lại đúng cột bị mơ hồ. Chưa cần LLM cho ca FPT. Có thể bổ sung LLM để đề xuất cách hiểu ở giai đoạn sau, qua cùng bộ kiểm tra phía server.

Phạm vi thay đổi nằm trong chatbot và kiểm thử chatbot. Các bộ dữ liệu Gold, thuật toán SG-STR thực nghiệm và pipeline RQ1/RQ2 được giữ nguyên.

## 2. Audit hiện trạng

| Thành phần | Đã có | Khoảng trống |
|---|---|---|
| Giao diện | `frontend/src/lib/api.js` gửi các cặp `role/content` và danh sách PDF tới `/api/chat/stream`. App xử lý stream, nguồn và kết quả truy xuất | Yêu cầu đang dùng không có ID phiên server hoặc ID nhiệm vụ. Trạng thái trong lần render chưa thể dùng làm nguồn xác minh phía server |
| API phiên | `chat_router.py` có API tạo phiên, lịch sử, gửi tin nhắn thường và SSE. Lưu câu trả lời, nguồn, kết quả truy xuất và ID PDF | `prepare_turn` giới hạn lịch sử, cắt ngữ cảnh khi đổi PDF và chuyển lịch sử về `role/content`. Không có bản ghi yêu cầu đang chờ bổ sung |
| Lưu trữ | `repository.py` hỗ trợ SQLite hoặc MongoDB theo chủ phiên, có kiểm tra phiên bản khi ghi | Chưa có trạng thái nhiệm vụ có phiên bản schema, tham chiếu dữ kiện và quy tắc chuyển trạng thái |
| Hiểu câu hỏi | `conversation.py` kế thừa ngữ cảnh cho một số câu ngắn dựa trên tiền tố. Có bộ kiểm tra đề xuất tên chỉ tiêu từ LLM | Không nhận ra một khối số liệu là phản hồi cho yêu cầu bổ sung. Phạm vi nhận diện doanh nghiệp khi viết lại câu còn giới hạn |
| Truy xuất và trả lời | `documents/search.py` lập unit và truy xuất PDF. `finance.py` phân biệt số dư với khoảng thời gian, xác minh và tính bằng Decimal. `chat_service.py` trả phần đủ căn cứ, gợi ý phần thiếu | Unit hiện gắn với kết quả từng lượt, chưa quản lý nguồn người dùng hoặc trạng thái đang chờ dữ liệu |

**Nguyên nhân ca FPT.** Tin nhắn mới bắt đầu bằng danh sách chỉ tiêu và số tiền nên không khớp quy tắc câu hỏi tiếp nối. Backend xử lý như một truy vấn độc lập. Hai ngày chốt số dư đủ để tạo unit cho tài sản, nợ và vốn, nhưng không tạo được khoảng thời gian cho dòng tiền. Điều kiện kiểm tra số chỉ tiêu đã lập unit trong `search_documents` yêu cầu làm rõ trước khi truy hồi, nên cả ba dòng số dư hợp lệ cũng chưa được dùng. Dữ kiện người dùng gửi chưa có nơi để hợp nhất với bốn unit đã được xác minh ở lượt trước.

## 3. Luồng đề xuất

1. UI gửi tin nhắn qua API phiên SSE hiện có. Server tải phiên, xác định nhiệm vụ liên quan và đọc trạng thái của nhiệm vụ.
2. Phân loại thao tác. Lập nhiệm vụ mới nếu người dùng đổi câu hỏi rõ ràng. Với dữ liệu bổ sung, đối chiếu từng dòng với yêu cầu đang mở.
3. Chuẩn hóa số, kỳ và đơn vị. Chỉ xác minh lại các mục được bổ sung hoặc được yêu cầu kiểm tra trực tiếp trên PDF. Giữ nguồn và dữ kiện đã xác minh trước đó nếu còn hợp lệ.
4. Chạy phép tính được hỗ trợ và dựng câu trả lời tiếp nối câu hỏi gốc. Nêu phần đã cập nhật, nguồn của từng nhóm dữ kiện và điểm còn cần làm rõ.
5. Ghi cả cặp tin nhắn và trạng thái nhiệm vụ trong cùng lần cập nhật có kiểm tra phiên bản. Chỉ xác nhận hoàn tất sau khi lưu thành công.

### Định tuyến và ưu tiên

| Ý định | Tác động |
|---|---|
| NEW_QUERY | Lập nhiệm vụ cho câu hỏi mới. Giữ nhiệm vụ cũ để có thể quay lại |
| FOLLOW_UP | Kế thừa doanh nghiệp, kỳ hoặc chỉ tiêu có tham chiếu rõ. Ưu tiên dựa vào trạng thái nhiệm vụ |
| PROVIDE_DATA | Ghép số mới vào yêu cầu đang mở. Không bắt buộc tin nhắn có dấu hỏi |
| CORRECT_DATA | Thay phiên bản dữ liệu người dùng sau khi xác định đúng mục. Giữ dấu vết của giá trị cũ |
| CLARIFICATION | Áp dụng cho trường đang chờ làm rõ, ví dụ một cột được xác nhận là lũy kế |
| CONTINUE_TASK | Tiếp tục từ dữ liệu đã lưu. Nếu có nhiều nhiệm vụ phù hợp, hỏi người dùng muốn tiếp tục nhiệm vụ nào |
| REVISE_ANSWER | Dựng lại cách trình bày từ dữ kiện và nguồn cũ. Không tự đổi giá trị hoặc chạy lại BM25 |
| VERIFY_DATA | Đối chiếu các giá trị được chỉ định với PDF và giải thích chênh lệch |
| GENERAL_CHAT | Giữ cách định tuyến PDF/Web hiện tại. Không tự gắn câu kiến thức chung vào nhiệm vụ tài chính |

Một lượt có thể có nhiều thao tác. Ví dụ, “sửa nợ phải trả thành … rồi nhận xét tiếp” được xử lý theo thứ tự sửa, đối chiếu và tiếp tục. Phân loại bằng quy tắc trước. LLM fallback chỉ đề xuất thao tác và đoạn văn bản tương ứng, không tự cung cấp giá trị, kỳ, mã hoặc nguồn. Nếu có ràng buộc doanh nghiệp, kỳ hoặc phạm vi mới mâu thuẫn với nhiệm vụ, phải xác định đó là yêu cầu sửa nhiệm vụ hay câu hỏi mới trước khi tái sử dụng dữ liệu.

## 4. Schema đề xuất và vòng đời

Lưu trạng thái gọn trong bản ghi phiên hiện tại ở giai đoạn đầu. Dùng `schema_version` và `active_task_id`. Mỗi nhiệm vụ có các trường sau.

| Nhóm | Trường |
|---|---|
| Định danh | `task_id`, `conversation_id`, `original_message_id`, thời gian và trạng thái |
| Mục tiêu | Câu hỏi gốc, loại phân tích, doanh nghiệp, phạm vi, kỳ báo cáo, ID tài liệu và cấu hình SG-STR lúc xác minh |
| Yêu cầu | ID unit ổn định, chỉ tiêu, mã dòng nếu có, loại báo cáo, kỳ dữ liệu chuẩn hóa, đơn vị và mức bắt buộc |
| Dữ kiện | Giá trị Decimal dưới dạng chuỗi, đơn vị gốc, kỳ, nguồn, tin nhắn gốc hoặc ID tài liệu/chunk/trang, trạng thái xác minh |
| Phép tính | Loại công thức, ID toán hạng, kết quả, nguồn và trạng thái xác minh của từng toán hạng |
| Phần còn mở | Các yêu cầu thiếu, điểm xung đột và câu hỏi làm rõ theo từng dòng |

Ghép theo doanh nghiệp, phạm vi, loại báo cáo, mã hoặc tên chỉ tiêu và kỳ chuẩn hóa. Mã dòng có thể trùng giữa các bảng, ví dụ mã 20 dùng cho lợi nhuận gộp và dòng tiền hoạt động kinh doanh. Trang PDF chỉ là vị trí tra cứu. Số do người dùng cung cấp hoặc URL do client gửi không được dùng để tạo trích dẫn.

Phân biệt `PDF_VERIFIED`, `USER_PROVIDED`, `USER_PROVIDED_VERIFIED`, `DERIVED`, `CONFLICTED` và `MISSING`. Lưu nguồn riêng với trạng thái để dữ liệu đã đối chiếu vẫn truy ngược về tin nhắn người dùng và PDF. Khi hai số xung đột, giữ cả hai và chặn các phép tính phụ thuộc vào mục đó. Phép tính dùng số người dùng chưa xác minh phải được trình bày có điều kiện và ghi rõ nguồn đầu vào.

Vòng đời nghiệp vụ đi từ `CREATED` qua `IN_PROGRESS`, sau đó tới `WAITING_FOR_DATA` hoặc `COMPLETED`. `RESUMED` có thể lưu như sự kiện khi mở lại nhiệm vụ, rồi quay về `IN_PROGRESS`. Chỉ chuyển sang `CANCELLED` khi người dùng hủy rõ ràng. Câu trả lời đã gửi có thể hợp lệ một phần dù nhiệm vụ vẫn đang chờ dữ liệu. Những dữ kiện người dùng cung cấp có thể hoàn thành một phân tích có điều kiện, nhưng yêu cầu xác minh PDF vẫn giữ trạng thái riêng.

## 5. Triển khai theo thứ tự

| Bước | Các việc cần thực hiện | Điều kiện hoàn thành |
|---|---|---|
| 1. Đưa UI sang API phiên | Thêm gọi tạo phiên, danh sách, mở lại và stream theo phiên trong `frontend/src/lib/api.js`, cập nhật `App.jsx`. Dùng cookie chủ phiên với `credentials: include` và kiểm tra CORS nếu frontend và backend khác origin. Giữ endpoint không gắn phiên cho client hiện tại | Tải lại trang vẫn mở đúng phiên, SSE, nút Dừng và lịch sử tiếp tục hoạt động |
| 2. Lưu nhiệm vụ và dữ kiện | Thêm schema backend, chuyển kết quả `retrieval.units` thành yêu cầu nhiệm vụ, ghi nguồn cần thiết và danh sách thiếu. Mở phiên cũ an toàn khi chưa có schema mới. Nếu phục hồi từ lịch sử, chỉ dùng các trường backend đã lưu có nguồn | Giữ nguyên các unit đã xác minh và cách ly các phiên. `done` chỉ đến sau khi ghi thành công |
| 3. Tiếp nhận số liệu | Mở rộng `conversation.py` cho các thao tác ưu tiên, đọc bảng Markdown/TSV và dòng văn bản như ca FPT. Phân tích dấu phân nhóm tiếng Việt, số âm trong ngoặc, đơn vị, mã, trang và tiêu đề cột. Giữ nguyên văn bản gốc để kiểm toán | Nhận đúng ba dòng số dư trong tin nhắn FPT và hỏi riêng kỳ dòng tiền khi còn thiếu |
| 4. Xác minh và hợp nhất | Tái sử dụng `finance.py`, thông tin kỳ và nguồn hiện có. Với trang do người dùng chỉ định, tìm dòng, bảng, cột và đơn vị trên đúng PDF. Nếu OCR chưa cho kết quả đáng tin, giữ dữ liệu ở trạng thái người dùng cung cấp. Khi cần chạy lại truy xuất, giới hạn vào unit đích | Không dùng mã dòng để thay thế ngữ nghĩa, không ghi đè dữ liệu PDF hoặc nhận số người dùng là PDF đã xác minh |
| 5. Tiếp tục và trình bày | Mở rộng `chat_service.py` để dựng câu trả lời từ nhiệm vụ. Cập nhật phép tính phụ thuộc khi một dữ kiện đổi. Tách số công bố, số người dùng cung cấp và số tính toán. Dùng định dạng và citation hiện có | Không hỏi lại câu gốc. Hiển thị ngay phần đã hoàn thành và hỏi đúng điểm chưa rõ |
| 6. Mở rộng và nghiệm thu | Bổ sung sửa kỳ/phạm vi, đề xuất từ LLM khi cần, xác minh các mẫu dữ liệu khác và kiểm tra đa phiên. Đo số lượt BM25, độ trễ xử lý và thời gian đến nội dung đầu tiên | Chạy lại bộ kiểm thử hiện có và ghi kết quả trước/sau cùng điều kiện đo |

Dùng cùng cơ chế cập nhật theo phiên bản cho SQLite và MongoDB. Kiểm tra hai yêu cầu đồng thời, gửi lại sau lỗi và người dùng dừng giữa chừng. Nếu có xung đột ghi, tải lại trạng thái trước khi thử tiếp để tránh mất dữ kiện. Không gửi bảng số liệu, trích đoạn PDF hoặc toàn bộ trạng thái qua Web Search.

## 6. Kiểm thử và điều kiện nghiệm thu

| Nhóm | Kịch bản bắt buộc |
|---|---|
| Tiếp tục | Bổ sung toàn bộ, bổ sung một phần, chỉ dán số liệu, hỏi bằng tham chiếu ngắn, yêu cầu tiếp tục sau khi tải lại |
| Sửa và trình bày lại | Sửa giá trị, sửa kỳ hoặc phạm vi, yêu cầu đổi cách trình bày mà dữ kiện và trích dẫn giữ nguyên |
| Xác minh | Có mã dòng và trang, số nhập trùng PDF, số nhập xung đột PDF, OCR thiếu chữ số, mã giống nhau ở hai bảng |
| Kỳ | Tin nhắn có cả số dư và lũy kế, một chỉ tiêu thiếu kỳ, không suy dòng tiền quý từ hai số lũy kế khác năm, có đủ toán hạng cùng cơ sở để tính quý |
| Cách ly | Đổi công ty, mở nhiệm vụ mới khi nhiệm vụ cũ chưa xong, hai phiên đồng thời, đổi PDF, bổ sung không liên quan, xung đột lưu |
| API và UI | SSE và JSON cho kết quả tương đương, mở lại phiên, dừng stream, thao tác gửi lại, chạy luồng cũ cho câu tra cứu và Web |

**Ca hồi quy FPT Q3/2026.** Lượt đầu ghi bốn unit đã xác minh và bốn mục còn thiếu. Lượt hai dán tổng tài sản, nợ phải trả, vốn chủ sở hữu và dòng tiền kèm hai ngày chốt. Kỳ vọng server bảo toàn bốn unit cũ, ghép ba cặp số dư, phân biệt nguồn người dùng và chỉ hỏi về kỳ của dòng tiền. Sau khi người dùng xác nhận lũy kế chín tháng của hai năm, chatbot phân tích được dòng tiền lũy kế và giữ riêng yêu cầu dòng tiền quý III. Giá trị OCR mâu thuẫn của nợ phải trả không được biến thành một số đã xác minh. Thử thêm biến thể ở doanh nghiệp khác để kiểm tra quy tắc tổng quát.

Ca nối tiếp, sửa định dạng và làm rõ đơn thuần phải chứng minh không gọi lại truy xuất toàn bộ. Các ca cần đối chiếu trang phải có bằng chứng kiểm tra đúng tài liệu và đúng unit. Khi báo cáo nghiệm thu, ghi số ca đạt, lỗi còn lại, tệp thay đổi, các sự kiện SSE, kết quả lưu/khôi phục phiên, số lượt BM25, độ trễ trung vị và p95 cho cùng bộ đầu vào, chế độ cache và model. Tách thời gian OCR hoặc gọi LLM nếu có.

## 7. Phạm vi đề xuất cho bản đầu

Nên ưu tiên API phiên qua UI, lưu trạng thái unit, nhận bảng bổ sung có mục tiêu rõ, xác nhận kỳ theo từng dòng và tiếp tục câu hỏi gốc. Đây là phần trực tiếp giải quyết tình huống FPT. Xác minh sâu mọi bố cục PDF, tự chọn giữa nhiều nhiệm vụ mơ hồ và LLM fallback thuộc các bước sau. Tài liệu này mô tả phương án từ việc đọc mã hiện tại. Chưa triển khai tính năng, chạy bộ kiểm thử mới hay đo độ trễ sau thay đổi.
