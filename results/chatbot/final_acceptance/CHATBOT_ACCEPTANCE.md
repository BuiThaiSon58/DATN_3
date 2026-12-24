# Nghiệm thu đầu cuối chatbot báo cáo tài chính

**Kết luận nghiệm thu từng phần.** Đã chạy đối chứng SG-STR, kiểm thử trả lời và hội thoại, nhập ba PDF ngoài corpus RQ và phân tích thống kê từ kết quả nghiên cứu đã phát hành. Các giới hạn chính là chất lượng trả lời trên tài liệu mới, số lượt LLM hoàn tất ít và số đo trình duyệt chưa có.

## 1. Giao thức và bằng chứng

Bộ [câu hỏi và đáp án](benchmark_questions.json) có 82 ca, gồm 12 ca lịch sử, 65 ca hỏi mới trên PDF đã biết và 5 ca phân tích dùng phát hiện lỗi. [Bộ hội thoại](multiturn_questions.json) có 10 kịch bản hai lượt. Giá trị kỳ vọng được đọc từ PDF hoặc kế thừa từ fixture kiểm thử. Các mẫu câu có thể trùng ý với bộ phát triển. Kết quả được báo cáo là ca hỏi mới trên nguồn quen thuộc, chưa đủ căn cứ để coi là tập held-out độc lập. Ba ca PDF ngoài RQ thuộc benchmark Final của SG-STR và được đối chiếu checksum với các thư mục Development và Adaptation. Phạm vi kiểm tra này chưa chứng minh chúng chưa từng được xem trong mọi hoạt động phát triển.

Các lượt Demo và Ollama chạy qua dịch vụ trả lời thật trên chỉ mục dựng sẵn. Thử nghiệm tải PDF dùng API với thư mục tạm. Gold chỉ dùng khi chấm nhóm hỗ trợ và so sánh với kết quả nghiên cứu.

## 2. Đối chiếu SG-STR OFF và ON

Lượt cũ đặt tên OFF có cấu hình `sgstr=true` và cùng checksum corpus ON, vì vậy hai số 60,2 ms là số đo của cùng cấu hình. Lượt OFF đúng dùng corpus trước hiệu chỉnh và xác nhận lại 38/81 câu cùng 80/155 đơn vị bằng chứng ở mỗi nhánh. Lượt chạy cũ đúng cấu hình ON ghi 60,2 ms, lượt chạy lại OFF ghi 54,8 ms. Số đo của lượt kiểm tra đồng thời nằm trong bảng hiệu năng bên dưới.

Có 90 dòng thay đổi ánh xạ kỳ ở corpus sau hiệu chỉnh. Trên 81 câu, thứ tự Top 5 của ứng viên đổi ở 9 câu, danh sách bằng chứng có thứ tự đổi ở 10 câu và thành viên đổi ở 9 câu. Kết quả từng đơn vị bằng chứng giữ nguyên vì các thay đổi chưa làm mất hoặc hoàn tất thêm một nhóm hỗ trợ. Kiểm tra chỉ mục thật theo thứ tự OFF–ON–OFF–ON giữ nguyên checksum và lặp lại đúng kết quả trong từng chế độ. Phạm vi kiểm tra cách ly là một tài liệu đã lập chỉ mục.

