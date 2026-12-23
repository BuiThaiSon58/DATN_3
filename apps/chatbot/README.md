# UI DATN — Hỏi đáp báo cáo tài chính

Giao diện React/Vite và backend FastAPI của UI DATN nằm trong thư mục này. Backend dùng chung mã OCR, chunking, SG-STR và BM25 trong [src](../../src), cùng các hàm đối chiếu bằng chứng của RQ2. Luồng hỏi đáp không đọc Gold hay chạy lại benchmark.

## Chạy từ thư mục gốc

```powershell
python -m pip install -r apps/chatbot/backend/requirements.txt
npm ci --prefix apps/chatbot/frontend
npm run build --prefix apps/chatbot/frontend
python main.py check --target chatbot
python main.py chatbot
```

Mở `http://127.0.0.1:8000`. Backend phục vụ bundle React đã build và tài liệu API tại `/docs`. Mã dùng chung cần Python 3.11 trở lên. Frontend đã được build bằng Node.js 22. Sử dụng Tesseract và language data `vie`, `eng` khi PDF cần OCR.

Khi chỉnh giao diện, mở `npm run dev --prefix apps/chatbot/frontend` ở terminal thứ hai. Vite chuyển tiếp `/api` sang backend ở cổng 8000.

## Hỏi theo PDF

1. Tải PDF lên tại thanh bên. Dấu chọn cạnh một PDF đã lập chỉ mục xác định tài liệu dùng cho câu hỏi.
2. Đặt câu hỏi trong tab Chat. App dùng chunking, SG-STR cho dòng bảng và một pool BM25 trên các PDF đang chọn. Profile mặc định xếp hạng lại theo provenance bằng Soft.
3. Bấm nguồn dưới câu trả lời để mở đúng trang của PDF. Chế độ Demo trả trích đoạn từ tài liệu. Ollama, Gemini và OpenAI-compatible nhận ngữ cảnh truy hồi để sinh câu trả lời.

Mỗi PDF tải lên tối đa 50 MB. PDF được lưu và lập chỉ mục. DOCX và TXT tối đa 10 MB mỗi tệp và vẫn xuất hiện trong danh sách tài liệu với trạng thái chưa lập chỉ mục. Bản upload lặp lại có cùng SHA-256 dùng lại chỉ mục và hồ sơ đã tạo. Lịch sử hội thoại và lựa chọn tài liệu lưu ở trình duyệt.

Các tệp PDF, OCR cache, chunks, trace SG-STR và chỉ mục lưu ở `storage/chatbot/documents/<document_id>/`. Bỏ dấu chọn sẽ loại tài liệu khỏi câu hỏi tiếp theo. Nút thùng rác bỏ tài liệu khỏi danh sách trình duyệt. Thư mục lưu trữ có thể chỉ định qua `SGSTR_APP_STORAGE` trong môi trường backend.

## Demo SG-STR trong giao diện

1. Chọn **Demo** trong ô chat để dùng dữ liệu trích xuất cục bộ. Mở tab **SG-STR** và nhấn **Dùng mẫu FPT quý II/2026**. Backend lập chỉ mục từ bản `data/pdf/FPT_Baocaotaichinh_Q2_2026_Congtyme.pdf` có sẵn trong workspace. Bạn cũng có thể tải PDF riêng ở thanh bên.
2. Chọn dòng doanh thu bán hàng và cung cấp dịch vụ, mở **PDF · trang 6** để xem tiêu đề nhóm cột. Hai số cùng được gắn nhãn năm 2026 ban đầu thuộc quý II và sáu tháng đầu năm.
3. Chọn **Hỏi trong Chat** để điền câu hỏi và chọn riêng PDF này. Tắt công tắc **SG-STR**, gửi câu hỏi, sau đó chọn **Hỏi lại với SG-STR bật**. Lần hỏi lại sử dụng cùng câu hỏi, mô hình, tập PDF và ngữ cảnh trước lượt gốc. Công tắc ở ô nhập áp dụng cho lượt nhập tiếp theo.
4. Bấm **Đối chiếu kỳ** bên dưới câu trả lời để mở dòng bảng đầu tiên trong các nguồn. Mở danh sách nguồn để xem từng đoạn và đối chiếu các dòng khác. Demo hiển thị dữ liệu của nguồn đứng đầu, lọc theo kỳ khi có ánh xạ phù hợp. Với Ollama, Gemini hoặc OpenAI-compatible, mô hình sinh câu trả lời dựa trên các nguồn truy hồi.

