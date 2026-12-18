# UI DATN — Hỏi đáp báo cáo tài chính

Giao diện React/Vite và backend FastAPI của UI DATN nằm trong thư mục này. Backend dùng chung mã OCR, chunking, SG-STR và BM25 trong [src](../../src). Pipeline nghiên cứu và Gold nằm ngoài luồng hỏi đáp.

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

Upload nhận tệp tối đa 10 MB như UI DATN ban đầu. PDF được lưu và lập chỉ mục. DOCX và TXT vẫn xuất hiện trong danh sách tài liệu với trạng thái chưa lập chỉ mục. Bản upload lặp lại có cùng SHA-256 dùng lại chỉ mục và hồ sơ đã tạo. Lịch sử hội thoại và lựa chọn tài liệu lưu ở trình duyệt.

Các tệp PDF, OCR cache, chunks, trace SG-STR và chỉ mục lưu ở `storage/chatbot/documents/<document_id>/`. Bỏ dấu chọn sẽ loại tài liệu khỏi câu hỏi tiếp theo. Nút thùng rác bỏ tài liệu khỏi danh sách trình duyệt. Thư mục lưu trữ có thể chỉ định qua `SGSTR_APP_STORAGE` trong môi trường backend.

## Cấu hình mô hình

Backend đọc `apps/chatbot/backend/.env`. Nếu chưa có tệp này, dùng `.env.example` làm mẫu. Demo chạy cục bộ. Khi chọn Gemini hoặc OpenAI-compatible, câu hỏi và trích đoạn được gửi đến nhà cung cấp đã chọn. Ollama dùng endpoint trong cấu hình backend.

## API

| Endpoint | Chức năng |
| --- | --- |
| `GET /api/health` | Trạng thái backend |
| `GET /api/providers` | Mô hình và trạng thái cấu hình |
| `POST /api/documents/upload` | Lưu và lập chỉ mục PDF, trả ID và số đoạn bằng chứng |
| `GET /api/documents/{document_id}/pdf` | PDF nguồn |
| `POST /api/chat/stream` | Nhận câu hỏi và ID tài liệu, stream câu trả lời, bằng chứng và trạng thái |
