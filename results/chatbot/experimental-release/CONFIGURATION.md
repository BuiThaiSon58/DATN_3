# Cấu hình và phạm vi áp dụng

Đọc cùng [chỉ mục](ARTIFACT_INDEX.md). Các đường dẫn trong manifest tính từ gốc dự án. Các giá trị rút ra từ mã tham chiếu có thể khác cấu hình động từng lượt.

## Nguồn tham số

| Tầng | Căn cứ | Phạm vi xác nhận |
|---|---|---|
| Máy thử | [Hồ sơ ban đầu](../final_acceptance/CHATBOT_ACCEPTANCE.md) | Windows, Python 3.12.6, 16 luồng CPU, RTX 4060 8 GB, Tesseract 5.4.0. Thiếu bản ghi môi trường riêng cho từng lượt hồi quy. |
| Tài liệu | [Cấu hình](../../../configs/parsing.yaml), [bộ đọc bảng](../../../apps/chatbot/backend/app/documents/grid_facts.py) | OCR thông thường 250 DPI, vie và eng. Đợt sau có bước bổ sung ảnh xám 300 DPI, loại đường kẻ. Khóa cache gồm đường dẫn, mốc sửa, trang, chương trình và phiên bản xử lý. Đối chứng hỏi đáp nạp đoạn dựng sẵn. |
| Truy hồi | [Cấu hình](../../../configs/retrieval.yaml), [bộ chạy](../../../tests/chatbot/run_questions.py), [lượt thích ứng](../revision/final/adaptive/config.json) | BM25 100, Soft hệ số 0,5, độ sâu 30 theo cấu hình tham chiếu. Đối chứng cố định top_k 5. Khi top_k để trống, có thể xét thêm nguồn theo chỉ tiêu và cấu trúc bảng. Các dòng đánh dấu location_only bị loại khi chấm nhóm. |
| Demo | [Bộ chấm](../../../tests/chatbot/run_acceptance.py), các tệp final/demo | Chọn sẵn PDF theo ca. Kiểm tra dữ kiện cấu trúc, giá trị, kỳ, đơn vị, phạm vi, phép tính và nguồn khi áp dụng. Dùng quy tắc hoặc trích đoạn. Cả hai nhánh ghi 0 lần gọi mô hình. |
| Ollama | [Manifest ban đầu](../final_acceptance/acceptance_manifest.json), [hồi quy](../revision/TONG_KET.md) | qwen3:4b-q4_K_M, nhiệt độ 0, tắt web. Lần đầu có cửa sổ 18 và 120 giây ở các lượt thử. Mã đợt sau giới hạn bốn đoạn × 800 ký tự, kèm số và kỳ, ngữ cảnh 4.096 token, sinh 220 token, giữ mô hình 15 phút. Giới hạn diễn giải PDF 15 giây, bộ thử quan sát 18 giây. |
| Chỉ dẫn và kiểm chứng | [Điều phối](../../../apps/chatbot/backend/app/chat_service.py), [kiểm tra](../../../apps/chatbot/backend/app/verification.py) | Trả lời tiếng Việt, bám nguồn, tránh tự gán kỳ. Kiểm tra số và nguồn, có thể chuyển sang trích dẫn, trả từng phần hoặc nêu thiếu căn cứ. Không có bản sao lời nhắc đầy đủ từng yêu cầu. |

## Mẫu số

- Demo mỗi nhánh 82 ca. Có 50 yêu cầu trả lời (15 tra cứu, 10 so sánh, 10 tính, 10 quý và lũy kế, 5 phân tích) và 18 yêu cầu từ chối (10 thiếu dữ liệu, 5 phạm vi, 3 lịch sử). Chín câu lịch sử khác và năm câu chính sách nằm ngoài 68 ca chấm tự động. Trên 68 ca, 56 dùng FPT hợp nhất quý I/2026, 12 dùng FPT công ty mẹ quý II/2026.
- Ollama có 9 ca mỗi nhánh, trong đó 4 theo quy tắc và 5 gọi mô hình. Tính phân vị độ trễ trên 5 lượt gọi thật mỗi nhánh. Demo dùng cả 82. Tập này không đo thời gian tải và tạo chỉ mục từ đầu.
- Truy hồi ứng dụng dùng 81 câu và 155 đơn vị. Mỗi đơn vị cần đầy đủ ID của ít nhất một nhóm. Các ràng buộc truy vấn được ứng dụng tự phân tích. Trong RQ1/RQ2, ràng buộc truy vấn đã chú giải được cố định cho cả hai nhánh.

[Hướng dẫn môi trường đang phát triển](../../../docs/INSTALLATION.md) áp dụng cho cài đặt mới.
