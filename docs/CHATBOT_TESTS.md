# Kiểm thử chatbot SG-STR

Xem thêm [12 ca kiểm tra câu trả lời và 81 câu kiểm tra nguồn RQ2](../tests/chatbot/README.md). Các ca này được báo cáo riêng với kiểm thử chức năng bên dưới.

## Kết quả ngày 22/12/2026

| Phạm vi | Kết quả |
|---|---|
| Backend, PDF, Web mô phỏng | 41/41 đạt trong 11,75 giây |
| Giao tiếp frontend với API mô phỏng | 5/5 đạt |
| Vite build | Thành công |
| UI01 | Chưa chạy. Playwright chưa cài được và Chrome headless không khởi động thành công trong sandbox |
| LIVE01–04 | Chưa chạy |

**Cập nhật ngày 22/12/2026.** [Kết quả mới](../tests/chatbot/runs/README.md) cho thấy ca PDF có khoảng trắng dài trước EOF đã đạt, giữ nguyên từng byte khi tải lại. PDF 151 trang có đầu và chân trang lặp vẫn giữ đủ 151 đoạn thân trang.

**Hai quan sát trước khi sửa.** PDF 151 trang chỉ có hai dòng gần như lặp lại ở đầu mỗi trang bị trả về lỗi không có nội dung truy hồi. Bản có nội dung khác nhau ở thân trang xử lý thành công và tệp tải về đủ 151 trang. PDF 50 MiB được chèn khoảng trắng dài trước dấu EOF khiến kiểm thử phải dừng do xử lý lâu. Bản tạo bằng tệp nhúng hợp lệ ở đúng giới hạn đã đạt. Cần kiểm tra thêm thời gian xử lý với PDF bất thường. Các kết quả này chưa đo chất lượng mô hình hay độ chính xác RQ2.

## Cách chạy

Chạy từ thư mục gốc sau khi cài các thư viện backend và frontend. Dữ liệu kiểm thử được tạo trong thư mục tạm. Các ca Web dùng phản hồi mô phỏng để không tính phí API. Bộ kiểm thử dùng [corpus OCR](../data/chunks/chunks.jsonl) cho ca đối chiếu vị trí bảng.

```powershell
python -m pytest -v tests/integration/test_chatbot_backend.py tests/integration/test_chatbot_pdf.py tests/integration/test_chatbot_acceptance.py --junitxml=chatbot-results.xml
npm.cmd run build --prefix apps/chatbot/frontend
Push-Location apps/chatbot/frontend
node --test tests/chat.test.mjs
Pop-Location
```

Để kiểm thử trình duyệt, cần Chrome và thư viện Python Playwright. Build frontend trước khi chạy. Máy chủ kiểm thử dùng cổng tạm, trình duyệt tạo hồ sơ mới và API tìm kiếm trả kết quả mô phỏng.

```powershell
python -m pip install playwright
python -m pytest -v tests/integration/test_chatbot_browser.py
```

## Ma trận kiểm thử

Cột cuối ghi số ca, gồm cả các biến thể đầu vào. Mã nhóm liên kết với kịch bản qua tên hàm trong mã nguồn.