Chatbot trích xuất provenance từ câu hỏi lúc chạy, sàng lọc tài liệu rồi tạo pool BM25 theo câu hỏi và tài liệu còn phù hợp. RQ2 dùng provenance câu hỏi cố định và chung frozen Top 100. Sau khi xếp hạng, chatbot chọn đoạn theo yêu cầu của bộ xử lý có cấu trúc, có thể bổ sung ngữ cảnh và gợi ý vị trí. Phép đối chứng 81 câu ép Top 5 nên tắt cơ chế tìm sâu thích ứng. Cấu hình ứng dụng mặc định có thể xét sâu hơn và bổ sung nguồn. Các đoạn chỉ gợi ý vị trí bị loại trước khi chấm. Hai bên đều dùng nhóm hỗ trợ representation đã khóa, kiểm tra bằng phép bao hàm ID và tính câu đủ khi mọi đơn vị đủ. Con số 38/81 của chatbot so với 33/81 của Soft RQ2 là chênh lệch ròng 5 câu. Chatbot tìm thêm Q004, Q033, Q038, Q041, Q064, Q070, Q079 và mất Q009, Q068 ở cả hai nhánh. Dữ liệu từng câu có tại [retrieval_audit.json](retrieval_audit.json).

Bộ xử lý có cấu trúc xác minh kỳ và giá trị trước khi dựng câu trả lời, giữ định danh nguồn để ánh xạ số trích dẫn sang PDF và trang. Nhánh mô hình nhận câu hỏi và các đoạn được chọn qua grounded prompt, sau đó phản hồi đi qua bộ kiểm tra số và trích dẫn. Nhánh Demo có thể hiển thị trích đoạn hoặc giá trị theo kỳ đã kiểm tra bên cạnh nhánh trả lời theo quy tắc.

## 3. Phân tích lỗi và hồi quy

| Ca | Giá trị thiếu khi ép Top 5 | PDF vật lý | Nguyên nhân | Kết quả chế độ thích ứng ON |
|---|---|---|---|---|
| A04 | Giá gốc tồn kho 1.163.844.658.543 VND | FPT hợp nhất Q1/2026, trang 3 | Hạng 6, thiếu một toán hạng | Đủ giá gốc và dự phòng |
| A06 | Doanh thu thuần 12.479.997.206.775 VND | FPT hợp nhất Q1/2026, trang 7 | Hạng 7, thiếu một chỉ tiêu | Đủ doanh thu và lợi nhuận |
| A07 | Doanh thu thuần 185.712.066.316 VND | FPT riêng Q2/2026, trang 6 | Hạng 6, thiếu một chỉ tiêu | Đủ doanh thu và lợi nhuận |

Các PDF cho thấy cả hai giá trị của mỗi ca. Phép thử ép k khiến đoạn cần thiết nằm ngoài cửa sổ xử lý. Giữ các ca này làm hồi quy và dùng cơ chế thích ứng đã có.

Năm ca B066–B070 phát hiện hai lỗi ứng dụng. Cụm “phân tích riêng biến động” kích hoạt nhầm kiểm tra phạm vi riêng. Từ “biến động” sau chuẩn hóa kích hoạt nhầm nhánh tính biên lợi nhuận. Sau khi thu hẹp hai điều kiện, Demo ON tăng từ 0/5 lên 5/5 đúng toàn lượt theo bộ chấm, Demo OFF vẫn 0/5 trong năm ca này. Đây là kết quả hồi quy. Bộ kiểm thử backend và chatbot sau sửa đạt 227 ca. Kiểm tra trình duyệt bị bỏ qua do môi trường thiếu phụ thuộc.

## 4. Kết quả câu trả lời và mẫu số

Các chỉ số số liệu, kỳ, đơn vị, phạm vi và trích dẫn tính trên từng giá trị mong đợi có đầu ra cấu trúc cần kiểm tra. Giá trị thiếu tính là trượt. Chỉ số kỳ dựa trên ánh xạ ngày hoặc khoảng của unit và sự xuất hiện của giá trị trong câu trả lời. Phạm vi dựa trên provenance của unit được trả về. Trích dẫn phải dẫn đúng đoạn chứa unit, đúng PDF và trang vật lý, với nguồn chỉ gợi ý vị trí bị loại. Tính toán chấm trên câu có kết quả tính kỳ vọng. Độ đầy đủ yêu cầu đủ số và phép tính. Từ chối chấm trên câu cố ý chọn sai hoặc thiếu báo cáo. Đúng toàn lượt yêu cầu đạt mọi điều kiện áp dụng. Các tệp từng ca lưu cả đáp án thực tế, điều kiện kiểm tra và phân loại.

