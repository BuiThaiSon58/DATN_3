# Demo chatbot và SG-STR

[Trang chính](../README.md) · [Cài đặt](INSTALLATION.md) · [Kiến trúc](ARCHITECTURE.md) · [Đánh giá RQ1/RQ2](EXPERIMENTS.md)

Buổi demo có thể bắt đầu bằng một câu hỏi tài chính trong tab **Chat**. Khi cần giải thích vì sao một số liệu khớp với kỳ được hỏi, chuyển sang tab **SG-STR** để xem từng ô và mở trang gốc.

<a id="demo"></a>
## Khởi động ứng dụng

Kịch bản này dành cho bản phát triển. Xem [hồ sơ thực nghiệm](../results/chatbot/experimental-release/ARTIFACT_INDEX.md) khi trích dẫn kết quả lịch sử.

### Build giao diện và mở ứng dụng

Sau khi [cài thư viện Python và OCR](INSTALLATION.md), mở PowerShell ở thư mục chứa `main.py` và kích hoạt môi trường. Chạy hai lệnh npm khi cài lần đầu hoặc sau khi cập nhật giao diện. Dùng `npm.cmd` để gọi npm từ PowerShell trên Windows.

```powershell
npm.cmd ci --prefix apps/chatbot/frontend
npm.cmd run build --prefix apps/chatbot/frontend
python main.py chatbot
```

