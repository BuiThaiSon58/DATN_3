# Nghiệm thu chatbot SG-STR · 22/12/2026

## Kết quả đọc nhanh

- [12 phản hồi trước sửa](before/answers.jsonl) và [12 phản hồi sau sửa](audit/soft/answers.jsonl). Sau sửa, 9 câu có đáp án số và 3 câu cần từ chối đều đạt. Các câu này đi qua bộ xử lý có cấu trúc, không gọi model sinh văn bản. Kết quả trước sửa được [chấm tay ở đây](../README.md). Trường `check` trong JSON chỉ kiểm tra số và trang hoặc thông báo từ chối. Phải đọc kết luận để bắt lỗi như A01.
- A01 phân biệt 140 và 141 qua mã, kiểm tra 140 = 141 + 142. A04 trả đủ hai dòng, giữ dấu âm của dự phòng. A02 và A05 dẫn đúng dạng [n], A05 gắn ngày cho từng giá trị.
- [Tắt SG-STR](audit/off/answers.jsonl) cho 8/12 ca đạt. A06, A07, A08, A12 chỉ nêu trang do thiếu căn cứ xác nhận quý. Tất cả chạy trên chỉ mục dựng lại từ corpus, không đo thời gian tải và OCR.
- 153 ca Python đạt gồm kiểm thử backend, dữ liệu, ca hỏi đáp và 84 kịch bản bổ sung. 7 ca Node đạt gồm kiểm thử API, SSE và kết xuất React phía máy chủ. Vite build thành công. Hai ca điều khiển Chrome chưa chạy vì thiếu Playwright. API OpenAI và Gemini mới dùng phản hồi giả lập.

## Đối chiếu truy xuất trên 81 câu

Tất cả dùng 8 báo cáo. Khi thay đổi lựa chọn tài liệu, danh sách BM25 có thể khác mốc trước sửa. Cấu hình cố định chỉ xét cửa sổ đã chọn, cấu hình tự động có thêm truy vấn theo chỉ tiêu, mở rộng bảng và ngữ cảnh. Chênh lệch giữa hai loại cấu hình bao gồm cả những thay đổi này.

| Lần chạy | Đủ nhóm / 41 câu | Unit đạt / 82 | Nguồn chọn trung bình | Truy xuất trung bình |
|---|---:|---:|---:|---:|
| [Trước sửa](before/evidence.jsonl) | 34 (82,93%) | 65 | 5,00 | 30,5 ms |
| [Top 5 bật SG-STR](audit/k5/evidence.jsonl) | 35 (85,37%) | 71 | 3,56 | 44,0 ms |
| [Top 30 bật SG-STR](audit/k30/evidence.jsonl) | 35 (85,37%) | 71 | 18,91 | 46,5 ms |
| [Tự động tắt SG-STR](audit/off/evidence.jsonl) | 36 (87,80%) | 73 | 4,01 | 77,2 ms |
| [Tự động bật SG-STR](audit/soft/evidence.jsonl) | 37 (90,24%) | 74 | 4,21 | 79,9 ms |

Nguồn chỉ gợi ý trang không được tính. Nguồn ngữ cảnh có thể đóng góp vào nhóm. Chấm theo `human_support_sets` hiện có. 40 câu có ít nhất một unit chưa có nhóm tham chiếu, tương ứng 73 unit chưa chấm trên 155 unit. Không gán nhãn thiếu thành sai. Kết quả đo ID nguồn chatbot, không phải độ chính xác câu trả lời hay kết quả RQ2 chính thức. Đã lặp lại bốn cấu hình sau sửa và kiểm tra trùng danh sách nguồn cùng kết quả từng unit. Thời gian là quan sát một lần trên máy phát triển.

Các lần chạy cuối ở [audit](audit/) dùng thêm ma trận hỗ trợ từng unit. Trong cả bốn cấu hình, 81 danh sách ID đã chọn và kết quả từng unit giống hệt lần trước khi thêm ma trận. [Cấu hình](audit/soft/config.json) lưu mã băm của đầu vào. [Tổng hợp](audit/soft/summary.json) cho 12 ca FPT cho thấy trung bình 44,3 ms tới nội dung đầu tiên và 45,8 ms tới khi hoàn tất. Đây là thời gian trong dịch vụ nội bộ, mỗi câu chỉ dùng một báo cáo đã có chỉ mục. Chưa tính mạng, trình duyệt hay dịch vụ LLM. Chưa đo chi phí token cho các tác vụ diễn giải.

### Các trường hợp thay đổi

- Q017, Q047 đã có nhóm thuyết minh. Q047 chọn cả văn bản cùng trang với bảng tiền gửi. Q074, Q089 lấy cả phạm vi soát xét và kết luận của kiểm toán viên. Q079 lấy được nhóm báo cáo lưu chuyển tiền tệ. Cả năm đều chuyển từ thiếu sang đủ theo phép chấm ID.
- Q005 còn thiếu U1. Dòng số trang 8 hạng 1, văn bản hạng 4. Nhãn cột năm lặp, chưa xác minh được liên kết quý. Chỉ gợi ý trang.
- Q026 còn thiếu U1 và U2. Bộ tham chiếu dùng dòng tổng nguồn vốn trang 6 hạng 8. Chatbot tìm thấy nhãn tổng tài sản ở văn bản trang 4 nhưng thiếu liên kết giá trị với hai ngày. Không tự thay chỉ tiêu, không dùng phép cộng thiếu căn cứ.
- Q052 giảm từ đủ xuống thiếu U1. Dòng mã 110 trang 2 ở hạng 1. Giá trị OCR của 111 cộng 112 không khớp 110. Hệ thống cảnh báo xung đột, giữ trang để kiểm tra, không tự phục hồi chữ số. Top 5 cố định có thể bỏ sót xung đột này.
- Q068 giảm từ đủ xuống thiếu cả hai unit. Dòng giá vốn hạng 3 trang 10 có cột dạng ngày trong khi câu hỏi yêu cầu quý, một số có dấu phân nhóm bất thường. Chưa chấp nhận số khi chưa xác minh được kỳ. Hai trường hợp giảm điểm đều do điều kiện kiểm tra chặt hơn.
- Q009 là câu chênh lệch giữa hai cấu hình tự động bật/tắt SG-STR trong phần chấm trọn câu.