Bộ chấm tự động cần dữ liệu unit có cấu trúc. B001 và B016 hiển thị đúng số và ngày từ nhánh trích đoạn nhưng bị bộ chấm tự động đánh trượt. Tỷ lệ dưới đây phản ánh kết quả theo hợp đồng đầu ra cấu trúc. Năm câu chính sách và chín câu lịch sử có số liệu chưa được chấm đúng toàn lượt bằng cùng phép kiểm. B062–B064 hiển thị đoạn chính sách liên quan, B061 bị cắt giữa câu, B065 chọn bảng thay vì chính sách. Các lượt này được lưu riêng để duyệt ngữ nghĩa.

| Điều kiện tự động trước sửa | Demo OFF | Demo ON |
|---|---:|---:|
| numerical | 19/75 | 54/75 |
| temporal | 22/75 | 54/75 |
| unit | 19/75 | 54/75 |
| scope | 22/75 | 54/75 |
| citation | 19/75 | 54/75 |
| calculation | 3/15 | 8/15 |
| completeness | 13/50 | 38/50 |
| abstention | 18/18 | 18/18 |
| strict | 31/68 | 56/68 |


Hội thoại Demo ON qua API phiên đạt 4/10 kịch bản theo tiêu chí đủ hai lượt đúng số và trang. Kết quả từng lượt được lưu trong [multiturn_results.json](multiturn_results.json).

## 5. Rule-based, LLM và cấu hình lai

Demo được đánh giá OFF/ON trên 82 câu mỗi nhánh. Ollama được thử qua cấu hình lai đang có, cố định Qwen3 4B Q4_K_M, temperature 0, Web OFF và ngân sách token mặc định. Mỗi nhánh có 9 lượt, trong đó 4 lượt do quy tắc xử lý và 5 lượt thực sự gọi mô hình. Cả 5 lượt sinh văn bản ở mỗi nhánh vượt thời hạn 18 giây. Thử lại một câu mỗi nhánh với giới hạn 120 giây trả câu báo chưa xác minh được nguồn. Số mẫu hoàn tất chưa đủ để so sánh chất lượng LLM. Nhà cung cấp Ollama được chọn ở cấp yêu cầu, còn định tuyến vẫn tự ưu tiên quy tắc cho câu đủ điều kiện. Hệ thống chưa có đường cưỡng bức LLM cho mọi câu. Cấu hình lai ở đây là quy tắc kết hợp LLM trên PDF với Web tắt.

## 6. Hiệu năng

Máy Windows, Python 3.12.6, CPU Intel Family 6 Model 191, 16 luồng logic, 34,1 GB RAM và NVIDIA GeForce RTX 4060 8 GB. OCR dùng Tesseract 5.4.0.20240606 với thiết lập 250 DPI, tiếng Việt và tiếng Anh. Bộ thử dịch vụ đo thời gian nội bộ. Thời gian đến nội dung đầu có thể bao gồm xử lý quy tắc hoặc kiểm tra phản hồi trước khi hiển thị. Số đo này không thể dùng làm TTFT thô của model. Pipeline upload hiện cho phép đo extraction và OCR gộp. Chưa có số đo riêng cho structured answer processing hoặc độ trễ trình duyệt và mạng.

| Lượt | n | Mean ms | Median ms | P95 ms |
|---|---:|---:|---:|---:|
| Retrieval OFF | 81 | 60.0 | 62.4 | 74.7 |
| Retrieval ON | 81 | 60.8 | 61.3 | 76.3 |
| Demo OFF | 82 | 75.1 | 73.7 | 129.9 |
| Demo ON | 82 | 58.7 | 62.9 | 81.6 |
| Hội thoại API | 20 | 157.4 | 202.9 | 237.8 |