## Cấu hình backend

Backend đọc `apps/chatbot/backend/.env`. Nếu chưa có tệp này, dùng `.env.example` làm mẫu. Demo chạy cục bộ. Khi chọn Gemini hoặc OpenAI-compatible, câu hỏi và trích đoạn được gửi đến nhà cung cấp đã chọn. Ollama dùng endpoint trong cấu hình backend.

- `DEFAULT_PROVIDER` nhận `ollama`, `gemini`, `openai` hoặc `demo`. `LLM_TEMPERATURE` đặt nhiệt độ mặc định. Các tên tương thích gồm `LLM_TYPE` (`local` tương ứng Ollama, `endpoint` tương ứng OpenAI-compatible), `GOOGLE_API_KEY`, `ENDPOINT_API_URL`, `ENDPOINT_API_KEY`, `ENDPOINT_MODEL` và `BACKEND_CORS_ORIGINS`. Tên trong `.env.example` có ưu tiên cao hơn.
- Mặc định SQLite lưu thư viện và phiên chat phía server tại `<SGSTR_APP_STORAGE>/chatbot.sqlite3`. Để dùng MongoDB, đặt `MONGODB_URI` và `MONGODB_DB_NAME` rồi khởi động lại. Backend tạo collection `chatbot_records` và yêu cầu kết nối thành công khi khởi động. PDF và chỉ mục luôn nằm trên đĩa.
- Giao diện tạo phiên qua `/api/v1/chats/new` rồi gửi từng lượt tới `/api/v1/chats/{id}/message/stream`. Server lưu cặp hỏi đáp và trạng thái nhiệm vụ sau khi trả lời thành công. Ngữ cảnh văn bản giới hạn ở `HISTORY_TURNS` lượt gần nhất (mặc định 6). Giữ cookie `chatbot_browser` để mở lại phiên và thư viện. Các hội thoại cũ chỉ có trong trình duyệt vẫn đọc được tại đó. Xem [cách bổ sung dữ liệu và kết quả triển khai](../../docs/CHATBOT_TASK_CONTINUATION_REPORT.md).
- Chạy trên máy cá nhân ở địa chỉ mặc định. Cookie phân tách danh sách và lịch sử. Ai có ID PDF vẫn có thể truy hồi và mở nguồn để tương thích các liên kết cũ. Cần bổ sung xác thực và phân quyền PDF trước khi triển khai cho nhiều người dùng.

## Truy hồi và kiểm tra bằng chứng

Khi PDF trùng SHA-256 với tệp trong `data/pdf`, backend dùng metadata `VERIFIED` từ `data/metadata/documents.json` cho lần lập chỉ mục mới. Với PDF khác, các trường chưa xác minh như công ty hoặc kỳ báo cáo có thể trống. Backend lưu nguồn từng trường vào `report_info.json` khi lập chỉ mục. Nếu metadata còn thiếu, hệ thống dò bìa, tiêu đề và cuối cùng là tên tệp để chọn báo cáo. Kỳ của giá trị phải được xác nhận riêng.