Mở [giao diện chatbot](http://127.0.0.1:8000), [trạng thái backend](http://127.0.0.1:8000/api/health) hoặc [Swagger API](http://127.0.0.1:8000/docs). Giữ terminal mở trong lúc dùng. Nhấn `Ctrl+C` để dừng. Các lần sau chỉ cần kích hoạt môi trường Python và chạy `python main.py chatbot`.

- **Demo** chạy cục bộ, dùng quy tắc, tính toán và trích nguồn. Dùng chế độ này để trình bày khi chưa có API key.
- **Ollama, Gemini và OpenAI-compatible** sinh câu trả lời từ bằng chứng truy hồi. Tạo `apps/chatbot/backend/.env` từ [mẫu cấu hình](../apps/chatbot/backend/.env.example) nếu chưa có, đặt thông tin của nhà cung cấp rồi khởi động lại backend. Khi chọn dịch vụ bên ngoài, câu hỏi, lịch sử gửi kèm và trích đoạn được chuyển đến nhà cung cấp.
- **Lưu trữ** mặc định dùng `storage/chatbot/` cho PDF, cache OCR, chunks và chỉ mục. Giao diện lưu lịch sử trong trình duyệt. API phiên phía server dùng SQLite mặc định hoặc MongoDB khi đặt `MONGODB_URI`. [Cấu hình và danh sách API](../apps/chatbot/README.md)
- **Phát triển frontend** bằng cách chạy thêm `npm.cmd run dev --prefix apps/chatbot/frontend` ở terminal thứ hai và mở địa chỉ Vite in ra. Vite chuyển tiếp `/api` tới backend cổng 8000.

## Hỏi trên PDF của bạn

1. Ở thanh bên, chọn **Tải tài liệu lên**. Với 10 PDF được chọn cùng lúc, giao diện gửi từng tệp lần lượt. Mỗi PDF tối đa 50 MB. Đợi số đoạn trích xuất hiện bên cạnh tên tài liệu.
2. Đánh dấu các PDF cần hỏi, tối đa 50 PDF cho một câu hỏi. Bỏ chọn những báo cáo khác nếu muốn kiểm tra riêng một công ty hoặc một kỳ. DOCX và TXT có thể xuất hiện trong danh sách nhưng chưa được lập chỉ mục.
3. Trong **Chat**, nhập tên chỉ tiêu và kỳ cụ thể. Mở danh sách nguồn dưới câu trả lời để kiểm tra đoạn trích và trang. Chọn **Đối chiếu kỳ** khi nguồn có dòng bảng.
4. Khi tải lại cùng nội dung PDF, backend nhận diện bằng SHA-256 và dùng lại chỉ mục đã tạo. Bỏ chọn tài liệu chỉ thay đổi phạm vi truy hồi. [Cách lưu PDF và cache OCR](ARCHITECTURE.md#chatbot)

<a id="fpt"></a>
## Kịch bản trình bày với báo cáo FPT

**Câu hỏi thử nghiệm** — Doanh thu bán hàng và cung cấp dịch vụ quý II/2026 là bao nhiêu?

1. Chọn mô hình **Demo**. Mở tab **SG-STR** → **Dùng mẫu FPT quý II/2026**. File mẫu nằm tại `data/pdf/FPT_Baocaotaichinh_Q2_2026_Congtyme.pdf`. Lần đầu OCR có thể mất vài phút. Những lần sau backend dùng lại chỉ mục nếu nội dung PDF trùng khớp.
2. Chọn dòng **Doanh thu bán hàng và cung cấp dịch vụ**. Bấm **Mở PDF · trang 6** để chỉ ra hai nhóm cột quý và lũy kế. Tùy chất lượng OCR, chữ “hàng” có thể hiển thị thành “hang”.
3. Bấm **Hỏi trong Chat**. Giao diện chọn riêng PDF này và điền câu hỏi. Tắt công tắc **SG-STR** cạnh ô nhập, rồi gửi “Doanh thu bán hàng và cung cấp dịch vụ quý II/2026 là bao nhiêu?”.
4. Bấm **Hỏi lại với SG-STR bật** dưới câu trả lời. So sánh hai lượt, sau đó bấm **Đối chiếu kỳ** để quay lại dòng nguồn. Giữ cùng mô hình và tập PDF để nút hỏi lại xuất hiện.

Trong lần chạy thử với báo cáo mẫu, SG-STR phân biệt được doanh thu quý II và doanh thu lũy kế sáu tháng.

| Giá trị gốc (VND) | Kỳ trích xuất ban đầu | Kỳ sau SG-STR |
| ---: | --- | --- |
| 186.666.164.738 | Năm 2026 | Quý II/2026 |
| 354.589.335.568 | Năm 2026 | 6 tháng đầu năm 2026 |

![Tab SG-STR hiển thị kỳ trước và sau đối chiếu cho bốn cột doanh thu](assets/sgstr-fpt.png)

**Điểm cần quan sát trong Chat.** Khi tắt SG-STR, chế độ Demo liệt kê nhiều giá trị vì kỳ năm chưa xác định được cột quý. Khi bật lại, khoảng 01/04–30/06/2026 khớp với **186.666.164.738 VND**. Nút hỏi lại giữ câu hỏi và ngữ cảnh trước lượt gốc. Công tắc ở ô nhập áp dụng cho lượt nhập tiếp theo.

![Hai lượt hỏi cùng dòng doanh thu trong chế độ Demo cục bộ](assets/chat-fpt.png)

## Khi kết quả khác ảnh minh họa

- **“Chưa trích xuất được nội dung có thể truy hồi từ PDF”.** Kiểm tra PDF mở được, có nội dung ở trang cần đọc, không bị bảo vệ bằng mật khẩu. Với ảnh quét, chạy lại [kiểm tra Tesseract](INSTALLATION.md#cai-dat) trong terminal của backend rồi khởi động lại và thử một PDF mẫu. Xác nhận số đoạn lớn hơn 0, chọn riêng tài liệu, hỏi một chỉ tiêu và mở trang trích dẫn. Nếu vẫn lỗi, ghi lại trang, loại PDF và thông báo backend đã loại thông tin riêng tư.
- **Nhận diện sai quý.** Đối chiếu tên doanh nghiệp, phạm vi và tiêu đề kỳ trên trang gốc với thông tin tài liệu đang chọn trước khi dùng số liệu.

- **Mẫu FPT không tải được.** Nút mẫu kiểm tra cả tên và SHA-256 của [bản PDF trong repo](../data/pdf/FPT_Baocaotaichinh_Q2_2026_Congtyme.pdf). Đối chiếu kết quả lệnh dưới với `SAMPLE_SHA256` trong [router](../apps/chatbot/backend/app/documents/router.py). Nếu dùng phiên bản khác, tải bằng thanh bên.
- **Thiếu dòng bảng.** Kiểm tra [Tesseract và bộ ngôn ngữ](INSTALLATION.md#cai-dat), trang nguồn và kết quả trích xuất. Nếu PDF chỉ có đoạn văn, bạn vẫn hỏi trong Chat được.
- **Câu trả lời khác kịch bản.** Chọn Demo, chỉ giữ PDF mẫu, kiểm tra đúng dòng và kỳ. Mô hình sinh văn bản có thể diễn đạt hoặc chọn nguồn khác.
- **Độ phủ kỳ cao nhưng thiếu bằng chứng.** Chatbot kiểm tra các kỳ xuất hiện trong nguồn. RQ2 còn yêu cầu đúng đơn vị bằng chứng theo nhãn. [Cách chấm RQ2](EXPERIMENTS.md#doi-chieu)

```powershell
Get-FileHash 'data/pdf/FPT_Baocaotaichinh_Q2_2026_Congtyme.pdf' -Algorithm SHA256
```
