# Tái cấu trúc phần hỏi đáp trong báo cáo SG-STR

[Bản Word v2](BAO_CAO_DO_AN_SGSTR_TONG_HOP_v2.docx) · [PDF](BAO_CAO_DO_AN_SGSTR_TONG_HOP_v2.pdf) · [Biên bản kiểm tra](FINAL_REVISION_REPORT.md)

## 1. Đọc theo câu hỏi nghiên cứu và mục đích sử dụng

| Phạm vi | Câu hỏi cần trả lời | Bằng chứng |
|---|---|---|
| SG-STR v1.1 | Ánh xạ số với kỳ trên từng dòng có đúng và đủ căn cứ hay không? | Final v1, PS-EM và VPM-EM. Chỉ hiệu chỉnh kỳ khi đủ điều kiện, giữ chữ số gốc. |
| Đối chứng RQ1/RQ2 | Khi cùng biết yêu cầu phía truy vấn, thay đổi kỳ phía tài liệu ảnh hưởng thế nào đến xếp hạng và khả năng sử dụng bằng chứng? | 87 câu RQ1 và 81 câu RQ2, cùng văn bản BM25 và ràng buộc đã chú giải. |
| Kiến trúc ứng dụng | Tài liệu, câu hỏi, dữ kiện, trích dẫn và hội thoại liên kết như thế nào? | Mục 4.5 và Hình 4.7. Ứng dụng tự phân tích câu hỏi. |
| Phiên bản được đo | Cấu hình, tập ca và tiêu chí nào tạo ra từng kết quả? | Mục 5.4, Phụ lục A.9 và [chỉ mục bằng chứng](../../results/chatbot/experimental-release/ARTIFACT_INDEX.md). |
| Phiên bản đang phát triển | Điều chỉnh nào đã được kiểm tra trên mã hiện tại? | [Kiểm thử thành phần](v2_audit/handoff.json) và XML của lần kiểm tra này. |

## 2. Từ cấu trúc cũ sang cấu trúc mới

Bản v1 gom nạp tài liệu, truy hồi và tiếp tục nhiệm vụ vào ba mục 4.5.1–4.5.3. Mục 5.4 có hai tình huống chính về FPT và tiếp tục phân tích. Phần mô tả hệ thống, ví dụ và số liệu thuộc nhiều đợt thử nằm gần nhau, khiến thay đổi nhỏ ở tầng phản hồi dễ bị hiểu thành thay đổi phương pháp.

| Mục 4.5 mới | Nội dung giữ hoặc viết lại | Mục 5.4 mới |
|---|---|---|
| 1. Kiến trúc tổng thể | Sơ đồ ba luồng tài liệu, câu hỏi và phản hồi, trách nhiệm giao diện và dịch vụ | 1. Phiên bản và phạm vi |
| 2. Tiếp nhận và xử lý tài liệu | Định danh PDF, trích xuất, OCR, tạo chỉ mục và sử dụng lại | 2. Tập kiểm thử và tiêu chí |
| 3. Tích hợp SG-STR | Quan hệ giá trị với kỳ và dấu vết nguồn | 3. Truy hồi bằng chứng |
| 4. Phân tích câu hỏi và truy hồi | Chọn tài liệu, chỉ tiêu, kỳ và nguồn, phân biệt với truy vấn đã chú giải | 4. Trả lời và từ chối |
| 5. Kiểm chứng dữ kiện và tính toán | Đối chiếu thành phần, đơn vị, phạm vi, kỳ và xung đột | 5. Hội thoại nhiều lượt |
| 6. Xây dựng và kiểm chứng câu trả lời | Tách phép tính, diễn giải, kiểm tra trích dẫn và cách phản hồi khi thiếu căn cứ | 6. Tài liệu bổ sung |
| 7. Hội thoại và truy nguyên | Giữ nguồn, xử lý dữ liệu người dùng cung cấp và thay đổi trong phiên | 7. Hiệu năng và kiểm thử |
| 8. Giao diện và chức năng | Nối thao tác chọn tài liệu với minh họa và PDF trong Chương 5 | 8. Phân tích lỗi và giới hạn |

Ba bước kiểm tra có thể cho kết quả khác nhau. Chẳng hạn, nhận diện đúng kỳ của một dòng vẫn có thể để lại xung đột số ở Q052. Tìm được đoạn liên quan vẫn có thể dẫn đến diễn giải sai như B065. Đối với câu chỉ có một đơn vị, ứng dụng có thể nêu dữ kiện đã xác nhận, chỉ vị trí và nói rõ phần chưa đủ căn cứ. Việc nới quy tắc hiển thị sau này cần bảo toàn ranh giới giữa thông tin đã xác minh và gợi ý.