- `ranking` nhận `bm25`, `hard` hoặc `soft`. Mặc định là Soft. Backend trích xuất provenance từ câu hỏi, dùng BM25 Top 100 chung trên các PDF được chọn và áp dụng cùng bộ xếp hạng với RQ1. Hard chỉ giữ kết quả khớp mọi trường yêu cầu. Các đoạn có điểm BM25 bằng 0 không được trích dẫn.
- `sgstr` mặc định là `true`. Đặt `false` để xem ánh xạ kỳ trước hiệu chỉnh trên cùng dữ liệu BM25. Mỗi nguồn có trang, điểm, `bm25_rank`, `rank`, `field_matches`, `sgstr_applied` và ánh xạ `values` theo chỉ số giá trị. Cấu hình chung nằm trong `configs/chatbot.yaml`, `configs/retrieval.yaml` và `configs/sgstr.yaml`.
- Với Soft mặc định, chatbot xét các mốc Top 5, 10, 15, 20, 25, 30 trên cùng danh sách. Khi còn thiếu chỉ tiêu, chatbot có thể truy vấn bổ sung theo mã và nhãn, mở rộng theo bảng hoặc thêm ngữ cảnh gần nguồn. Trường `origin` phân biệt `query`, `unit`, `table`, `context` và `page`. Nguồn bổ sung có thể có hạng gốc bằng null. Đặt `top_k` để dùng cửa sổ cố định.
- [Danh mục chỉ tiêu và công thức](backend/app/documents/finance.py) hỗ trợ kiểm tra dòng tổng và dòng con, quý với lũy kế, thay đổi theo kỳ và một số biên lợi nhuận. Kết quả đơn vị và trang gợi ý nằm dưới câu trả lời. Tab Log giải thích mốc K, nguồn và phép tính.
- Ví dụ với FPT hợp nhất quý I/2026, hỏi “Hàng tồn kho tại ngày 31/03/2026 là bao nhiêu?” rồi “Số này ở trang nào?”. Với FPT riêng quý II/2026, hỏi “LNST và doanh thu thuần tăng bao nhiêu phần trăm so với cùng kỳ?”. Đổi bộ tài liệu sẽ đặt lại ngữ cảnh câu hỏi tiếp nối.
- Backend dựng trực tiếp câu trả lời theo từng unit đã kiểm tra. Với câu hỏi PDF cần LLM, backend đợi từng đoạn để kiểm tra trích dẫn và số trước khi phát SSE. Có thể tăng thời gian đợi nội dung đầu tiên. Xem [báo cáo kiểm thử và giới hạn](../../tests/chatbot/runs/README.md).
- Khi chọn nhiều PDF, chatbot tìm báo cáo phù hợp theo công ty, kỳ và phạm vi. Nếu chỉ mục thiếu thông tin, tên chuẩn dạng `FPT_Baocaotaichinh_Q3_2026_Hopnhat.pdf` có thể bổ sung thông tin chọn tài liệu. Nếu còn nhiều báo cáo phù hợp với câu hỏi trực tiếp, chatbot yêu cầu chọn rõ hơn.
- Nếu chưa xác nhận được giá trị bảng, chatbot có thể dùng câu giải trình ghi rõ quý, doanh nghiệp, chỉ tiêu và số tỷ đồng. Khi chỉ tìm được vị trí, nguồn có `location_only=true` và không đóng góp vào độ phủ kỳ. Việc dò trang có thể xem toàn bộ tài liệu đã chọn để tìm các dòng như giá vốn, lợi nhuận gộp, chi phí tài chính, lợi nhuận thuần và thu nhập khác. Trang tiếp theo cần có dấu hiệu bảng tiếp trang và thuế TNDN để gợi ý lợi nhuận sau thuế.
- Kiểm tra trên 8 PDF trong `data/pdf` cho thấy 6 báo cáo đặt doanh thu thuần và lợi nhuận sau thuế cùng trang. VNM quý II/2025 tách hai dòng sang trang 10 và 11, VNM quý II/2026 sang trang 11 và 12. Đây là số trang trong trình đọc PDF. Có thể kiểm tra lại với `python -m pytest -q tests/integration/test_chatbot_backend.py -k income_page_hints` khi có corpus OCR.
- Câu hỏi khác chưa có quy tắc xác nhận đủ từng chỉ tiêu. Soft mặc định chọn tối đa 5 nguồn chính từ Top 30 và có thể thêm tối đa 3 đoạn ngữ cảnh. Truyền `top_k` từ 1 đến 30 để cố định độ sâu tìm kiếm. Số nguồn trả về có thể ít hơn.
- `period_check.coverage` áp dụng công thức Coverage@k của RQ2 cho các kỳ bằng chứng trích được từ câu hỏi. Mỗi kỳ được tính một lần nếu có giá trị bảng gắn với kỳ đó trong các nguồn trả về. `null` nghĩa là không có kỳ bằng chứng để kiểm tra. Xem `missing_periods` để biết kỳ còn thiếu. Chỉ số này không xác nhận đúng chỉ tiêu hay đủ mọi bằng chứng cho câu trả lời. Chấm RQ1/RQ2 theo nhãn vẫn dùng [pipeline thực nghiệm](../../experiments/README.md).