| Mã | Đầu vào và thao tác | Kết quả mong đợi | Số ca |
|---|---|---|---:|
| UP01 | PDF có lớp chữ, tải lại cùng nội dung và tải PDF hỏng | Một bản lưu, đúng bytes và trang trích dẫn, tệp hỏng bị từ chối | 1 |
| UP02 | Tải liên tiếp 10 PDF khác nhau ở chế độ nền | 10 ID, cả 10 chuyển sang ready | 1 |
| UP03 | PDF trống, CSV, PDF vượt 50 MiB một byte, TXT vượt 10 MiB một byte | HTTP 400, 400, 413, 413 và không tạo tài liệu | 4 |
| UP04 | PDF đúng 50 MiB và PDF 151 trang có lớp chữ | HTTP 201 và ready | 2 |
| UP05 | Đọc lại danh sách khi đang xử lý, tải trùng và thêm PDF lỗi | Giữ trạng thái, không nhân bản, lỗi từng tệp độc lập | 1 |
| UP06 | ID sai, tài liệu thiếu, top_k ngoài khoảng, xóa tệp | Từ chối đầu vào sai, danh sách phản ánh thao tác xóa | 1 |
| OCR01 | Dùng chung kết quả OCR và đổi tên tệp | Giữ chữ, hình học và nhận diện metadata theo nội dung | 2 |
| SG01 | Bật/tắt SG-STR, Hard, Soft, BM25, đối chiếu bảng | Đúng kỳ, giữ giá trị gốc và phát hiện thay đổi dữ liệu đầu vào | 3 |
| EV01 | Chỉ tiêu hạng 8, thiếu chỉ tiêu, xung đột hạng 30 | Mở tới Top 10, Top 30 hoặc từ chối số xung đột | 1 |
| EV02 | Doanh thu đúng quý, lợi nhuận lũy kế | Trả doanh thu, chỉ trang của lợi nhuận, không lấy số lũy kế | 1 |
| EV03 | Hai PDF FPT, doanh thu hợp nhất và lợi nhuận trong giải trình | Chọn đúng quý, không thay doanh thu thuần, dẫn trang 7 và 9 | 1 |
| EV04 | Tám báo cáo FPT, HPG, VNM đã OCR | Đúng 16 vị trí doanh thu thuần và lợi nhuận sau thuế, kể cả bảng tách trang | 1 |
| CHAT01 | Streaming, phiên riêng biệt, cập nhật phiên cũ, cấu hình | Giữ lịch sử, không ghi đè phiên đã thay đổi, nhận biến cấu hình | 3 |
| WEB01 | Gemini và GPT có lịch sử chat, câu hỏi kiến thức | Chỉ câu hỏi hiện tại đi vào lượt Web, có W1 | 2 |
| WEB02 | URL không hợp lệ, phản hồi thiếu nguồn | Loại URL không an toàn và không hiện nội dung chưa có nguồn | 2 |
| WEB03 | ROA, ROE, tài liệu đính kèm, quý, trung bình ngành, tin mới, bật/tắt | Chọn Web, PDF hoặc cả hai đúng theo từng câu hỏi | 7 |
| WEB04 | PDF + Web với HTTP 200, 401, 429, 503 | Giữ số và nguồn PDF, chỉ có W1 khi Web thành công | 4 |
| WEB05 | Tắt Web, ép bật với Demo/Ollama, chế độ không hợp lệ | Không tra cứu khi tắt, trả lỗi với cấu hình không hỗ trợ | 4 |
| FE01 | Mô phỏng 3 chế độ Web, chia SSE từng byte, ký tự tiếng Việt và sự kiện cuối thiếu dòng trống | Đúng thứ tự sự kiện, đúng chế độ, giữ nguyên Unicode | 3 |
| FE02 | Liên kết trang 7 và lỗi HTTP 422 | Đúng trang và nhận được chi tiết lỗi | 2 |
| UI01 | Chrome 390 và 1366 px, Demo → GPT, đổi chế độ, gửi, tải lại | Đúng chế độ trong request, mở được URL nguồn, không tràn ngang, giữ nguồn sau tải lại | 2 |

## Ca nghiệm thu cần dịch vụ thật

| Mã | Thao tác | Điều kiện đạt |
|---|---|---|
| LIVE01 | Chọn Gemini rồi GPT, bật Web, hỏi “Những chỉ tiêu nào phản ánh hoạt động của doanh nghiệp?” | Mỗi nhà cung cấp trả liên kết mở được, nội dung nguồn hỗ trợ nhận định tương ứng |
| LIVE02 | Chọn Ollama đã cài, hỏi ROA là gì và nhấn Dừng khi đang sinh | Văn bản hiện dần, dừng được, không tiếp tục ghi vào câu sau |
| LIVE03 | Tải bản scan chưa có cache, ghi thời gian và số trang OCR, thử lại trong kho thử nghiệm có cache | So sánh số lần gọi OCR và kết quả trích xuất để phân biệt cache với bỏ qua tệp trùng |
| LIVE04 | Chọn báo cáo mới ngoài tám PDF đã kiểm tra, đối chiếu dòng 10 và 60 với PDF gốc | Ghi riêng số trang đúng, trang sai, không định vị được và giá trị chưa đủ căn cứ |