## 7. PDF ngoài corpus RQ

| PDF | Trang có lớp chữ / tổng | Upload lạnh ms | Nạp lại ms | Extraction + OCR ms | SG-STR ms | Index ms | Đúng số OFF/ON |
|---|---:|---:|---:|---:|---:|---:|---|
| LBM | 23/23 | 212856.7 | 53.6 | 206807.4 | 5628.4 | 124.2 | 0/1 ở cả hai nhánh |
| DBC | 1/24 | 127472.3 | 41.3 | 127324.0 | — | 44.0 | 0/1 ở cả hai nhánh |
| VTD | 1/25 | 284735.5 | 41.7 | 281332.6 | 3163.0 | 83.0 | 0/1 ở cả hai nhánh |


Cả ba upload trả HTTP 201, lập chỉ mục và tải xuống đúng từng byte. Nạp lại cùng PDF trả về cùng ID. DBC định vị đúng trang 2 nhưng thiếu căn cứ kỳ để trả số và không có bước SG-STR do đầu ra chứa văn bản thay vì dòng bảng. LBM và VTD chưa tìm được căn cứ chỉ tiêu có thể dùng. Các lượt upload lạnh có chạy chồng thời gian, vì vậy chỉ dùng để mô tả chi phí quan sát. Sau khi hoàn tất API, harness gặp lỗi dọn thư mục tạm trên Windows. Các tệp per-case giữ chi tiết lỗi này cùng phản hồi upload và chat.

## 8. Thống kê bổ sung RQ1 và RQ2

[paired_statistics.csv](paired_statistics.csv) chứa 120 so sánh ở k = 1, 5, 10, 20, 30, với 20.000 mẫu bootstrap ghép cặp theo query, CI 95%, số câu tăng/giữ/giảm và exact McNemar cho kết quả nhị phân. Các so sánh RQ1 gồm all-queries và candidate-conditional. RQ2 gồm representation và usable_confirmed trên 81 câu. [temporal_recovery.json](temporal_recovery.json) lưu hiệu lực từng unit và Top 30 theo phương pháp.

Ở Top 5, Soft RQ1 Recall tăng 1,53 điểm phần trăm, CI xấp xỉ [0 đến 4,21]. Soft RQ2 usable Sufficiency tăng 7/81 câu, tương đương 8,64 điểm phần trăm, CI [2,47 đến 14,81], exact McNemar p = 0,015625. Hard có cùng số thay đổi nhị phân ở chỉ số này. Trong 17 ánh xạ kỳ đủ điều kiện, 11 khớp khi ON và 0 khớp khi OFF. Khoảng bootstrap giả định lấy mẫu theo câu. Các câu dùng chung PDF có thể phụ thuộc, mẫu nhỏ và bảng có nhiều phép so sánh. Các p-value mang tính thăm dò và chưa hiệu chỉnh đa kiểm định.

## 9. Bàn giao và phần cần bổ sung vào luận văn

[Bảng chỉ số](answer_metrics.csv), [biểu đồ OFF/ON](chatbot_off_on.png), [thống kê độ trễ](latency_statistics.json), [tổng hợp kết quả](metric_summary.json) và [manifest cấu hình, checksum](acceptance_manifest.json) đi cùng các trace từng ca. Khi cập nhật luận văn, cần ghi nhận lượt OFF cũ bị gắn nhầm, kết quả đối chứng đã sửa, phạm vi bộ chấm tự động, 4/10 hội thoại, 0/3 PDF ngoài corpus RQ và giới hạn LLM. Kết quả trên tài liệu và câu hỏi đã dùng sửa lỗi được trình bày như hồi quy. Nghiệm thu đầy đủ cần tập tài liệu held-out độc lập, chấm ngữ nghĩa câu chính sách, phép đo LLM có đủ lượt hoàn tất và kiểm tra trình duyệt.