## API

| Endpoint | Chức năng |
| --- | --- |
| `GET /api/health` | Trạng thái backend |
| `GET /api/providers` | Mô hình và trạng thái cấu hình |
| `POST /api/documents/upload` | Lưu và lập chỉ mục PDF, trả ID và số đoạn bằng chứng |
| `GET /api/documents` | Danh sách tài liệu đã tải lên với cookie hiện tại |
| `GET /api/documents/{document_id}` | Metadata trong thư viện |
| `DELETE /api/documents/{document_id}` | Bỏ liên kết khỏi thư viện, giữ PDF và chỉ mục dùng chung |
| `GET /api/documents/{document_id}/pdf` | PDF nguồn |
| `POST /api/retrieval/search` | Truy hồi độc lập với mô hình, nhận `question`, `document_ids` và các tùy chọn xếp hạng |
| `POST /api/chat/stream` | Nhận câu hỏi và ID tài liệu, stream câu trả lời, bằng chứng và trạng thái |
| `POST /api/v1/chats/new` và `GET /api/v1/chats` | Tạo và liệt kê phiên |
| `GET` hoặc `DELETE /api/v1/chats/{id}` | Xem lịch sử hoặc xóa phiên |
| `PATCH /api/v1/chats/{id}/title?new_title=...` | Đổi tên |
| `POST /api/v1/chats/{id}/message` | Gửi `message` và nhận JSON gồm câu hỏi, câu trả lời, nguồn |
| `POST /api/v1/chats/{id}/message/stream` | Cùng nội dung yêu cầu, nhận sự kiện SSE |

### Tra cứu web

Chọn Gemini hoặc GPT ở khung soạn tin. Tra cứu dùng API key của nhà cung cấp đã chọn và có thể phát sinh phí. Ollama và Demo chỉ xử lý cục bộ.

- **Tự động** dùng từ khóa trong câu hỏi để nhận diện kiến thức tổng quát, quy định hiện hành, tin mới hoặc so sánh ngành. Ví dụ “Những chỉ tiêu nào phản ánh tình hình hoạt động của doanh nghiệp?” sẽ tìm nguồn web dù đang chọn PDF.

Chỉ câu hỏi hiện tại được gửi trong lượt tra cứu. Lượt trả lời PDF với model đám mây vẫn có thể gửi lịch sử và các đoạn đã chọn. Không đưa nội dung mật vào câu hỏi tra cứu. Kết quả web hiện sau khi nhận trích dẫn từ API. Bấm W1, W2 để mở nguồn. Nguồn web không tham gia tính độ phủ kỳ.

Giao diện luôn gửi `auto` cho mọi lượt hỏi. API chat nhận `web_search` bằng `auto`, `on` hoặc `off` (mặc định khi không truyền). Xem sự kiện SSE `web_sources` để lấy liên kết.

### Thử với một PDF bằng Python

Chạy từ thư mục gốc khi backend đang mở. OCR trên báo cáo scan có thể mất vài phút.

```python
from pathlib import Path
import httpx

pdf = Path("data/pdf/FPT_Baocaotaichinh_Q2_2026_Congtyme.pdf")
with httpx.Client(base_url="http://127.0.0.1:8000", timeout=900) as client:
    upload = client.post("/api/documents/upload", files={"file": (pdf.name, pdf.read_bytes())})
    doc = upload.raise_for_status().json()["document_id"]
    options = dict(document_ids=[doc], ranking="soft", sgstr=True, top_k=5)
    question = "Tài sản cố định vô hình FPT ngày 30/06/2026"
    search = client.post("/api/retrieval/search", json=dict(question=question, **options))
    print(search.raise_for_status().json()["period_check"])
    chat = client.post("/api/v1/chats/new").raise_for_status().json()
    reply = client.post(f"/api/v1/chats/{chat['id']}/message",
                        json=dict(message=question, provider="demo", **options))
    print(reply.raise_for_status().json()["assistant_message"]["content"])
```