## 3. Nội dung dịch chuyển và lược bỏ

- Giữ nguyên ví dụ doanh thu FPT, ảnh giao diện, trang gốc, tình huống nhiều lượt, các bảng và trường hợp thất bại. Bổ sung mẫu số, nguồn, cách chấm, so sánh trước và sau, phạm vi áp dụng.
- A.9.1–A.9.7 tập hợp định danh, xử lý tài liệu, truy hồi, sinh trả lời, kiểm tra phản hồi, tập thử và tái lập. Các giới hạn DPI, bộ nhớ đệm, ngữ cảnh, số đoạn, thời gian chờ và tham số mô hình được gắn với từng nguồn cấu hình.
- [Hướng dẫn cài đặt](../../docs/INSTALLATION.md) và [kịch bản demo](../../docs/DEMO.md) chứa đường dẫn Windows, biến môi trường, cách khởi động và xử lý lỗi. [Hồ sơ thực nghiệm](../../results/chatbot/experimental-release/CONFIGURATION.md) lưu cấu hình tham chiếu và giới hạn.
- Lược bỏ cách diễn đạt khiến 68/68 có thể được hiểu là độ chính xác chung của LLM, hoặc một quy tắc từ chối cụ thể là yêu cầu bất biến của nghiên cứu. Sửa hai tham chiếu tới mục 5.6 không tồn tại. Không gán tính năng dự kiến cho ứng dụng hiện tại.

## 4. Tình trạng xác minh

| Mốc lưu | Kết quả được sử dụng | Mức xác nhận |
|---|---|---|
| ff1defc | Demo ON ban đầu 56/68, đánh giá nhiều lượt, tình trạng tài liệu ngoài tập RQ và Ollama trước thay đổi | Tệp, bộ câu hỏi và báo cáo. Kết quả 10/10 nhiều lượt sau phân xử dùng lại phản hồi và điều chỉnh cách chấm. |
| 4345dfc | Demo OFF 36/68, ON 68/68, Top 5 và thích ứng, DBC/LBM/VTD, Ollama sau điều chỉnh, 230 kiểm thử và 3 ca Chrome | Đối chiếu mã băm và bản ghi, tính lại các chỉ số. |
| Cây làm việc tại thời điểm bàn giao | 52 kiểm thử nghiên cứu, 231 ca ứng dụng và 3 ca Chrome. Chạy lại hai nhánh Demo và truy hồi thích ứng | 164 kết quả khớp câu trả lời, phân loại, strict và số lần gọi. 81 câu khớp nguồn được chọn, đơn vị và trạng thái. Không đo lại Ollama. |

Mã cục bộ có thay đổi nhận diện kỳ trên báo cáo nhiều tiêu đề và ca kiểm thử HPG so với HEAD. Chưa xác minh ngày triển khai thực tế của thay đổi đó. Không đủ thông tin để đóng dấu một commit đã thực thi mọi đợt thử. [Giới hạn tái lập](../../results/chatbot/experimental-release/LIMITATIONS.md) ghi rõ dữ liệu thiếu và cách bảo toàn.

## 5. Quy tắc cho lần phát triển tiếp theo

Có thể tiếp tục cải thiện nhận diện quý HPG, OCR, đóng gói Tesseract, Docker, giao diện, mô hình, lời nhắc, phân tích câu hỏi, cách từ chối hoặc phản hồi một phần, truy hồi, phiên hội thoại, tốc độ và tổ chức kho dữ kiện. Mỗi thay đổi cần kiểm thử đúng phạm vi. Giữ nguyên SG-STR đã nghiên cứu, Gold, corpus, metric, đối chứng, nguyên tắc kiểm chứng và hiện vật cũ. Nếu mô tả kiến trúc vẫn đúng và không thay kết quả công bố, có thể cập nhật riêng tài liệu ứng dụng.

Cần rà soát báo cáo khi thay đổi nguyên tắc kiểm chứng, kiến trúc đến mức mô tả cũ sai, phương pháp, dữ liệu, giao thức, mục tiêu hoặc số liệu công bố. Khi bảo vệ bằng bản mới, nêu mốc mã nguồn, những thay đổi và kết quả kiểm tra riêng cho các chức năng trình diễn. Không dùng điểm của phiên bản thực nghiệm để bảo đảm chất lượng phiên bản mới.