## Kiểm tra bổ sung

- [84 kịch bản](../test_scenarios.py) cùng 81 câu trên bao phủ 165 đầu vào cho các phép thử khác nhau. Các biến thể kiểm tra phân loại, nguồn, kỳ, từ chối, tiếp nối và định tuyến. Không có 165 đáp án số được chuyên gia phê duyệt.
- [Hai model cục bộ](models.jsonl) được thử trên lãi gộp và phải thu khách hàng. Qwen3 4B từng lấy doanh thu 12.480 tỷ làm lãi gộp, Qwen2.5 7B chưa xác nhận được. [Sau khi bổ sung bí danh và mã dòng](models_after.jsonl), cả hai cấu hình trả 4.244.889.890.688 VND cho lãi gộp và 10.175.295.201.576 VND cho phải thu. Backend xử lý trực tiếp nên không dùng lượt sau để xếp hạng hai LLM.
- OCR Tesseract trang 3 FPT hợp nhất Q1/2026 với thư mục cache tạm trống mất 10,313 giây. Đọc lại cùng trang báo cache hit, dưới 1 ms theo độ chính xác phép đo. Hai lượt có cùng 1.801 ký tự và 296 hộp từ. Không đi qua bước phát hiện tệp upload trùng.
- Đo mở PDF tổng hợp bằng PyMuPDF trong tiến trình riêng với 0, 64 KiB và 1 MiB khoảng trắng trước EOF mất lần lượt 0,27, 0,23 và 0,25 giây gồm khởi động Python. Khi nhập PDF 50 MiB có khoảng trắng dài ngay trước %%EOF, bộ xử lý cũ chưa xong sau 25 giây. Backend hiện rút gọn khoảng trắng trên bản tạm nếu nhận diện đúng đuôi startxref. Kiểm thử tải lên rồi tải xuống và so khớp từng byte mất 0,87 giây. Ca riêng với PDF 50 MiB có tệp nhúng mất 1,91 giây.
- PDF 151 trang có đầu và chân trang lặp, hai dòng nội dung riêng từng trang tạo 151 đoạn. PDF chỉ có tiêu đề lặp lại bị từ chối vì không còn nội dung để truy xuất. Nội dung thân quá ngắn cũng có thể bị bộ lọc độ dài loại bỏ.

## Chạy lại từ thư mục gốc

Cần có corpus trong `results/rq1_rq2/bm100-hard-soft-20261220_173711/chunks_sgstr_on.jsonl`. Khi tắt SG-STR, script kiểm tra ID, thứ tự và văn bản của `data/chunks/chunks.jsonl` trước khi thay chỉ mục. Các thư mục đã tồn tại sẽ bị từ chối để bảo vệ mốc cũ.

```powershell
python -m pytest -q tests/integration/test_chatbot_backend.py tests/integration/test_chatbot_pdf.py tests/integration/test_chatbot_acceptance.py tests/chatbot
npm.cmd run build --prefix apps/chatbot/frontend
Push-Location apps/chatbot/frontend
node --test tests/chat.test.mjs
Pop-Location
$out = Join-Path 'tests/chatbot/runs' (Get-Date -Format 'yyyyMMdd_HHmmss')
python tests/chatbot/run_questions.py --output "$out/soft" --live
python tests/chatbot/run_questions.py --output "$out/off" --live --off
python tests/chatbot/run_questions.py --output "$out/k5" --top-k 5
python tests/chatbot/run_questions.py --output "$out/k30" --top-k 30
python tests/chatbot/compare_local.py "$out/models.jsonl"
```

Cờ `--live` bổ sung 12 câu qua dịch vụ chat. Chạy `compare_local.py` với Ollama cục bộ và hai tên model ghi trong script. Để thử trình duyệt và API thật, xem [ca UI01 và LIVE](../../../docs/CHATBOT_TESTS.md).

## Giới hạn còn mở

Bộ phân rã số liệu và kiểm tra công thức có phạm vi theo từ điển. Với thuyết minh, liệt kê và giải thích tự do, hệ thống vẫn có thể chuyển sang chọn đoạn thay vì xác minh từng unit. Bộ kiểm tra LLM đối chiếu theo từng đoạn, có thể bỏ sót sai ngữ nghĩa giữa các đoạn hoặc chặn câu hợp lệ. Ngân sách ngữ cảnh hiện dùng ký tự, chưa đếm token theo model. Kiểm tra Web gồm nguồn, liên kết, năm, quý, lũy kế và loại biên lợi nhuận, chưa tự chứng minh từng nhận định hoặc tính tương đương của ngành. Cần đánh giá thêm trên PDF mới ngoài tám báo cáo, hai trình duyệt theo kích thước màn hình và dịch vụ đám mây thật.
